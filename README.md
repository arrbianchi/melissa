# 🧬 PEMAP – Perfil Epigenético e Molecular Avançado

> **Caso clínico:** Melissa Caetano, 48 anos – Carcinoma Seroso de Alto Grau (HGSOC)  
> **Status:** Protocolo de Engenharia Reversa em Execução – Fase 01 (Desmascaramento imune)  
> **Abordagem:** Integração de biologia sistêmica, gêmeo digital e letalidade sintética

[![Status](https://img.shields.io/badge/Status-Ativo-brightgreen)](.)
[![Simulação](https://img.shields.io/badge/Simulação-Gêmeo_Digital-blue)](./simulacao)
[![Terapêutica](https://img.shields.io/badge/Terapêutica-Letalidade_Sintética-red)](./terapeutica)

---

## 📌 Índice

1. [Visão Geral](#visão-geral)
2. [Arquitetura do Caso (Perfil Biológico)](#arquitetura-do-caso-perfil-biológico)
3. [Estrutura do Repositório (Árvore do Projeto)](#estrutura-do-repositório-árvore-do-projeto)
4. [Estratégias de Alta Tecnologia](#estratégias-de-alta-tecnologia)
5. [Roadmap de Execução](#roadmap-de-execução)
6. [Como Utilizar Este Repositório](#como-utilizar-este-repositório)
7. [Contribuições](#contribuições)
8. [Licença](#licença)

---

## 🧠 Visão Geral

O **PEMAP** é uma plataforma computacional de engenharia reversa oncológica que trata tumores agressivos (como o HGSOC) como **sistemas adaptativos complexos**. Em vez de protocolos empíricos, utilizamos:

- **Gêmeo digital** da paciente (Morpheus/Vivarium) para simular rigidez da matriz e evasão imune.
- **Genômica de resolução única** (AlphaGenome) para mapear variantes fundadoras.
- **Letalidade sintética** guiada por IA (AlphaFold 3) para explorar mutações em TP53.
- **Nanogenética 3D** direcionada a células-tronco cancerígenas (Sox2+).

O caso Melissa Caetano representa um paradigma: transformar uma falha sistêmica de controle genômico em **vulnerabilidade previsível e aniquilável**.

---

## 🧬 Arquitetura do Caso (Perfil Biológico)

### 1. Fundação Genética (g → p)

| Evento | Descrição |
|--------|-----------|
| **Evento fundador** | Inativação bialélica de *TP53* (perda do “guardião do genoma”) |
| **Expressão p53** | Forte/difusa (mutação de ganho de função) |
| **Ciclo celular** | Colapso da via p16 (p16 positivo forte) |
| **Identidade** | PAX-8+ (linhagem serosa) / ER+ (dependência hormonal) |

### 2. Microambiente e Camuflagem (CAFs & ECM)

| Componente | Mecanismo | Efeito sistêmico |
|------------|-----------|------------------|
| **CAFs** | Sequestro de fibroblastos | Barreiras de colágeno → resistência física |
| **ECM** | Remodelação por MMPs | Aumento da rigidez + canais de motilidade |
| **Evasão imune** | PD-L1 superexpresso | “Masking” molecular contra linfócitos T |
| **Metabolismo** | Acúmulo de amônia (glutaminólise) | Acidificação do microambiente → supressão imune |

> 💡 **Conclusão biológica:** O tumor opera como um clone invasivo com cinética explosiva, protegido por um estroma reativo e por checkpoints metabólicos.

---

## 🌳 Estrutura do Repositório (Árvore do Projeto)

A organização abaixo reflete a implementação real – pastas em português, prontas para receber códigos, dados e simulações.

```text
PEMAP/
├── .github/workflows/ # Automação CI/CD (validação genômica)
├── simulacao/
│ ├── gemeo_digital/ # Morpheus/Vivarium – rigidez ECM, CAFs
│ └── alpha_fold_3/ # Modelagem atômica droga-proteína
├── genomica/
│ ├── alpha_genoma/ # Chamada de SNVs/indels em resolução única
│ └── verificacao_brca_hrd/ # Painéis BRCA1/2 e escore HRD
├── terapeutica/
│ ├── letalidade_sintetica/ # Inibidores PARP, WEE1 (p53 mutante)
│ └── ens_nano/ # Nanopartículas 3D anti-Sox2
├── roteiro/
│ ├── fase_01_desmascarar/ # ICIs anti-PD-L1 + ativação imune
│ ├── fase_02_destruicao/ # Bloqueio de CAFs e colapso estromal
│ └── fase_03_incineracao/ # Aniquilação de CSCs (Sox2+)
├── dados/
│ ├── brutos/ # FASTQ, imagens histológicas
│ ├── processados/ # BAM, VCF, matrizes de expressão
│ └── modelos/ # Modelos treinados (gêmeo digital)
├── docs/
│ ├── protocolos_clinicos/ # TCLE, aprovações comitê de ética
│ ├── referencias/ # Artigos (BibTeX) e citações [cite:34-43]
│ └── figuras/ # Esquemas da arquitetura clonal
├── scripts/
│ ├── utils/ # Funções auxiliares (p53, metabolismo)
│ ├── visualizacao/ # Heatmaps, gráficos de rigidez
│ └── executar_pipeline_completo.sh
├── config/ # Parâmetros (Morpheus, AlphaFold)
├── testes/ # Testes unitários/integração
├── .gitignore
├── LICENSE
├── README.md # (este arquivo)
└── requisitos.txt # Dependências Python/R
```


> 📂 **Nota:** Para recriar essa estrutura automaticamente, utilize o script `criar_estrutura_pemap.py` (disponível no repositório).

---

## ⚙️ Estratégias de Alta Tecnologia

### 🔁 Gêmeo Digital (Morpheus/Vivarium)

- **Objetivo:** Prever a dosagem ideal para vencer a resistência física imposta pelos CAFs.
- **Entrada:** Parâmetros de rigidez da matriz (MMPs, colágeno) + densidade de CAFs.
- **Saída:** Simulação de colapso estromal sob inibidores de FAK/TGF-β.

### 💣 Letalidade Sintética

- **Fundamento:** Tumores com *TP53* mutante tornam-se dependentes de vias de reparo como PARP e checkpoint WEE1.
- **Drogas em modelagem:** Olaparibe, Niraparibe (PARP); Adavosertibe (WEE1).
- **Integração:** Docking molecular via AlphaFold 3 (pasta `simulacao/alpha_fold_3/`).

### 🧪 Nanogenética 3D (Células‑Tronco Cancerígenas)

- **Alvo:** Sox2 (fator de transcrição de pluripotência).
- **Tecnologia:** Nanopartículas lipídicas carregadas com siRNA contra Sox2, funcionalizadas com peptídeos de penetração celular.
- **Modelagem:** Arquivos `.stl` em `terapeutica/ens_nano/alvejando_sox2/`.

### 🧬 Imperativo Clínico

- **Testes mandatórios** antes da terapia:
  - Sequenciamento BRCA1/2 (painel .bed fornecido)
  - Cálculo do escore HRD (Deficiência de Recombinação Homóloga)
- **Plataformas integradas:** Os resultados devem alimentar o pipeline `genomica/verificacao_brca_hrd/`.

---

## 🗺️ Roadmap de Execução

| Fase | Objetivo | Ações | Referências |
|------|----------|-------|--------------|
| **Fase 01 – Desmascarar** | Restaurar vigilância imune | Inibidores de checkpoint anti-PD-L1 + ativação de linfócitos T | [cite:39] |
| **Fase 02 – Destruição** | Desmoronamento do estroma | Bloquear CAFs (inibidor de FAK) e remodelação da ECM | [cite:39] |
| **Fase 03 – Incineração** | Aniquilar núcleo regenerativo (CSCs) | Nanopartículas anti-Sox2 + inibidor de WEE1 (sinergia) | [cite:41,42] |

Cada fase possui uma subpasta em `roteiro/` com scripts de simulação, modelos animais e protocolos clínicos.

---

## 🚀 Como Utilizar Este Repositório

### 1. Clonar e criar ambiente

```bash
git clone https://github.com/seu-usuario/PEMAP.git
cd PEMAP
python -m venv venv
source venv/bin/activate   # Linux/Mac
venv\Scripts\activate      # Windows
pip install -r requisitos.txt


### 2. Executar o pipeline completo (simulação + genômica)

```bash
chmod +x scripts/executar_pipeline_completo.sh  # Linux/Mac
./scripts/executar_pipeline_completo.sh

# Simulação do microambiente
python simulacao/gemeo_digital/vivarium/fluxo_metabolico.py

# Chamada de variantes genômicas
python genomica/alpha_genoma/resolucao_base_unica/chamador_snv.py --input dados/brutos/melissa.fastq.gz

# Cálculo do escore HRD
Rscript genomica/verificacao_brca_hrd/pontuacao_hrd/calculadora_hrd.Rmd

Última atualização: 2026-04-25
Versão do protocolo: 2.0
Responsável técnico: Equipe PEMAP – Biologia Computacional

“Não tratamos o tumor como uma entidade estática, mas como um sistema adaptativo que pode ser desmontado camada por camada.”


## ⚠️ Verifique também:

1. **O arquivo `requisitos.txt`** foi criado pelo script Python com conteúdo básico. Se quiser algo mais completo, edite-o.
2. **O arquivo `.gitignore`** foi criado com regras para dados brutos e modelos binários. Ajuste conforme necessário.
3. **O `LICENSE`** está com um placeholder. Substitua pelo texto completo da MIT (ou outra licença de sua escolha).

Se precisar que eu una o README inteiro em um único bloco novamente (desde o início até o fim), é só pedir!