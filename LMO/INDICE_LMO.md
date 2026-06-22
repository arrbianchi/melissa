# 📑 ÍNDICE LMO — Léxico Modular de Observação

> **Atualizado em**: 28 de Maio de 2026  
> **Projeto**: Et Factura / Mundo Guaraní Colaborativo — PEMAP  
> **Observador**: hablarcon.marvila@gmail.com

---

## 🗺️ Mapa de Módulos

```
LMO/
├── README.md                           ← Regras do LMO (leia primeiro)
├── INDICE_LMO.md                       ← Este arquivo
│
└── modulo/
    │
    ├── pemap/                           ← Pipeline integrado PEMAP
    │   └── integracao-pipeline/
    │       └── pipeline-completo/
    │           └── 20260528/
    │               └── pemap-pipeline-completo-integracao-pipeline-1.yml  [meio]
    │
    ├── alpha_genome/                    ← Sequenciamento genômico
    │   └── genotipagem/
    │       ├── leitura-vcf/
    │       │   └── 20260528/
    │       │       └── alpha_genome-leitura-vcf-genotipagem-1.yml  [início]
    │       └── escore-hrd/
    │           └── 20260528/
    │               └── alpha_genome-escore-hrd-genotipagem-1.yml  [início]
    │
    ├── alpha_fold_3/                    ← Docking molecular
    │   └── docking-molecular/
    │       └── parser-resultados/
    │           └── 20260528/
    │               └── alpha_fold_3-parser-resultados-docking-molecular-1.yml  [início]
    │
    ├── morpheus/                        ← Rigidez da matriz ECM
    │   └── mecanobiologia/
    │       └── rigidez-matriz/
    │           └── 20260528/
    │               └── morpheus-rigidez-matriz-mecanobiologia-1.yml  [meio]
    │
    ├── vivarium/                        ← Microambiente imunológico
    │   └── imunologia/
    │       └── microambiente-tumoral/
    │           └── 20260528/
    │               └── vivarium-microambiente-tumoral-imunologia-1.yml  [meio]
    │
    ├── orquestrador/                    ← Coordenação das fases
    │   └── coordenacao-fases/
    │       └── orquestracao-3-fases/
    │           └── 20260528/
    │               └── orquestrador-orquestracao-3-fases-coordenacao-fases-1.yml  [meio]
    │
    ├── terapeutica/                     ← Estratégias terapêuticas
    │   ├── imunoterapia/
    │   │   └── fase01-desmascaramento-imune/
    │   │       └── 20260528/
    │   │           └── terapeutica-fase01-desmascaramento-imune-imunoterapia-1.yml  [meio]
    │   ├── terapia-estromal/
    │   │   └── fase02-destruicao-estromal/
    │   │       └── 20260528/
    │   │           └── terapeutica-fase02-destruicao-estromal-terapia-estromal-1.yml  [início]
    │   └── letalidade-sintetica/
    │       └── fase03-incineracao-csc/
    │           └── 20260528/
    │               └── terapeutica-fase03-incineracao-csc-letalidade-sintetica-1.yml  [início]
    │
    └── infra/                           ← Infraestrutura
        ├── configuracao/
        │   └── parametros-simulacao/
        │       └── 20260528/
        │           └── infra-parametros-simulacao-configuracao-1.yml  [meio]
        └── integracao-continua/
            └── github-actions/
                └── 20260528/
                    └── infra-github-actions-integracao-continua-1.yml  [início]
```

---

## 📊 Status Resumido

