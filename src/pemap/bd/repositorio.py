"""
Repository pattern for PEMAP pipeline data persistence in Supabase.

Provides CRUD operations for all entities in the PEMAP schema,
bridging the Python pipeline modules to the database.

Usage:
    from pemap.bd import RepositorioPEMAP

    repo = RepositorioPEMAP()
    paciente_uuid = repo.criar_paciente(perfil)
    run_uuid = repo.criar_pipeline_run(paciente_uuid, idioma="pt")
    repo.registrar_modulo_execucao(run_uuid, "genomica", status="concluido")
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Optional
from uuid import UUID, uuid4

from pemap.bd.cliente import ClienteSupabase, SUPABASE_DISPONIVEL


class RepositorioPEMAP:
    """Repository for storing and retrieving PEMAP pipeline data.

    All methods interact with the 'pemap' schema in Supabase.
    Methods gracefully handle the case where Supabase is not available
    by returning None or empty results.
    """

    def __init__(self, cliente: ClienteSupabase | None = None):
        """Initialize the repository.

        Args:
            cliente: Optional pre-configured Supabase client.
                     If None, will attempt to get the singleton.
        """
        self._cliente: ClienteSupabase | None = cliente
        self._disponivel = SUPABASE_DISPONIVEL

    @property
    def cliente(self) -> ClienteSupabase | None:
        """Lazily initialize the Supabase client."""
        if self._cliente is None and self._disponivel:
            try:
                self._cliente = ClienteSupabase.obter_instancia()
            except (ImportError, ValueError):
                self._disponivel = False
        return self._cliente

    @property
    def disponivel(self) -> bool:
        """Whether Supabase is available."""
        return self._disponivel and self.cliente is not None

    # ========================================================================
    # DOMAIN 1: Patient
    # ========================================================================

    def criar_paciente(self, perfil) -> str | None:
        """Create a patient record from a PerfilPaciente.

        Args:
            perfil: PerfilPaciente instance

        Returns:
            UUID of the created patient record, or None if unavailable
        """
        if not self.disponivel:
            return None

        dados_paciente = {
            "paciente_id": perfil.id,
            "nome": perfil.demograficos.nome,
            "idade": perfil.demograficos.idade,
            "sexo": perfil.demograficos.sexo,
            "peso_kg": perfil.demograficos.peso_kg,
            "altura_cm": perfil.demograficos.altura_cm,
        }
        result = self.cliente.tabela("pacientes").insert(dados_paciente).execute()
        paciente_uuid = result.data[0]["id"] if result.data else None

        if paciente_uuid:
            self._inserir_dados_genomicos(paciente_uuid, perfil)
            self._inserir_dados_clinicos(paciente_uuid, perfil)
            self._inserir_dados_laboratoriais(paciente_uuid, perfil)
            self._inserir_metadados(paciente_uuid, perfil)
            self._inserir_variantes(paciente_uuid, perfil)

        return paciente_uuid

    def _inserir_dados_genomicos(self, paciente_uuid: str, perfil) -> None:
        """Insert genomic data for a patient."""
        g = perfil.genomicos
        dados = {
            "paciente_uuid": paciente_uuid,
            "tp53": g.tp53.value if hasattr(g.tp53, "value") else str(g.tp53),
            "tp53_mutacao": g.tp53_mutacao,
            "brca1": g.brca1.value if hasattr(g.brca1, "value") else str(g.brca1),
            "brca2": g.brca2.value if hasattr(g.brca2, "value") else str(g.brca2),
            "hrd_score": g.hrd_score,
            "hrd_status": g.hrd_status.value if hasattr(g.hrd_status, "value") else str(g.hrd_status),
            "hrd_componentes": g.hrd_componentes,
        }
        self.cliente.tabela("dados_genomicos").insert(dados).execute()

    def _inserir_dados_clinicos(self, paciente_uuid: str, perfil) -> None:
        """Insert clinical data for a patient."""
        c = perfil.clinicos
        dados = {
            "paciente_uuid": paciente_uuid,
            "diagnostico": c.diagnostico,
            "estadiamento": c.estadiamento,
            "ca125_inicial": c.ca125_inicial,
            "tratamentos_anteriores": c.tratamentos_anteriores,
            "comorbidades": c.comorbidades,
            "cirurgia_realizada": c.cirurgia_realizada,
            "quimioterapia_ativa": c.quimioterapia_ativa,
        }
        self.cliente.tabela("dados_clinicos").insert(dados).execute()

    def _inserir_dados_laboratoriais(self, paciente_uuid: str, perfil) -> None:
        """Insert lab results for a patient."""
        if not perfil.laboratoriais:
            return
        dados = [
            {"paciente_uuid": paciente_uuid, "chave": k, "valor": v}
            for k, v in perfil.laboratoriais.items()
        ]
        self.cliente.tabela("dados_laboratoriais").insert(dados).execute()

    def _inserir_metadados(self, paciente_uuid: str, perfil) -> None:
        """Insert patient metadata."""
        if not perfil.metadados:
            return
        dados = [
            {"paciente_uuid": paciente_uuid, "chave": k, "valor": str(v)}
            for k, v in perfil.metadados.items()
        ]
        self.cliente.tabela("metadados_paciente").insert(dados).execute()

    def _inserir_variantes(self, paciente_uuid: str, perfil) -> None:
        """Insert genomic variants for a patient."""
        variantes = []
        for var in perfil.genomicos.variantes:
            variantes.append({
                "paciente_uuid": paciente_uuid,
                "gene": var.gene,
                "cromossomo": var.cromossomo,
                "posicao": var.posicao,
                "ref": var.ref,
                "alt": var.alt,
                "mudanca_proteica": var.mudanca_proteica,
                "consequencia": var.consequencia,
                "impacto_vep": var.impacto_vep,
                "frequencia_alelica": var.frequencia_alelica,
                "cobertura": var.cobertura,
            })
        # Also insert TP53 variant if present
        if perfil.genomicos.tp53_variante:
            v = perfil.genomicos.tp53_variante
            variantes.append({
                "paciente_uuid": paciente_uuid,
                "gene": v.gene, "cromossomo": v.cromossomo, "posicao": v.posicao,
                "ref": v.ref, "alt": v.alt, "mudanca_proteica": v.mudanca_proteica,
                "consequencia": v.consequencia, "impacto_vep": v.impacto_vep,
                "frequencia_alelica": v.frequencia_alelica, "cobertura": v.cobertura,
            })
        # BRCA1 variant
        if perfil.genomicos.brca1_variante:
            v = perfil.genomicos.brca1_variante
            variantes.append({
                "paciente_uuid": paciente_uuid,
                "gene": v.gene, "cromossomo": v.cromossomo, "posicao": v.posicao,
                "ref": v.ref, "alt": v.alt, "mudanca_proteica": v.mudanca_proteica,
                "consequencia": v.consequencia, "impacto_vep": v.impacto_vep,
                "frequencia_alelica": v.frequencia_alelica, "cobertura": v.cobertura,
            })
        if variantes:
            self.cliente.tabela("variantes_genomicas").insert(variantes).execute()

    def obter_paciente(self, paciente_id: str) -> dict | None:
        """Get a patient by their paciente_id."""
        if not self.disponivel:
            return None
        result = (
            self.cliente.tabela("pacientes")
            .select("*, dados_genomicos(*), dados_clinicos(*), dados_laboratoriais(*), variantes_genomicas(*), metadados_paciente(*)")
            .eq("paciente_id", paciente_id)
            .execute()
        )
        return result.data[0] if result.data else None

    # ========================================================================
    # DOMAIN 2: Pipeline Execution
    # ========================================================================

    def criar_pipeline_run(
        self,
        paciente_uuid: str,
        idioma: str = "pt",
        config_snapshot: dict | None = None,
    ) -> str | None:
        """Create a new pipeline run record.

        Args:
            paciente_uuid: UUID of the patient
            idioma: Language code (pt, en, es)
            config_snapshot: Configuration used for this run

        Returns:
            UUID of the created pipeline run
        """
        if not self.disponivel:
            return None

        dados = {
            "paciente_uuid": paciente_uuid,
            "idioma": idioma,
            "status": "pendente",
            "config_snapshot": config_snapshot or {},
        }
        result = self.cliente.tabela("pipeline_runs").insert(dados).execute()
        return result.data[0]["id"] if result.data else None

    def atualizar_pipeline_run(
        self,
        run_uuid: str,
        status: str | None = None,
        inicio: str | None = None,
        fim: str | None = None,
        sucesso: bool | None = None,
        num_modulos: int | None = None,
        num_modulos_ok: int | None = None,
    ) -> None:
        """Update a pipeline run record."""
        if not self.disponivel:
            return

        dados: dict[str, Any] = {}
        if status is not None:
            dados["status"] = status
        if inicio is not None:
            dados["inicio"] = inicio
        if fim is not None:
            dados["fim"] = fim
        if sucesso is not None:
            dados["sucesso"] = sucesso
        if num_modulos is not None:
            dados["num_modulos"] = num_modulos
        if num_modulos_ok is not None:
            dados["num_modulos_ok"] = num_modulos_ok

        if dados:
            self.cliente.tabela("pipeline_runs").eq("id", run_uuid).update(dados).execute()

    def registrar_modulo_execucao(
        self,
        run_uuid: str,
        nome_modulo: str,
        status: str = "pendente",
        versao: str = "0.1.0",
        fase_lmo: str = "inicio",
        depende_de: list[str] | None = None,
        ordem_execucao: int | None = None,
        inicio: str | None = None,
        fim: str | None = None,
        tempo_execucao_s: float = 0.0,
        sucesso: bool = False,
        erro: str | None = None,
    ) -> str | None:
        """Register a module execution within a pipeline run."""
        if not self.disponivel:
            return None

        dados = {
            "pipeline_run_uuid": run_uuid,
            "nome_modulo": nome_modulo,
            "versao": versao,
            "status": status,
            "fase_lmo": fase_lmo,
            "depende_de": depende_de or [],
            "ordem_execucao": ordem_execucao,
            "inicio": inicio,
            "fim": fim,
            "tempo_execucao_s": tempo_execucao_s,
            "sucesso": sucesso,
            "erro": erro,
        }
        result = self.cliente.tabela("modulo_execucoes").insert(dados).execute()
        return result.data[0]["id"] if result.data else None

    def registrar_resultado_modulo(
        self,
        modulo_execucao_uuid: str,
        chave: str,
        valor: Any,
        tipo: str = "json",
    ) -> None:
        """Store a module's output data."""
        if not self.disponivel:
            return

        dados = {
            "modulo_execucao_uuid": modulo_execucao_uuid,
            "chave": chave,
            "valor": json.dumps(valor) if not isinstance(valor, str) else valor,
            "tipo": tipo,
        }
        self.cliente.tabela("modulo_resultados").insert(dados).execute()

    def registrar_log(
        self,
        run_uuid: str,
        modulo: str,
        mensagem: str,
        nivel: str = "INFO",
    ) -> None:
        """Add a log entry for a pipeline run."""
        if not self.disponivel:
            return

        self.cliente.tabela("pipeline_logs").insert({
            "pipeline_run_uuid": run_uuid,
            "modulo": modulo,
            "nivel": nivel,
            "mensagem": mensagem,
        }).execute()

    # ========================================================================
    # DOMAIN 3: LMO Observability
    # ========================================================================

    def registrar_lmo(
        self,
        modulo_execucao_uuid: str,
        modulo: str,
        construcao: str,
        fase: str = "inicio",
    ) -> str | None:
        """Create an LMO record for a module execution."""
        if not self.disponivel:
            return None

        result = self.cliente.tabela("lmo_registros").insert({
            "modulo_execucao_uuid": modulo_execucao_uuid,
            "modulo": modulo,
            "construcao": construcao,
            "fase": fase,
        }).execute()
        return result.data[0]["id"] if result.data else None

    def atualizar_fase_lmo(self, lmo_uuid: str, nova_fase: str) -> None:
        """Update the LMO phase (inicio → meio → completude)."""
        if not self.disponivel:
            return
        self.cliente.tabela("lmo_registros").eq("id", lmo_uuid).update({
            "fase": nova_fase,
            "timestamp_ultima_atualizacao": datetime.now().isoformat(),
        }).execute()

    def registrar_bifurcacao_lmo(
        self,
        lmo_uuid: str,
        ponto: str,
        condicao_anterior: str,
        condicao_nova: str,
        impacto: str,
    ) -> None:
        """Register a bifurcation (decision point) in the LMO record."""
        if not self.disponivel:
            return
        self.cliente.tabela("lmo_bifurcacoes").insert({
            "lmo_registro_uuid": lmo_uuid,
            "ponto": ponto,
            "condicao_anterior": condicao_anterior,
            "condicao_nova": condicao_nova,
            "impacto": impacto,
        }).execute()

    def registrar_evento_lmo(
        self,
        lmo_uuid: str,
        descricao: str,
        dados: dict | None = None,
    ) -> None:
        """Log an LMO event."""
        if not self.disponivel:
            return
        self.cliente.tabela("lmo_eventos").insert({
            "lmo_registro_uuid": lmo_uuid,
            "descricao": descricao,
            "dados": dados or {},
        }).execute()

    # ========================================================================
    # DOMAIN 4-5: Simulation States (Morpheus & Vivarium)
    # ========================================================================

    def criar_simulacao_morpheus(
        self,
        run_uuid: str,
        modulo_execucao_uuid: str,
        config: dict | None = None,
        condicoes_iniciais: dict | None = None,
    ) -> str | None:
        """Create a Morpheus simulation record."""
        if not self.disponivel:
            return None
        result = self.cliente.tabela("morpheus_simulacoes").insert({
            "pipeline_run_uuid": run_uuid,
            "modulo_execucao_uuid": modulo_execucao_uuid,
            "config": config or {},
            "condicoes_iniciais": condicoes_iniciais or {},
        }).execute()
        return result.data[0]["id"] if result.data else None

    def registrar_estado_morpheus(
        self,
        simulacao_uuid: str,
        tempo_h: float,
        estado: list[float],
        estado_nomes: list[str] | None = None,
    ) -> None:
        """Store a Morpheus state snapshot at a given time.

        Args:
            simulacao_uuid: Morpheus simulation UUID
            tempo_h: Time in hours
            estado: State vector (10 values for Morpheus)
            estado_nomes: Optional names for each state variable
        """
        if not self.disponivel:
            return

        nomes = estado_nomes or [
            "rigidez_kpa", "colageno_i", "colageno_iii", "cafs",
            "tgf_beta", "mmp2", "mmp9", "fak_atividade",
            "integrina_beta1", "massa_tumoral",
        ]
        dados: dict[str, Any] = {
            "morpheus_simulacao_uuid": simulacao_uuid,
            "tempo_h": tempo_h,
        }
        for i, nome in enumerate(nomes):
            if i < len(estado):
                dados[nome] = estado[i]
        dados["estado_completo"] = estado

        self.cliente.tabela("morpheus_estados").insert(dados).execute()

    def criar_simulacao_vivarium(
        self,
        run_uuid: str,
        modulo_execucao_uuid: str,
        config: dict | None = None,
        condicoes_iniciais: dict | None = None,
    ) -> str | None:
        """Create a Vivarium simulation record."""
        if not self.disponivel:
            return None
        result = self.cliente.tabela("vivarium_simulacoes").insert({
            "pipeline_run_uuid": run_uuid,
            "modulo_execucao_uuid": modulo_execucao_uuid,
            "config": config or {},
            "condicoes_iniciais": condicoes_iniciais or {},
        }).execute()
        return result.data[0]["id"] if result.data else None

    def registrar_estado_vivarium(
        self,
        simulacao_uuid: str,
        tempo_h: float,
        estado: list[float],
    ) -> None:
        """Store a Vivarium state snapshot at a given time."""
        if not self.disponivel:
            return

        nomes = [
            "cd8", "tregs", "ifng", "tgf_beta", "il10",
            "pdl1_tumor", "pd1_t", "glicose", "lactato", "ph",
            "vegf", "massa_tumoral",
        ]
        dados: dict[str, Any] = {
            "vivarium_simulacao_uuid": simulacao_uuid,
            "tempo_h": tempo_h,
        }
        for i, nome in enumerate(nomes):
            if i < len(estado):
                dados[nome] = estado[i]
        dados["estado_completo"] = estado

        self.cliente.tabela("vivarium_estados").insert(dados).execute()

    # ========================================================================
    # DOMAIN 6: Coupling
    # ========================================================================

    def registrar_estado_acoplamento(
        self,
        run_uuid: str,
        tempo_h: float,
        tgfb_morpheus: float,
        tgfb_vivarium: float,
        rigidez: float,
        cd8: float,
        fator_infiltracao: float,
        massa_tumoral: float,
        massa_morpheus: float,
        massa_vivarium: float,
    ) -> None:
        """Store a coupling state snapshot."""
        if not self.disponivel:
            return
        self.cliente.tabela("acoplamento_estados").insert({
            "pipeline_run_uuid": run_uuid,
            "tempo_h": tempo_h,
            "tgfb_morpheus": tgfb_morpheus,
            "tgfb_vivarium": tgfb_vivarium,
            "rigidez": rigidez,
            "cd8": cd8,
            "fator_infiltracao": fator_infiltracao,
            "massa_tumoral": massa_tumoral,
            "massa_morpheus": massa_morpheus,
            "massa_vivarium": massa_vivarium,
        }).execute()

    # ========================================================================
    # DOMAIN 7: Therapeutic Protocol
    # ========================================================================

    def criar_protocolo_execucao(
        self,
        run_uuid: str,
        paciente_uuid: str,
        fase03_validada: bool = False,
        duracao_total_dias: int = 93,
    ) -> str | None:
        """Create a protocol execution record."""
        if not self.disponivel:
            return None
        result = self.cliente.tabela("protocolo_execucoes").insert({
            "pipeline_run_uuid": run_uuid,
            "paciente_uuid": paciente_uuid,
            "fase03_validada": fase03_validada,
            "duracao_total_dias": duracao_total_dias,
        }).execute()
        return result.data[0]["id"] if result.data else None

    def registrar_fase_execucao(
        self,
        protocolo_uuid: str,
        fase: str,
        nome: str,
        duracao_dias: int,
        inicio: str | None = None,
        fim: str | None = None,
        sucesso: bool = False,
        massa_tumoral_inicial: float | None = None,
        massa_tumoral_final: float | None = None,
        reducao_percentual: float | None = None,
        resumo: dict | None = None,
    ) -> str | None:
        """Register a phase execution within a protocol."""
        if not self.disponivel:
            return None
        result = self.cliente.tabela("fase_execucoes").insert({
            "protocolo_execucao_uuid": protocolo_uuid,
            "fase": fase,
            "nome": nome,
            "duracao_dias": duracao_dias,
            "inicio": inicio,
            "fim": fim,
            "sucesso": sucesso,
            "massa_tumoral_inicial": massa_tumoral_inicial,
            "massa_tumoral_final": massa_tumoral_final,
            "reducao_percentual": reducao_percentual,
            "resumo": resumo or {},
        }).execute()
        return result.data[0]["id"] if result.data else None

    def registrar_farmaco(
        self,
        fase_uuid: str,
        farmaco: str,
        mecanismo: str,
        concentracao_um: float,
        dia_inicio: int,
        dia_fim: int | None = None,
        dose_mg: float | None = None,
        frequencia: str | None = None,
    ) -> None:
        """Register a drug administration within a phase."""
        if not self.disponivel:
            return
        self.cliente.tabela("farmaco_administracoes").insert({
            "fase_execucao_uuid": fase_uuid,
            "farmaco": farmaco,
            "mecanismo": mecanismo,
            "concentracao_um": concentracao_um,
            "dia_inicio": dia_inicio,
            "dia_fim": dia_fim,
            "dose_mg": dose_mg,
            "frequencia": frequencia,
        }).execute()

    def registrar_letalidade_sintetica(
        self,
        fase_uuid: str,
        tipo: str,
        brca1_status: str | None = None,
        brca2_status: str | None = None,
        hrd_score: float | None = None,
        hrd_status: str | None = None,
        tp53_status: str | None = None,
        concentracao_um: float | None = None,
        sensibilidade_total: float | None = None,
        eficiencia: float | None = None,
        mortalidade_fracao: float | None = None,
        validado: bool = False,
        justificativa: str | None = None,
        detalhes: dict | None = None,
    ) -> None:
        """Store a synthetic lethality calculation result."""
        if not self.disponivel:
            return
        self.cliente.tabela("letalidade_sintetica_resultados").insert({
            "fase_execucao_uuid": fase_uuid,
            "tipo": tipo,
            "brca1_status": brca1_status,
            "brca2_status": brca2_status,
            "hrd_score": hrd_score,
            "hrd_status": hrd_status,
            "tp53_status": tp53_status,
            "concentracao_um": concentracao_um,
            "sensibilidade_total": sensibilidade_total,
            "eficiencia": eficiencia,
            "mortalidade_fracao": mortalidade_fracao,
            "validado": validado,
            "justificativa": justificativa,
            "detalhes": detalhes or {},
        }).execute()

    # ========================================================================
    # DOMAIN 8: AlphaFold
    # ========================================================================

    def registrar_alphafold(
        self,
        run_uuid: str,
        proteina_alvo: str,
        farmaco: str,
        confidence_score: float | None = None,
        kd: float | None = None,
        ki: float | None = None,
        ic50: float | None = None,
        docking_score: float | None = None,
        detalhes: dict | None = None,
    ) -> None:
        """Store an AlphaFold docking result."""
        if not self.disponivel:
            return
        self.cliente.tabela("alphafold_resultados").insert({
            "pipeline_run_uuid": run_uuid,
            "proteina_alvo": proteina_alvo,
            "farmaco": farmaco,
            "confidence_score": confidence_score,
            "kd": kd,
            "ki": ki,
            "ic50": ic50,
            "docking_score": docking_score,
            "detalhes": detalhes or {},
        }).execute()

    # ========================================================================
    # DOMAIN 9: Reports
    # ========================================================================

    def salvar_relatorio(
        self,
        run_uuid: str,
        formato: str,
        idioma: str,
        conteudo: str,
        caminho_arquivo: str | None = None,
    ) -> None:
        """Save a generated report."""
        if not self.disponivel:
            return
        self.cliente.tabela("relatorios").insert({
            "pipeline_run_uuid": run_uuid,
            "formato": formato,
            "idioma": idioma,
            "conteudo": conteudo,
            "caminho_arquivo": caminho_arquivo,
        }).execute()

    # ========================================================================
    # DOMAIN 10: Historical Queries
    # ========================================================================

    def historico_paciente(self, paciente_id: str) -> list[dict]:
        """Get all pipeline runs for a patient.

        Returns:
            List of pipeline run records, newest first
        """
        if not self.disponivel:
            return []

        paciente = self.obter_paciente(paciente_id)
        if not paciente:
            return []

        result = (
            self.cliente.tabela("pipeline_runs")
            .select("*, modulo_execucoes(nome_modulo, status, tempo_execucao_s)")
            .eq("paciente_uuid", paciente["id"])
            .order("criado_em", desc=True)
            .execute()
        )
        return result.data if result.data else []

    def obter_resultados_run(self, run_uuid: str) -> dict | None:
        """Get complete results for a pipeline run.

        Returns:
            Dict with run info, module executions, and results
        """
        if not self.disponivel:
            return None

        result = (
            self.cliente.tabela("pipeline_runs")
            .select(
                "*, "
                "modulo_execucoes(*, modulo_resultados(*), lmo_registros(*, lmo_bifurcacoes(*), lmo_eventos(*))), "
                "morpheus_simulacoes(*, morpheus_estados(*)), "
                "vivarium_simulacoes(*, vivarium_estados(*)), "
                "acoplamento_estados(*), "
                "protocolo_execucoes(*, fase_execucoes(*, farmaco_administracoes(*), letalidade_sintetica_resultados(*))), "
                "alphafold_resultados(*), "
                "relatorios(*)"
            )
            .eq("id", run_uuid)
            .execute()
        )
        return result.data[0] if result.data else None

    def listar_pacientes(self, limite: int = 100) -> list[dict]:
        """List all patients with their latest pipeline run."""
        if not self.disponivel:
            return []
        result = (
            self.cliente.tabela("pacientes")
            .select("id, paciente_id, nome, idade, sexo, criado_em, dados_genomicos(brca1, hrd_status, fase03_validada)")
            .order("criado_em", desc=True)
            .limit(limite)
            .execute()
        )
        return result.data if result.data else []

    def series_temporais_morpheus(self, simulacao_uuid: str) -> list[dict]:
        """Get Morpheus state time series for a simulation."""
        if not self.disponivel:
            return []
        result = (
            self.cliente.tabela("morpheus_estados")
            .select("*")
            .eq("morpheus_simulacao_uuid", simulacao_uuid)
            .order("tempo_h")
            .execute()
        )
        return result.data if result.data else []

    def series_temporais_vivarium(self, simulacao_uuid: str) -> list[dict]:
        """Get Vivarium state time series for a simulation."""
        if not self.disponivel:
            return []
        result = (
            self.cliente.tabela("vivarium_estados")
            .select("*")
            .eq("vivarium_simulacao_uuid", simulacao_uuid)
            .order("tempo_h")
            .execute()
        )
        return result.data if result.data else []

    def auditoria_run(self, run_uuid: str) -> list[dict]:
        """Get full audit trail for a pipeline run."""
        if not self.disponivel:
            return []
        result = (
            self.cliente.tabela("auditoria_pipeline")
            .select("*")
            .eq("pipeline_run_uuid", run_uuid)
            .order("timestamp")
            .execute()
        )
        return result.data if result.data else []
