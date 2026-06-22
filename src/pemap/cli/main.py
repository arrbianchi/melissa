"""
Clinical decision support CLI for PEMAP.

Commands:
    pemap run       — Execute the pipeline for a patient
    pemap report    — Generate a report from the last analysis
    pemap status    — Show module status (LMO)
    pemap validate  — Validate patient data before pipeline
    pemap init      — Create a patient template file
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click

from pemap.i18n.tradutor import Tradutor


@click.group()
@click.option(
    "--idioma",
    default="pt",
    type=click.Choice(["pt", "en", "es"]),
    help="Output language",
)
@click.pass_context
def main(ctx: click.Context, idioma: str):
    """PEMAP - Pipeline de Análise Oncológica"""
    ctx.ensure_object(dict)
    ctx.obj["tradutor"] = Tradutor(idioma)
    ctx.obj["idioma"] = idioma


@main.command()
@click.option(
    "--paciente",
    required=True,
    type=click.Path(exists=True),
    help="Path to patient YAML/JSON file",
)
@click.option(
    "--output",
    default="dados/processados/",
    help="Output directory for results",
)
@click.option(
    "--modulo",
    default=None,
    help="Execute only up to this module (partial execution)",
)
@click.option(
    "--config",
    default=None,
    type=click.Path(exists=True),
    help="Additional config YAML file",
)
@click.pass_context
def run(ctx: click.Context, paciente: str, output: str, modulo: str | None, config: str | None):
    """Execute the PEMAP pipeline for a patient."""
    t: Tradutor = ctx.obj["tradutor"]

    click.echo(t.t("pipeline.iniciando"))

    # Load patient profile
    from pemap.paciente.perfil import PerfilPaciente

    paciente_path = Path(paciente)
    if paciente_path.suffix == ".json":
        perfil = PerfilPaciente.de_json(paciente_path)
    else:
        perfil = PerfilPaciente.de_yaml(paciente_path)

    click.echo(f"  {t.t('relatorio.paciente')}: {perfil.demograficos.nome or perfil.id}")
    click.echo(f"  {t.t('relatorio.diagnostico')}: {perfil.clinicos.diagnostico}")

    # Create configuration
    from pemap.core.configuracao import ConfiguracaoCamadas

    config_camadas = ConfiguracaoCamadas()

    # Load additional config if provided
    if config:
        import yaml

        with open(config, "r", encoding="utf-8") as f:
            config_usuario = yaml.safe_load(f) or {}
        config_camadas.definir_config_usuario(config_usuario)

    # Create pipeline
    from pemap.modulos.registro_modulos import criar_pipeline_padrao
    from pemap.core.contexto import ContextoPipeline

    pipeline = criar_pipeline_padrao()

    # Validate DAG
    try:
        ordem = pipeline.validar()
        click.echo(f"  {t.t('pipeline.validando_dag')}")
        click.echo(f"  {t.t('pipeline.dag_valido')}")
        click.echo(f"  Ordem: {', '.join(ordem)}")
    except Exception as e:
        click.echo(f"  ERROR: {e}", err=True)
        sys.exit(1)

    # Create context
    contexto = ContextoPipeline(
        perfil_paciente=perfil,
        config=config_camadas,
        tradutor=t,
    )

    # Execute pipeline
    contexto = pipeline.executar(contexto, ate_modulo=modulo)

    # Report results
    click.echo(f"\n{t.t('pipeline.pipeline_concluido', tempo_total=pipeline.registro.duracao_s:.2f)}")

    # Save results
    output_path = Path(output)
    output_path.mkdir(parents=True, exist_ok=True)

    resultado_path = output_path / "resultado_pipeline.json"
    with open(resultado_path, "w", encoding="utf-8") as f:
        json.dump(contexto.para_dict(), f, indent=2, ensure_ascii=False, default=str)

    # Save audit trail
    audit_path = output_path / "auditoria_pipeline.json"
    pipeline.registro.para_json(audit_path)

    click.echo(f"\n  Results: {resultado_path}")
    click.echo(f"  Audit: {audit_path}")

    # Show clinical recommendation if available
    dados_terapeutica = contexto.obter_dados("terapeutica")
    if dados_terapeutica and "recomendacao_clinica" in dados_terapeutica:
        rec = dados_terapeutica["recomendacao_clinica"]
        click.echo(f"\n{'='*50}")
        click.echo(t.t("relatorio.recomendacao"))
        click.echo(f"{'='*50}")
        for fase in rec.get("fases", []):
            click.echo(f"  {fase['fase']}")
            if "droga" in fase:
                click.echo(f"    {t.t('relatorio.drogas')}: {fase['droga']}")
            elif "drogas" in fase:
                click.echo(f"    {t.t('relatorio.drogas')}: {fase['drogas']}")
            click.echo(f"    {t.t('relatorio.duracao')}: {fase['duracao']}")
            click.echo(f"    {t.t('relatorio.reducao_percentual')}: {fase['reducao_massa']:.1f}%")
            click.echo()


@main.command()
@click.option(
    "--formato",
    default="console",
    type=click.Choice(["console", "json", "html"]),
    help="Report format",
)
@click.option(
    "--input",
    default="dados/processados/resultado_pipeline.json",
    type=click.Path(exists=True),
    help="Path to pipeline results JSON",
)
@click.option(
    "--output",
    default=None,
    help="Output file path (for json/html formats)",
)
@click.pass_context
def report(ctx: click.Context, formato: str, input: str, output: str | None):
    """Generate a report from the last pipeline analysis."""
    t: Tradutor = ctx.obj["tradutor"]

    from pemap.cli.relatorio import GeradorRelatorio

    with open(input, "r", encoding="utf-8") as f:
        dados = json.load(f)

    gerador = GeradorRelatorio(t)

    if formato == "console":
        gerador.gerar_console(dados)
    elif formato == "json":
        conteudo = gerador.gerar_json(dados)
        if output:
            Path(output).parent.mkdir(parents=True, exist_ok=True)
            with open(output, "w", encoding="utf-8") as f:
                f.write(conteudo)
            click.echo(f"Report saved: {output}")
        else:
            click.echo(conteudo)
    elif formato == "html":
        conteudo = gerador.gerar_html(dados)
        if output:
            Path(output).parent.mkdir(parents=True, exist_ok=True)
            with open(output, "w", encoding="utf-8") as f:
                f.write(conteudo)
            click.echo(f"HTML report saved: {output}")
        else:
            click.echo(conteudo)


@main.command()
@click.pass_context
def status(ctx: click.Context):
    """Show module status (LMO observability)."""
    t: Tradutor = ctx.obj["tradutor"]

    from pemap.modulos.registro_modulos import registrar_todos_modulos

    modulos = registrar_todos_modulos()

    click.echo(f"\n{'='*60}")
    click.echo(f"PEMAP — {t.t('status_lmo.inicio')} / {t.t('status_lmo.meio')} / {t.t('status_lmo.completude')}")
    click.echo(f"{'='*60}")

    for modulo in modulos:
        lmo = modulo.lmo
        click.echo(f"\n  [{modulo.nome}]")
        click.echo(f"    Versão: {modulo.versao}")
        click.echo(f"    Fase LMO: {lmo.fase}")
        click.echo(f"    Dependências: {', '.join(modulo.depende_de) or 'nenhuma'}")
        click.echo(f"    Eventos: {len(lmo.eventos)}")
        click.echo(f"    Bifurcações: {len(lmo.bifurcacoes)}")

    click.echo(f"\n{'='*60}")
    click.echo(f"Total de módulos: {len(modulos)}")


@main.command()
@click.option(
    "--paciente",
    required=True,
    type=click.Path(exists=True),
    help="Path to patient YAML/JSON file",
)
@click.pass_context
def validate(ctx: click.Context, paciente: str):
    """Validate patient data before running the pipeline."""
    t: Tradutor = ctx.obj["tradutor"]

    from pemap.paciente.perfil import PerfilPaciente

    try:
        paciente_path = Path(paciente)
        if paciente_path.suffix == ".json":
            perfil = PerfilPaciente.de_json(paciente_path)
        else:
            perfil = PerfilPaciente.de_yaml(paciente_path)

        click.echo(f"\n  {t.t('cli.paciente_valido')}")
        click.echo(f"  ID: {perfil.id}")
        click.echo(f"  {t.t('relatorio.paciente')}: {perfil.demograficos.nome or 'N/A'}")
        click.echo(f"  {t.t('relatorio.idade')}: {perfil.demograficos.idade}")
        click.echo(f"  {t.t('relatorio.diagnostico')}: {perfil.clinicos.diagnostico}")
        click.echo(f"  {t.t('relatorio.tp53')}: {perfil.genomicos.tp53}")
        click.echo(f"  {t.t('relatorio.brca1')}: {perfil.genomicos.brca1}")
        click.echo(f"  {t.t('relatorio.hrd')}: {perfil.genomicos.hrd_status} (score={perfil.genomicos.hrd_score})")
        click.echo(f"  {t.t('relatorio.parp_sensibilidade')}: {perfil.parp_sensibilidade}x")
        click.echo(f"  {t.t('relatorio.pdl1')}: {perfil.pdl1_percentual}%")
        click.echo(f"  Fase 03: {'VALIDADA' if perfil.fase03_validada else 'Não validada'}")

    except Exception as e:
        click.echo(f"  {t.t('cli.erro_validacao', erro=str(e))}", err=True)
        sys.exit(1)


@main.command()
@click.option(
    "--output",
    default="configs/template_paciente.yaml",
    help="Output path for the template",
)
@click.pass_context
def init(ctx: click.Context, output: str):
    """Create a patient template file."""
    t: Tradutor = ctx.obj["tradutor"]

    template = """\
id: "paciente-000"
demograficos:
  nome: null
  idade: 0
  sexo: "F"
  peso_kg: null
  altura_cm: null
genomicos:
  tp53: "sem_mutacao"
  tp53_mutacao: null
  brca1: "negativo"
  brca2: "negativo"
  hrd_score: 0.0
  hrd_status: "negativo"
  variantes: []
clinicos:
  diagnostico: "HGSOC"
  estadiamento: null
  ca125_inicial: null
  tratamentos_anteriores: []
  comorbidades: []
  cirurgia_realizada: false
  quimioterapia_ativa: false
laboratoriais: {}
metadados: {}
"""

    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(template)

    click.echo(f"  {t.t('cli.template_criado', caminho=str(output_path))}")


if __name__ == "__main__":
    main()