| Status | Módulo | Construção | 
|--------|--------|------------|
| ✅ **meio** | `pemap` | pipeline-completo |
| 🟡 **início** | `alpha_genome` | leitura-vcf |
| 🟡 **início** | `alpha_genome` | escore-hrd |
| 🟡 **início** | `alpha_fold_3` | parser-resultados |
| ✅ **meio** | `morpheus` | rigidez-matriz |
| ✅ **meio** | `vivarium` | microambiente-tumoral |
| ✅ **meio** | `orquestrador` | orquestracao-3-fases |
| ✅ **meio** | `terapeutica` | fase01-desmascaramento-imune |
| 🟡 **início** | `terapeutica` | fase02-destruicao-estromal |
| 🟡 **início** | `terapeutica** | fase03-incineracao-csc |
| ✅ **meio** | `infra` | parametros-simulacao |
| 🟡 **início** | `infra` | github-actions |

**Legenda:**
- ✅ **meio** = Implementado e funcional, aguardando integrações
- 🟡 **início** = Planejado, estrutura existe, código pendente

---

## 🔗 Dependências Entre Construções

```
alpha_genome:leitura-vcf [início]
    ├──→ alpha_genome:escore-hrd [início]
    └──→ vivarium:microambiente-tumoral [meio] ← adapter genoma→vivarium

alpha_fold_3:parser-resultados [início]
    ├──→ morpheus:rigidez-matriz [meio] ← adapter alphafold→morpheus
    └──→ vivarium:microambiente-tumoral [meio] ← adapter alphafold→vivarium

morpheus:rigidez-matriz [meio] ↔ vivarium:microambiente-tumoral [meio] ← TGF-β acoplamento

morpheus [meio] + vivarium [meio] → orquestrador:orquestracao-3-fases [meio]

orquestrador [meio] → terapeutica:fase01 [meio]
                    → terapeutica:fase02 [início] ← aguarda alphafold
                    → terapeutica:fase03 [início] ← aguarda alphafold + alphagenome

tudo acima → pemap:pipeline-completo [meio]
```

---

## 🧭 Guia de Navegação

### Para entender o projeto do zero:
1. `LMO/README.md` — Regras do LMO
2. `pemap/integracao-pipeline/pipeline-completo/...` — Visão geral do pipeline
3. Sequência lógica: alpha_genome → alpha_fold_3 → morpheus+vivarium → terapeutica

### Para saber o que precisa ser construído:
Filtrar por status `início`:
- `alpha_genome/genotipagem/leitura-vcf/...`
- `alpha_genome/genotipagem/escore-hrd/...`
- `alpha_fold_3/docking-molecular/parser-resultados/...`
- `terapeutica/terapia-estromal/fase02-destruicao-estromal/...`
- `terapeutica/letalidade-sintetica/fase03-incineracao-csc/...`
- `infra/integracao-continua/github-actions/...`

### Para ver o que já está pronto:
Filtrar por status `meio`:
- `morpheus/mecanobiologia/rigidez-matriz/...`
- `vivarium/imunologia/microambiente-tumoral/...`
- `orquestrador/coordenacao-fases/orquestracao-3-fases/...`
- `terapeutica/imunoterapia/fase01-desmascaramento-imune/...`
- `infra/configuracao/parametros-simulacao/...`

---

## 📋 Checklist de Interações por Construção

| Construção | Interação 1 | Status |
|------------|-------------|--------|
| pemap:pipeline-completo | ✅ Criada | meio |
| alpha_genome:leitura-vcf | ✅ Criada | início |
| alpha_genome:escore-hrd | ✅ Criada | início |
| alpha_fold_3:parser-resultados | ✅ Criada | início |
| morpheus:rigidez-matriz | ✅ Criada | meio |
| vivarium:microambiente-tumoral | ✅ Criada | meio |
| orquestrador:orquestracao-3-fases | ✅ Criada | meio |
| terapeutica:fase01-desmascaramento-imune | ✅ Criada | meio |
| terapeutica:fase02-destruicao-estromal | ✅ Criada | início |
| terapeutica:fase03-incineracao-csc | ✅ Criada | início |
| infra:parametros-simulacao | ✅ Criada | meio |
| infra:github-actions | ✅ Criada | início |

---

*Nenhuma ação pode ser executada sem autorização explícita do observador.*
*O status só é alterado quando o observador disser que mudou.*
