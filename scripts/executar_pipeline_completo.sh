#!/bin/bash
# ============================================================
# PEMAP — Pipeline Completo de Análise Oncológica
# ============================================================
# Executa o pipeline PEMAP completo para um paciente:
#   1. Carrega o perfil do paciente (YAML/JSON)
#   2. Executa o pipeline DAG (genômica → morpheus → vivarium → terapêutica)
#   3. Gera relatório clínico (console + JSON + HTML)
#
# Uso:
#   ./scripts/executar_pipeline_completo.sh [paciente.yaml]
#
# Padrão:
#   ./scripts/executar_pipeline_completo.sh configs/melissa.yaml
# ============================================================

set -euo pipefail

# ---- Configuração ----
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

PACIENTE="${1:-configs/melissa.yaml}"
OUTPUT_DIR="dados/processados"
IDIOMA="${PEMAP_IDIOMA:-pt}"

echo "============================================================"
echo "  PEMAP — Pipeline de Análise Oncológica"
echo "============================================================"
echo "  Paciente:  $PACIENTE"
echo "  Output:    $OUTPUT_DIR"
echo "  Idioma:    $IDIOMA"
echo "  Root:      $PROJECT_ROOT"
echo "============================================================"
echo ""

# ---- Verificar Python ----
if ! command -v python &> /dev/null; then
    echo "❌ ERRO: Python não encontrado no PATH."
    exit 1
fi

PYTHON_VERSION=$(python --version 2>&1)
echo "→ Python: $PYTHON_VERSION"

# ---- Verificar arquivo do paciente ----
if [ ! -f "$PACIENTE" ]; then
    echo "❌ ERRO: Arquivo do paciente não encontrado: $PACIENTE"
    echo ""
    echo "Use 'pemap init' para criar um template de paciente."
    exit 1
fi

# ---- Criar diretório de output ----
mkdir -p "$OUTPUT_DIR"

# ---- Instalar pacote se necessário ----
if ! python -c "import pemap" &> /dev/null; then
    echo "→ Instalando pacote PEMAP..."
    pip install -e . --quiet
    echo "  ✓ Instalado"
fi

# ---- Validar paciente ----
echo ""
echo "→ Validando dados do paciente..."
if python -m pemap.cli.main validate --paciente "$PACIENTE"; then
    echo "  ✓ Paciente validado"
else
    echo "❌ ERRO: Validação do paciente falhou."
    exit 1
fi

# ---- Executar pipeline ----
echo ""
echo "→ Executando pipeline PEMAP..."
python -m pemap.cli.main run \
    --paciente "$PACIENTE" \
    --output "$OUTPUT_DIR" \
    --idioma "$IDIOMA"

PIPELINE_EXIT=$?

if [ $PIPELINE_EXIT -ne 0 ]; then
    echo ""
    echo "❌ ERRO: Pipeline falhou com código $PIPELINE_EXIT"
    echo "   Verifique os logs acima para detalhes."
    exit $PIPELINE_EXIT
fi

echo ""
echo "  ✓ Pipeline concluído com sucesso"

# ---- Gerar relatório ----
echo ""
echo "→ Gerando relatório clínico..."
python -m pemap.cli.main report \
    --input "$OUTPUT_DIR" \
    --formato console,json,html \
    --idioma "$IDIOMA"

REPORT_EXIT=$?

if [ $REPORT_EXIT -ne 0 ]; then
    echo ""
    echo "⚠ AVISO: Geração de relatório falhou (código $REPORT_EXIT)"
    echo "   Os resultados do pipeline estão disponíveis em $OUTPUT_DIR/"
fi

# ---- Mostrar status LMO ----
echo ""
echo "→ Status dos módulos (LMO)..."
python -m pemap.cli.main status --idioma "$IDIOMA" || true

# ---- Conclusão ----
echo ""
echo "============================================================"
echo "  ✓ Pipeline PEMAP concluído!"
echo "============================================================"
echo "  Resultados:   $OUTPUT_DIR/"
echo "  Relatório:    $OUTPUT_DIR/relatorio.html"
echo "  Auditoria:    $OUTPUT_DIR/auditoria_pipeline.json"
echo "============================================================"
#!/bin/bash
echo "Executando pipeline PEMAP..."
python simulacao/gemeo_digital/vivarium/fluxo_metabolico.py
