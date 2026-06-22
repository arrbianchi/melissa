"""
PEMAP — Script de Execução de Simulação
========================================

Permite escolher entre o pipeline PEMAP modular (novo) e o caminho
legacy (orquestrador original) para executar simulações do Gêmeo Digital.

Uso:
  # Pipeline PEMAP modular (recomendado para novos pacientes)
  python rodar_simulacao.py --pipeline --paciente configs/melissa.yaml

  # Caminho legacy (orquestrador original, apenas Melissa)
  python rodar_simulacao.py --legacy

  # Pipeline com idioma em inglês
  python rodar_simulacao.py --pipeline --paciente configs/melissa.yaml --idioma en

Autor: PEMAP Team
Data: 2026-04-27
"""

import argparse
import os
import sys
from pathlib import Path

# Adicionar diretório pai ao path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))


def _carregar_env():
    """Load .env file if present (without requiring python-dotenv)."""
    env_path = PROJECT_ROOT / ".env"
    if not env_path.exists():
        return
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


def executar_pipeline_pemap(caminho_paciente: str, idioma: str = "pt", output: str = "dados/processados/", supabase: bool = True):
    """Executa o pipeline PEMAP modular (novo sistema).

    Args:
        caminho_paciente: Caminho para o arquivo YAML/JSON do paciente.
        idioma: Código do idioma (pt, en, es).
        output: Diretório de saída para resultados.
        supabase: Se True, tenta persistir dados no Supabase.
    """
    print("\n" + "=" * 70)
    print("  PEMAP — Pipeline Modular (Novo Sistema)")
    print("=" * 70)

    try:
        from pemap.paciente.perfil import PerfilPaciente
        from pemap.core.contexto import ContextoPipeline
        from pemap.modulos.registro_modulos import criar_pipeline_padrao
        from pemap.i18n.tradutor import Tradutor
    except ImportError as e:
        print(f"\n❌ Erro: Pacote PEMAP não disponível: {e}")
        print("   Instale com: pip install -e .")
        return 1

    # --- Supabase: initialize repository (graceful) ---
    repositorio = None
    if supabase and os.environ.get("PEMAP_SUPABASE_DISABLED") != "1":
        try:
            from pemap.bd import RepositorioPEMAP

            repositorio = RepositorioPEMAP()
            if repositorio.disponivel:
                print(f"\n  ✓ Supabase conectado: {repositorio.cliente.url}")
                print(f"    Dados serão persistidos no schema PEMAP")
            else:
                print(f"\n  ⚠ Supabase não disponível — executando sem persistência")
                print(f"    Para conectar: copie .env.example → .env e preencha as credenciais")
                repositorio = None
        except ImportError:
            print(f"\n  ⚠ supabase-py não instalado — executando sem persistência")
            print(f"    Para habilitar: pip install -e '.[supabase]'")
        except Exception as e:
            print(f"\n  ⚠ Erro ao conectar Supabase: {e}")
            print(f"    Executando sem persistência")
            repositorio = None
    else:
        print(f"\n  ℹ Persistência Supabase desativada")

    # 1. Carregar perfil do paciente
    print(f"\n→ Carregando perfil do paciente: {caminho_paciente}")
    caminho = Path(caminho_paciente)
    if not caminho.exists():
        print(f"❌ Arquivo não encontrado: {caminho_paciente}")
        return 1

    try:
        if caminho.suffix == ".json":
            perfil = PerfilPaciente.de_json(caminho)
        else:
            perfil = PerfilPaciente.de_yaml(caminho)
    except Exception as e:
        print(f"❌ Erro ao carregar perfil: {e}")
        return 1

    print(f"  ✓ Paciente: {perfil.id}")
    print(f"    TP53: {perfil.genomicos.tp53.value}")
    print(f"    BRCA1: {perfil.genomicos.brca1.value}")
    print(f"    HRD: {perfil.genomicos.hrd_status.value} (score={perfil.genomicos.hrd_score})")
    print(f"    Fase 03 validada: {perfil.fase03_validada}")

    # 2. Criar pipeline
    print("\n→ Criando pipeline DAG...")
    pipeline = criar_pipeline_padrao()
    ordem = pipeline.validar()
    print(f"  ✓ Módulos: {', '.join(ordem)}")

    # 3. Executar
    print("\n→ Executando pipeline...")
    tradutor = Tradutor(idioma)
    contexto = ContextoPipeline(
        perfil_paciente=perfil,
        tradutor=tradutor,
        repositorio=repositorio,
    )

    try:
        contexto = pipeline.executar(contexto)
    except Exception as e:
        print(f"\n❌ Erro durante execução: {e}")
        import traceback
        traceback.print_exc()
        return 1

    # 4. Mostrar resultados
    print("\n" + "=" * 70)
    print("  Resultados do Pipeline")
    print("=" * 70)

    sucesso_total = True
    for nome, resultado in contexto.resultados.items():
        status = "✓" if resultado.sucesso else "✗"
        tempo = f"{resultado.tempo_execucao_s:.3f}s" if resultado.tempo_execucao_s else "N/A"
        print(f"  {status} {nome}: {resultado.status.value} ({tempo})")
        if not resultado.sucesso:
            sucesso_total = False
            if resultado.erro:
                print(f"      Erro: {resultado.erro}")

    # 5. Auditoria
    print("\n  Auditoria:")
    registro = pipeline.registro
    print(f"    Início: {registro.inicio}")
    print(f"    Fim: {registro.fim}")

    # 6. Salvar resultados
    output_dir = Path(output)
    output_dir.mkdir(parents=True, exist_ok=True)

    import json
    auditoria_path = output_dir / "auditoria_pipeline.json"
    with open(auditoria_path, "w", encoding="utf-8") as f:
        json.dump(contexto.para_dict(), f, indent=2, ensure_ascii=False, default=str)
    print(f"\n  ✓ Auditoria salva em: {auditoria_path}")

    # 7. Supabase summary
    if contexto.run_uuid:
        print(f"  ✓ Pipeline run persistido no Supabase: {contexto.run_uuid}")
    elif repositorio is not None:
        print(f"  ⚠ Run não foi persistida no Supabase (verifique os logs)")

    if sucesso_total:
        print("\n" + "=" * 70)
        print("  ✓ Pipeline PEMAP concluído com sucesso!")
        print("=" * 70)
        return 0
    else:
        print("\n" + "=" * 70)
        print("  ⚠ Pipeline concluído com avisos/falhas")
        print("=" * 70)
        return 1


