# 🎫 TICKET-001: Bifurcação por Laudo Real — BRCA1 POSITIVO + HRD POSITIVO

**Data**: 2026-05-28  
**Observador**: hablarcon.marvila@gmail.com  
**Construção LMO**: `alpha_genome:leitura-vcf` (Interação 1)  
**Urgência**: 🔴 **ALTA** — Altera prioridades de todo o pipeline

---

## 📋 Sumário do Ticket

O laudo real do Dasa Genômica (encaminhamento Dra. Luana Manhães) confirmou:
- **BRCA1: POSITIVO** (mutação patogênica)
- **HRD: POSITIVO** (score +12,0)

Isso **valida a Fase 03** (Letalidade Sintética) como imperativo clínico e altera prioridades de todo o pipeline PEMAP.

---

## 🔄 Bifurcação (Antes → Depois)

| Aspecto | Modelo Anterior (Simulado) | Modelo Novo (Laudo Real) |
|---------|---------------------------|-------------------------|
| BRCA1 | wildtype | **POSITIVO** ✅ |
| HRD | 42.5 (escala Telli) | **POSITIVO +12.0** (escala Dasa) ✅ |
| PARP sensibilidade | 2.0x (moderado) | **4.0x** (ultra-sensível) ⬆️⬆️ |
| Fase 03 | Desabilitada (experimental) | **VALIDADA — PRIORITÁRIA** 🚨 |
| Foco Alpha Fold 3 | Avelumab, Defantinibe | **Olaparibe, Niraparibe** 🎯 |
| Sinergia WEE1 | Opcional | **RECOMENDADA** (TP53 + BRCA1) |

---

## 🎯 Ações a Executar (após autorização)

### 1️⃣ Imediatas (prioridade 🔴)

- [ ] **Atualizar GenotipoMelissa** → ✅ Já feito em `leitor_vcf.py` (método `dados_reais_melissa()`)
- [ ] **Atualizar adapter_vivarium.py** → ✅ Já feito (PARP sens 2.0x → 4.0x)
- [ ] **Criar laudo JSON oficial** → ✅ Já feito em `dados/brutos/laudo_melissa/lm_melissa.json`
- [ ] **Ativar Fase 03 no YAML** → `config/parametros_gemeo_digital.yaml` (`enabled: true`)

### 2️⃣ Curto prazo (prioridade 🟡)

- [ ] **Criar parser Alpha Fold 3** → Priorizar docking Olaparibe ↔ BRCA1
- [ ] **Modelar letalidade sintética PARP** → Baseado em `resposta_dose_olaparibe.csv` e `sinergia_niraparibe.py`
- [ ] **Integrar wee1_p53_mutante.ipynb** → Modelo de sinergia WEE1 + PARP
- [ ] **Revisar Fase 02** → FAK inibidor como preparação para PARP

### 3️⃣ Médio prazo (prioridade 🟢)

- [ ] **Modelar siRNA anti-Sox2** → Nanopartículas para eliminação de CSCs residuais
- [ ] **Validar com teste germinativo** → Quando resultado chegar
- [ ] **Comparar predições com outcomes clínicos** → Validação do modelo

---

## 📁 Arquivos Modificados/Criados

| Arquivo | Ação | Descrição |
|---------|------|-----------|
| `genomica/alpha_genoma/leitor_vcf.py` | ✏️ Modificado | Adicionado `dados_reais_melissa()`, bifurcação BRCA1+HRD |
| `genomica/alpha_genoma/adapter_vivarium.py` | ✏️ Modificado | PARP sens 2.0x → 4.0x, Fase 03 validada |
| `genomica/alpha_genoma/adapter_alphafold_morpheus.py` | ✅ Criado | Priorização de docking baseada no laudo |
| `genomica/verificacao_brca_hrd/pontuacao_hrd/hrd_score.py` | ✅ Criado | Calculadora HRD com escala Dasa |
| `dados/brutos/laudo_melissa/lm_melissa.json` | ✅ Criado | Laudo real em formato estruturado |
| `LMO/modulo/alpha_genome/genotipagem/leitura-vcf/20260528/...` | ✏️ Pendente | Atualizar Interação 1 + criar Interação 2 |
| `LMO/modulo/terapeutica/letalidade-sintetica/fase03-incineracao-csc/...` | ✏️ Pendente | Atualizar com Fase 03 validada |

---

## 📊 Impacto nos Modelos

### Vivarium (Microambiente Imune)
| Parâmetro | Antes | Agora | Fonte |
|-----------|-------|-------|-------|
| PD-L1 (%) | 85 | 85 | TP53 R248Q (inalterado) |
| PARP sens | 2.0x | **4.0x** | BRCA1+HRD composto |
| Fase 03 | desligada | **ATIVADA** | Laudo Dasa |

### Morpheus (Rigidez ECM)
| Parâmetro | Antes | Agora | Fonte |
|-----------|-------|-------|-------|
| FAK Ki alvo | Defantinibe genérico | Defantinibe + PARP | Sinergia estromal |
| Prioridade | Fase 02 isolada | **Fase 02 → Fase 03** | Preparar para PARP |

### Alpha Fold 3 (Docking — a implementar)
| Prioridade | Droga | Alvo | Justificativa |
|------------|-------|------|---------------|
| 🥇 #1 | Olaparibe | PARP1/BRCA1 | Letalidade sintética CONFIRMADA |
| 🥇 #2 | Niraparibe | PARP1/2 | Alternativa, meia-vida longa |
| 🥈 #3 | Adavosertibe | WEE1 | Sinergia TP53 + PARP |
| 🥉 #4 | Defantinibe | FAK | Preparação estromal |
| 🥉 #5 | Avelumab | PD-L1 | Desmascaramento imune |

---

## 📝 Notas do Observador

> "O Gêmeo Digital deixou de ser um conceito; ele acabou de receber a assinatura digital da Melissa."
> 
> O laudo Dasa Genômica é o "sinal verde" que o projeto precisava. 
> A Fase 3 (Letalidade Sintética) foi VALIDADA CIENTIFICAMENTE PELA VIDA REAL.
> 
> **Próximo passo médico**: Aguardar resultado do teste germinativo para distinguir BRCA1 somático vs germinativo.
> **Próximo passo computacional**: Implementar Alpha Fold 3 parser com foco em PARP inibidores.

---

*Status: Aberto — Aguardando autorização do observador para executar ações.*
