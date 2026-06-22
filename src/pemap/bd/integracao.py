"""
Supabase integration layer for the PEMAP pipeline.

Provides IntegradorSupabase — a bridge between the pipeline execution
flow and the PEMAP schema in Supabase. When the pipeline runs, this
class automatically persists:

    - Patient records (on first run)
    - Pipeline runs (start/end status, duration, module counts)
    - Module executions (status, timing, errors)
    - LMO records (phases, bifurcations, events)
    - Module results (key-value JSONB)
    - All pipeline log entries

Gracefully degrades when Supabase is not configured or unavailable —
the pipeline continues to work, just without persistence.

Usage:
    from pemap.bd import RepositorioPEMAP, IntegradorSupabase

    repo = RepositorioPEMAP()
    integrador = IntegradorSupabase(repo)
    contexto = ContextoPipeline(perfil_paciente=perfil, repositorio=repo)
    pipeline.executar(contexto)  # Auto-persists if Supabase is available
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from pemap.bd.repositorio import RepositorioPEMAP

if TYPE_CHECKING:
    from pemap.core.contexto import ContextoPipeline
    from pemap.core.modulo_base import ModuloPEMAP
    from pemap.core.registro_pipeline import RegistroPipeline
    from pemap.core.contexto import ResultadoModulo


# Map Python LMO phases (with accent) to SQL CHECK constraint values
_FASE_MAP = {"início": "inicio", "meio": "meio", "completude": "completude"}


def _normalizar_fase(fase: str) -> str:
    """Normalize an LMO phase string for the database.

    Python uses 'início' (with accent); the SQL CHECK constraint
    expects 'inicio' (without accent).
    """
    return _FASE_MAP.get(fase, fase.lower().replace("í", "i"))


def _ts_para_iso(ts: float) -> str | None:
    """Convert a Unix timestamp (time.time()) to ISO-8601 string, or None."""
    if ts <= 0:
        return None
    return datetime.fromtimestamp(ts).isoformat()


class IntegradorSupabase:
    """Integration layer between the PEMAP pipeline and Supabase.

    Called by PipelineDAG.executar() at three points:
        1. iniciar_run()       — before any module runs
        2. persistir_modulo()  — after each module completes
        3. finalizar_run()     — after all modules have run

    All methods are no-ops when Supabase is unavailable.
    """

    def __init__(self, repositorio: RepositorioPEMAP | None = None):
        """Initialize the integrator.

        Args:
            repositorio: Optional pre-configured repository.
                         If None, creates a new one (which will attempt
                         to connect lazily on first use).
        """
        self._repo = repositorio or RepositorioPEMAP()

    @property
    def disponivel(self) -> bool:
        """Whether Supabase persistence is available."""
        return self._repo.disponivel

    # ========================================================================
    # 1. Pipeline start
    # ========================================================================

    def iniciar_run(self, contexto: "ContextoPipeline") -> None:
        """Create patient and pipeline_run records in Supabase.

        Sets contexto.paciente_uuid and contexto.run_uuid on success.
        No-op if Supabase is unavailable.
        """
        if not self.disponivel:
            contexto.adicionar_log(
                "supabase",
                "Supabase não disponível — persistência desativada",
                "WARN",
            )
            return

        try:
            # --- Create patient record ---
            paciente_uuid = self._repo.criar_paciente(contexto.perfil_paciente)
            if not paciente_uuid:
                contexto.adicionar_log(
                    "supabase",
                    "Falha ao criar paciente no Supabase",
                    "WARN",
                )
                return
            contexto.paciente_uuid = paciente_uuid

            # --- Create pipeline run ---
            idioma = "pt"
            if contexto.tradutor:
                idioma = getattr(contexto.tradutor, "idioma", "pt")

            config_snapshot: dict[str, Any] = {}
            if contexto.config and hasattr(contexto.config, "para_dict"):
                config_snapshot = contexto.config.para_dict()

            run_uuid = self._repo.criar_pipeline_run(
                paciente_uuid=paciente_uuid,
                idioma=idioma,
                config_snapshot=config_snapshot,
            )
            if not run_uuid:
                contexto.adicionar_log(
                    "supabase",
                    "Falha ao criar pipeline_run no Supabase",
                    "WARN",
                )
                return
            contexto.run_uuid = run_uuid

            # --- Update to "executando" ---
            self._repo.atualizar_pipeline_run(
                run_uuid,
                status="executando",
                inicio=datetime.now().isoformat(),
            )

            contexto.adicionar_log(
                "supabase",
                f"Pipeline run iniciado: {run_uuid}",
            )
        except Exception as e:
            contexto.adicionar_log(
                "supabase",
                f"Erro ao iniciar run no Supabase: {e}",
                "WARN",
            )

    # ========================================================================
    # 2. After each module
    # ========================================================================

    def persistir_modulo(
        self,
        contexto: "ContextoPipeline",
        nome_modulo: str,
        modulo: "ModuloPEMAP",
        resultado: "ResultadoModulo",
    ) -> None:
        """Persist a module's execution, LMO record, and results to Supabase.

        Called by PipelineDAG.executar() after each module completes.
        No-op if Supabase is unavailable or run was not created.
        """
        if not self.disponivel or not contexto.run_uuid:
            return

        try:
            # --- Register module execution ---
            inicio_iso = _ts_para_iso(getattr(modulo, "_tempo_inicio", 0.0))
            fim_iso = _ts_para_iso(getattr(modulo, "_tempo_fim", 0.0))

            modulo_uuid = self._repo.registrar_modulo_execucao(
                run_uuid=contexto.run_uuid,
                nome_modulo=nome_modulo,
                versao=getattr(modulo, "versao", "0.1.0"),
                status=str(modulo.status),
                fase_lmo=_normalizar_fase(modulo.status.fase_lmo),
                depende_de=list(getattr(modulo, "depende_de", [])),
                inicio=inicio_iso,
                fim=fim_iso,
                tempo_execucao_s=resultado.tempo_execucao_s,
                sucesso=resultado.sucesso,
                erro=resultado.erro,
            )

            if not modulo_uuid:
                return

            # --- Register LMO record ---
            if resultado.lmo:
                lmo = resultado.lmo
                lmo_uuid = self._repo.registrar_lmo(
                    modulo_execucao_uuid=modulo_uuid,
                    modulo=lmo.modulo,
                    construcao=lmo.construcao,
                    fase=_normalizar_fase(lmo.fase),
                )

                if lmo_uuid:
                    # Register bifurcations
                    for bif in lmo.bifurcacoes:
                        self._repo.registrar_bifurcacao_lmo(
                            lmo_uuid=lmo_uuid,
                            ponto=bif.ponto,
                            condicao_anterior=bif.condicao_anterior,
                            condicao_nova=bif.condicao_nova,
                            impacto=bif.impacto,
                        )

                    # Register events
                    for evento in lmo.eventos:
                        self._repo.registrar_evento_lmo(
                            lmo_uuid=lmo_uuid,
                            descricao=evento.descricao,
                            dados=evento.dados,
                        )

            # --- Register module results ---
            if resultado.dados:
                for chave, valor in resultado.dados.items():
                    self._repo.registrar_resultado_modulo(
                        modulo_execucao_uuid=modulo_uuid,
                        chave=str(chave),
                        valor=valor,
                    )
        except Exception as e:
            contexto.adicionar_log(
                "supabase",
                f"Erro ao persistir módulo '{nome_modulo}': {e}",
                "WARN",
            )

    # ========================================================================
    # 3. Pipeline end
    # ========================================================================

    def finalizar_run(
        self,
        contexto: "ContextoPipeline",
        registro: "RegistroPipeline",
    ) -> None:
        """Update pipeline_run status and flush all log entries to Supabase.

        Called by PipelineDAG.executar() after all modules have run.
        No-op if Supabase is unavailable or run was not created.
        """
        if not self.disponivel or not contexto.run_uuid:
            return

        try:
            # --- Count modules ---
            num_modulos = len(registro.modulos)
            num_ok = sum(
                1
                for m in registro.modulos
                if m.get("status") == "concluido"
            )

            # --- Update pipeline run ---
            self._repo.atualizar_pipeline_run(
                run_uuid=contexto.run_uuid,
                status="concluido" if registro.sucesso else "falhou",
                fim=datetime.now().isoformat(),
                sucesso=registro.sucesso,
                num_modulos=num_modulos,
                num_modulos_ok=num_ok,
            )

            # --- Flush all log entries ---
            for log_entry in contexto.log:
                # Skip supabase-internal logs to avoid recursive noise
                if log_entry.get("modulo") == "supabase":
                    continue
                self._repo.registrar_log(
                    run_uuid=contexto.run_uuid,
                    modulo=log_entry.get("modulo", ""),
                    mensagem=log_entry.get("mensagem", ""),
                    nivel=log_entry.get("nivel", "INFO"),
                )

            # --- Save audit trail as a report ---
            import json

            self._repo.salvar_relatorio(
                run_uuid=contexto.run_uuid,
                formato="json",
                idioma=getattr(contexto.tradutor, "idioma", "pt") if contexto.tradutor else "pt",
                conteudo=json.dumps(
                    contexto.para_dict(),
                    indent=2,
                    ensure_ascii=False,
                    default=str,
                ),
            )

            contexto.adicionar_log(
                "supabase",
                f"Pipeline run finalizado: {contexto.run_uuid} "
                f"({num_ok}/{num_modulos} módulos OK)",
            )
        except Exception as e:
            contexto.adicionar_log(
                "supabase",
                f"Erro ao finalizar run no Supabase: {e}",
                "WARN",
            )

    # ========================================================================
    # Simulation state helpers (called by simulation modules)
    # ========================================================================

    def persistir_simulacao_morpheus(
        self,
        contexto: "ContextoPipeline",
        modulo_execucao_nome: str,
        tempos: list[float],
        estados: list[list[float]],
        config: dict | None = None,
        condicoes_iniciais: dict | None = None,
    ) -> None:
        """Persist a Morpheus simulation time series.

        Args:
            contexto: Pipeline context with run_uuid
            modulo_execucao_nome: Name of the module that ran the simulation
            tempos: List of time points (hours)
            estados: List of state vectors (10 variables each)
            config: Simulation configuration
            condicoes_iniciais: Initial conditions
        """
        if not self.disponivel or not contexto.run_uuid:
            return

        try:
            # Find the module execution UUID
            # (We need to query for it since we stored it earlier)
            # For simplicity, we create a simulation record linked to the run
            # and use a placeholder module UUID (the last one registered)
            # In practice, the module should pass its execution UUID

            # Create simulation record
            sim_uuid = self._repo.criar_simulacao_morpheus(
                run_uuid=contexto.run_uuid,
                modulo_execucao_uuid=contexto._ultimo_modulo_uuid or "",
                config=config or {},
                condicoes_iniciais=condicoes_iniciais or {},
            )

            if not sim_uuid:
                return

            # Store state snapshots
            for t, estado in zip(tempos, estados):
                self._repo.registrar_estado_morpheus(
                    simulacao_uuid=sim_uuid,
                    tempo_h=t,
                    estado=estado,
                )
        except Exception as e:
            contexto.adicionar_log(
                "supabase",
                f"Erro ao persistir Morpheus: {e}",
                "WARN",
            )

    def persistir_simulacao_vivarium(
        self,
        contexto: "ContextoPipeline",
        modulo_execucao_nome: str,
        tempos: list[float],
        estados: list[list[float]],
        config: dict | None = None,
        condicoes_iniciais: dict | None = None,
    ) -> None:
        """Persist a Vivarium simulation time series."""
        if not self.disponivel or not contexto.run_uuid:
            return

        try:
            sim_uuid = self._repo.criar_simulacao_vivarium(
                run_uuid=contexto.run_uuid,
                modulo_execucao_uuid=contexto._ultimo_modulo_uuid or "",
                config=config or {},
                condicoes_iniciais=condicoes_iniciais or {},
            )

            if not sim_uuid:
                return

            for t, estado in zip(tempos, estados):
                self._repo.registrar_estado_vivarium(
                    simulacao_uuid=sim_uuid,
                    tempo_h=t,
                    estado=estado,
                )
        except Exception as e:
            contexto.adicionar_log(
                "supabase",
                f"Erro ao persistir Vivarium: {e}",
                "WARN",
            )

    def persistir_estado_acoplamento(
        self,
        contexto: "ContextoPipeline",
        tempo_h: float,
        estado: dict[str, float],
    ) -> None:
        """Persist a coupling state snapshot.

        Args:
            contexto: Pipeline context with run_uuid
            tempo_h: Time in hours
            estado: Dict with keys: tgfb_morpheus, tgfb_vivarium, rigidez,
                    cd8, massa_tumoral (at minimum)
        """
        if not self.disponivel or not contexto.run_uuid:
            return

        try:
            self._repo.registrar_estado_acoplamento(
                run_uuid=contexto.run_uuid,
                tempo_h=tempo_h,
                tgfb_morpheus=estado.get("tgfb_morpheus", 0.0),
                tgfb_vivarium=estado.get("tgfb_vivarium", 0.0),
                rigidez=estado.get("rigidez", 0.0),
                cd8=estado.get("cd8", 0.0),
                fator_infiltracao=estado.get("fator_infiltracao", 1.0),
                massa_tumoral=estado.get("massa_tumoral", 0.0),
                massa_morpheus=estado.get("massa_morpheus", estado.get("massa_tumoral", 0.0)),
                massa_vivarium=estado.get("massa_vivarium", estado.get("massa_tumoral", 0.0)),
            )
        except Exception as e:
            contexto.adicionar_log(
                "supabase",
                f"Erro ao persistir acoplamento: {e}",
                "WARN",
            )

    # ========================================================================
    # Therapeutic protocol helpers
    # ========================================================================

    def persistir_protocolo(
        self,
        contexto: "ContextoPipeline",
        fases_resumo: list[dict[str, Any]],
        duracao_total_dias: int = 93,
    ) -> None:
        """Persist therapeutic protocol execution results.

        Args:
            contexto: Pipeline context with run_uuid and paciente_uuid
            fases_resumo: List of phase summary dicts, each containing:
                          - nome: Phase name
                          - fase: Phase key (fase_01_desmascaramento, etc.)
                          - duracao_dias: Duration
                          - sucesso: Whether phase succeeded
                          - massa_tumoral_inicial/final: Optional
            duracao_total_dias: Total protocol duration
        """
        if not self.disponivel or not contexto.run_uuid or not contexto.paciente_uuid:
            return

        try:
            # Check if Phase 03 is validated
            fase03_validada = False
            if contexto.perfil_paciente and hasattr(contexto.perfil_paciente, "fase03_validada"):
                fase03_validada = contexto.perfil_paciente.fase03_validada

            protocolo_uuid = self._repo.criar_protocolo_execucao(
                run_uuid=contexto.run_uuid,
                paciente_uuid=contexto.paciente_uuid,
                fase03_validada=fase03_validada,
                duracao_total_dias=duracao_total_dias,
            )

            if not protocolo_uuid:
                return

            for fase_data in fases_resumo:
                fase_key = fase_data.get("fase", "")
                # Map to SQL CHECK constraint values
                fase_map = {
                    "fase_01": "fase_01_desmascaramento",
                    "fase_02": "fase_02_destruicao",
                    "fase_03": "fase_03_incineracao",
                    "fase_01_desmascaramento": "fase_01_desmascaramento",
                    "fase_02_destruicao": "fase_02_destruicao",
                    "fase_03_incineracao": "fase_03_incineracao",
                }
                fase_sql = fase_map.get(fase_key, fase_key)

                fase_uuid = self._repo.registrar_fase_execucao(
                    protocolo_uuid=protocolo_uuid,
                    fase=fase_sql,
                    nome=fase_data.get("nome", ""),
                    duracao_dias=fase_data.get("duracao_dias", 0),
                    sucesso=fase_data.get("sucesso", False),
                    massa_tumoral_inicial=fase_data.get("massa_tumoral_inicial"),
                    massa_tumoral_final=fase_data.get("massa_tumoral_final"),
                    reducao_percentual=fase_data.get("reducao_percentual"),
                    resumo=fase_data,
                )

                # Persist synthetic lethality results if present
                if fase_uuid and "letalidade_sintetica" in fase_data:
                    for ls in fase_data["letalidade_sintetica"]:
                        self._repo.registrar_letalidade_sintetica(
                            fase_uuid=fase_uuid,
                            tipo=ls.get("tipo", ""),
                            brca1_status=ls.get("brca1_status"),
                            brca2_status=ls.get("brca2_status"),
                            hrd_score=ls.get("hrd_score"),
                            hrd_status=ls.get("hrd_status"),
                            tp53_status=ls.get("tp53_status"),
                            concentracao_um=ls.get("concentracao_um"),
                            sensibilidade_total=ls.get("sensibilidade_total"),
                            eficiencia=ls.get("eficiencia"),
                            mortalidade_fracao=ls.get("mortalidade_fracao"),
                            validado=ls.get("validado", False),
                            justificativa=ls.get("justificativa"),
                            detalhes=ls.get("detalhes"),
                        )
        except Exception as e:
            contexto.adicionar_log(
                "supabase",
                f"Erro ao persistir protocolo: {e}",
                "WARN",
            )

    def __repr__(self) -> str:
        status = "disponível" if self.disponivel else "indisponível"
        return f"IntegradorSupabase({status})"
