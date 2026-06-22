"""
Report generator for PEMAP clinical decision support.

Generates reports in console, JSON, and HTML formats.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jinja2 import Template


class GeradorRelatorio:
    """Generate clinical reports from pipeline results."""

    TEMPLATE_HTML = Path(__file__).parent / "templates" / "relatorio.html"

    def __init__(self, tradutor: Any = None):
        """
        Args:
            tradutor: Tradutor instance for multilingual output
        """
        self.tradutor = tradutor

    def _t(self, chave: str, **kwargs) -> str:
        """Translate a key using the tradutor."""
        if self.tradutor:
            return self.tradutor.t(chave, **kwargs)
        return chave

    def gerar_console(self, dados: dict[str, Any]) -> None:
        """Generate a console-formatted report."""
        print(f"\n{'='*60}")
        print(f"  {self._t('relatorio.titulo')}")
        print(f"{'='*60}")

        # Patient info
        perfil = dados.get("perfil_paciente", {})
        if isinstance(perfil, dict):
            demograficos = perfil.get("demograficos", {})
            clinicos = perfil.get("clinicos", {})
            genomicos = perfil.get("genomicos", {})

            print(f"\n  {self._t('relatorio.paciente')}: {demograficos.get('nome', 'N/A')}")
            print(f"  {self._t('relatorio.id')}: {perfil.get('id', 'N/A')}")
            print(f"  {self._t('relatorio.idade')}: {demograficos.get('idade', 'N/A')}")
            print(f"  {self._t('relatorio.diagnostico')}: {clinicos.get('diagnostico', 'N/A')}")
            print(f"  {self._t('relatorio.estadiamento')}: {clinicos.get('estadiamento', 'N/A')}")

            print(f"\n  {self._t('relatorio.genoma')}:")
            print(f"    {self._t('relatorio.tp53')}: {genomicos.get('tp53', 'N/A')}")
            print(f"    {self._t('relatorio.brca1')}: {genomicos.get('brca1', 'N/A')}")
            print(f"    {self._t('relatorio.brca2')}: {genomicos.get('brca2', 'N/A')}")
            print(f"    {self._t('relatorio.hrd')}: {genomicos.get('hrd_status', 'N/A')} (score={genomicos.get('hrd_score', 0)})")

        # Results
        resultados = dados.get("resultados", {})

        # Genomics results
        genomica = resultados.get("genomica", {}).get("dados", {})
        if genomica:
            print(f"\n  {self._t('relatorio.parp_sensibilidade')}: {genomica.get('parp_sensibilidade', 'N/A')}x")
            print(f"  {self._t('relatorio.pdl1')}: {genomica.get('pdl1_percentual', 'N/A')}%")

        # Therapeutic results
        terapeutica = resultados.get("terapeutica", {}).get("dados", {})
        if terapeutica:
            recomendacao = terapeutica.get("recomendacao_clinica", {})
            print(f"\n  {self._t('relatorio.recomendacao')}:")
            for fase in recomendacao.get("fases", []):
                print(f"    {fase.get('fase', 'N/A')}")
                if "droga" in fase:
                    print(f"      {self._t('relatorio.drogas')}: {fase['droga']}")
                elif "drogas" in fase:
                    print(f"      {self._t('relatorio.drogas')}: {fase['drogas']}")
                print(f"      {self._t('relatorio.duracao')}: {fase.get('duracao', 'N/A')}")

            # Protocol summary
            resumo = terapeutica.get("protocolo_resumo", {})
            if resumo:
                print(f"\n  {self._t('relatorio.duracao')} total: {resumo.get('duracao_total_dias', 0)} dias")

        print(f"\n{'='*60}")

    def gerar_json(self, dados: dict[str, Any]) -> str:
        """Generate a JSON report."""
        return json.dumps(dados, indent=2, ensure_ascii=False, default=str)

    def gerar_html(self, dados: dict[str, Any]) -> str:
        """Generate an HTML report using Jinja2 template."""
        if self.TEMPLATE_HTML.exists():
            with open(self.TEMPLATE_HTML, "r", encoding="utf-8") as f:
                template_str = f.read()
        else:
            template_str = FALLBACK_HTML_TEMPLATE

        template = Template(template_str)

        # Prepare context for template
        perfil = dados.get("perfil_paciente", {})
        if not isinstance(perfil, dict):
            perfil = {}

        resultados = dados.get("resultados", {})
        terapeutica = resultados.get("terapeutica", {}).get("dados", {})
        recomendacao = terapeutica.get("recomendacao_clinica", {})
        genomica = resultados.get("genomica", {}).get("dados", {})

        # Get translation strings
        titulo = self._t("relatorio.titulo")

        return template.render(
            titulo=titulo,
            perfil=perfil,
            recomendacao=recomendacao,
            genomica=genomica,
            resultados=resultados,
            dados_completos=dados,
        )


FALLBACK_HTML_TEMPLATE = """\
<!DOCTYPE html>
<html lang="pt">
<head>
    <meta charset="UTF-8">
    <title>{{ titulo }}</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        h1 { color: #2c3e50; }
        h2 { color: #34495e; border-bottom: 2px solid #3498db; padding-bottom: 5px; }
        table { border-collapse: collapse; width: 100%; margin: 20px 0; }
        th, td { border: 1px solid #ddd; padding: 8px 12px; text-align: left; }
        th { background-color: #3498db; color: white; }
        .fase { background: #ecf0f1; padding: 15px; margin: 10px 0; border-left: 4px solid #3498db; }
    </style>
</head>
<body>
    <h1>{{ titulo }}</h1>

    <h2>Patient Profile</h2>
    <table>
        <tr><th>ID</th><td>{{ perfil.id }}</td></tr>
        <tr><th>Name</th><td>{{ perfil.demograficos.nome or 'N/A' }}</td></tr>
        <tr><th>Age</th><td>{{ perfil.demograficos.idade }}</td></tr>
        <tr><th>Diagnosis</th><td>{{ perfil.clinicos.diagnostico }}</td></tr>
    </table>

    <h2>Genomic Profile</h2>
    <table>
        <tr><th>TP53</th><td>{{ perfil.genomicos.tp53 }}</td></tr>
        <tr><th>BRCA1</th><td>{{ perfil.genomicos.brca1 }}</td></tr>
        <tr><th>HRD</th><td>{{ perfil.genomicos.hrd_status }} ({{ perfil.genomicos.hrd_score }})</td></tr>
        <tr><th>PARP Sensitivity</th><td>{{ genomica.parp_sensibilidade }}x</td></tr>
    </table>

    <h2>Therapeutic Recommendation</h2>
    {% for fase in recomendacao.fases %}
    <div class="fase">
        <h3>{{ fase.fase }}</h3>
        <p><strong>Duration:</strong> {{ fase.duracao }}</p>
        {% if fase.droga %}<p><strong>Drug:</strong> {{ fase.droga }}</p>{% endif %}
        {% if fase.drogas %}<p><strong>Drugs:</strong> {{ fase.drogas }}</p>{% endif %}
        <p><strong>Tumor Reduction:</strong> {{ fase.reducao_massa }}%</p>
    </div>
    {% endfor %}
</body>
</html>
"""