def executar_legacy(verbose: bool = False):
    """Executa o caminho legacy (orquestrador original do Gêmeo Digital).

    Args:
        verbose: Se True, imprime informações detalhadas.
    """
    print("\n" + "=" * 70)
    print("  PEMAP — Gêmeo Digital (Caminho Legacy)")
    print("=" * 70)

    try:
        from base_gemeo_digital import ConfiguradorGemeoDigital
        from orquestrador_gemeo_digital import OrquestradorGemeoDigital
    except ImportError as e:
        print(f"\n❌ Erro: Módulos legacy não disponíveis: {e}")
        print("   Verifique se está executando do diretório raiz do projeto.")
        return 1

    try:
        orq = OrquestradorGemeoDigital(verbose=verbose)
        orq.inicializar_gemeo_digital()

        print("\n→ Executando Fase 01 (Desmascaramento Imune, 42 dias)...")
        orq.simular_fase_01_desmascaramento_imune(duracao_dias=42)

        relatorio = orq.gerar_relatorio_resumo()

        print("\n📊 Resumo da Simulação:")
        print(f"  Rigidez: {relatorio['morpheus_resumo']['rigidez_inicial_kpa']:.1f} → "
              f"{relatorio['morpheus_resumo']['rigidez_final_kpa']:.1f} kPa")
        print(f"  CD8+: {relatorio['vivarium_resumo']['cd8_inicial']:.0f} → "
              f"{relatorio['vivarium_resumo']['cd8_final']:.0f} células/mm²")

        print("\n" + "=" * 70)
        print("  ✓ Simulação legacy concluída!")
        print("=" * 70)
        return 0

    except Exception as e:
        print(f"\n❌ Erro durante simulação legacy: {e}")
        import traceback
        traceback.print_exc()
        return 1


def main():
    """Ponto de entrada principal."""
    parser = argparse.ArgumentParser(
        description="PEMAP — Script de Execução de Simulação",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos:
  # Pipeline PEMAP modular (recomendado)
  python rodar_simulacao.py --pipeline --paciente configs/melissa.yaml

  # Caminho legacy (orquestrador original)
  python rodar_simulacao.py --legacy

  # Pipeline com idioma em inglês
  python rodar_simulacao.py --pipeline --paciente configs/melissa.yaml --idioma en
        """,
    )

    # Mutuamente exclusivo: pipeline vs legacy
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument(
        "--pipeline",
        action="store_true",
        help="Usar o pipeline PEMAP modular (novo sistema)",
    )
    grupo.add_argument(
        "--legacy",
        action="store_true",
        help="Usar o caminho legacy (orquestrador original)",
    )

    # Opções do pipeline
    parser.add_argument(
        "--paciente",
        type=str,
        default="configs/melissa.yaml",
        help="Caminho para o arquivo do paciente (YAML/JSON)",
    )
    parser.add_argument(
        "--idioma",
        type=str,
        default="pt",
        choices=["pt", "en", "es"],
        help="Idioma do relatório",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="dados/processados/",
        help="Diretório de saída para resultados",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Saída detalhada",
    )
    parser.add_argument(
        "--no-supabase",
        action="store_true",
        help="Desativar persistência no Supabase (apenas execução local)",
    )

    args = parser.parse_args()

    # Load .env before running
    _carregar_env()

    if args.pipeline:
        return executar_pipeline_pemap(
            caminho_paciente=args.paciente,
            idioma=args.idioma,
            output=args.output,
            supabase=not args.no_supabase,
        )
    elif args.legacy:
        return executar_legacy(verbose=args.verbose)


if __name__ == "__main__":
    sys.exit(main())
@@@ SCRIPT INICIO 
