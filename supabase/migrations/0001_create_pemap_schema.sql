-- ============================================================================
-- PEMAP Schema — Supabase Migration
-- ============================================================================
-- Creates the "PEMAP" schema with all entities for storing pipeline data
-- and full historical information across all domains.
--
-- Structure mirrors the modular architecture of the PEMAP project:
--   Domain 1: Patient (paciente)
--   Domain 2: Pipeline Execution (pipeline)
--   Domain 3: LMO Observability (lmo)
--   Domain 4: Morpheus Simulation (morpheus)
--   Domain 5: Vivarium Simulation (vivarium)
--   Domain 6: Coupling (acoplamento)
--   Domain 7: Therapeutic Protocol (terapeutica)
--   Domain 8: AlphaFold (alphafold)
--   Domain 9: Configuration & Reports (config)
--   Domain 10: Audit Trail (auditoria)
--
-- Usage:
--   supabase db push
--   -- or --
--   psql -f supabase/migrations/0001_create_pemap_schema.sql
-- ============================================================================

-- ============================================================================
-- 0. Schema Creation
-- ============================================================================
CREATE SCHEMA IF NOT EXISTS pemap;

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Grant usage
GRANT USAGE ON SCHEMA pemap TO authenticated;
GRANT USAGE ON SCHEMA pemap TO anon;

-- ============================================================================
-- 1. DOMAIN: Patient (Paciente)
-- ============================================================================

CREATE TABLE pemap.pacientes (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    paciente_id     TEXT NOT NULL UNIQUE,
    nome            TEXT,
    idade           INTEGER,
    sexo            TEXT DEFAULT 'F' CHECK (sexo IN ('F', 'M')),
    peso_kg         DOUBLE PRECISION,
    altura_cm       DOUBLE PRECISION,
    criado_em       TIMESTAMPTZ NOT NULL DEFAULT now(),
    atualizado_em   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE pemap.dados_genomicos (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    paciente_uuid       UUID NOT NULL REFERENCES pemap.pacientes(id) ON DELETE CASCADE,
    tp53                TEXT NOT NULL DEFAULT 'sem_mutacao'
                        CHECK (tp53 IN ('sem_mutacao', 'mutante_bialelico', 'mutante_heterozigoto')),
    tp53_mutacao        TEXT,
    brca1               TEXT NOT NULL DEFAULT 'negativo'
                        CHECK (brca1 IN ('negativo', 'positivo')),
    brca2               TEXT NOT NULL DEFAULT 'negativo'
                        CHECK (brca2 IN ('negativo', 'positivo')),
    hrd_score           DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    hrd_status          TEXT NOT NULL DEFAULT 'negativo'
                        CHECK (hrd_status IN ('negativo', 'positivo')),
    hrd_componentes     JSONB DEFAULT '{}',
    parp_sensibilidade  DOUBLE PRECISION GENERATED ALWAYS AS (
                            CASE
                                WHEN brca1 = 'positivo' AND hrd_status = 'positivo' THEN 4.0
                                WHEN brca1 = 'positivo' THEN 2.0
                                WHEN brca2 = 'positivo' THEN 1.5
                                WHEN hrd_status = 'positivo' THEN 2.0
                                ELSE 1.0
                            END
                        ) STORED,
    pdl1_percentual     DOUBLE PRECISION GENERATED ALWAYS AS (
                            CASE
                                WHEN tp53 = 'mutante_bialelico' THEN 85.0
                                WHEN tp53 = 'mutante_heterozigoto' THEN 50.0
                                ELSE 5.0
                            END
                        ) STORED,
    fase03_validada     BOOLEAN GENERATED ALWAYS AS (
                            brca1 = 'positivo' AND hrd_status = 'positivo'
                        ) STORED,
    criado_em           TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE pemap.dados_clinicos (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    paciente_uuid           UUID NOT NULL REFERENCES pemap.pacientes(id) ON DELETE CASCADE,
    diagnostico             TEXT DEFAULT 'HGSOC',
    estadiamento            TEXT,
    ca125_inicial           DOUBLE PRECISION,
    tratamentos_anteriores  TEXT[] DEFAULT '{}',
    comorbidades            TEXT[] DEFAULT '{}',
    cirurgia_realizada      BOOLEAN DEFAULT FALSE,
    quimioterapia_ativa     BOOLEAN DEFAULT FALSE,
    criado_em               TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE pemap.dados_laboratoriais (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    paciente_uuid   UUID NOT NULL REFERENCES pemap.pacientes(id) ON DELETE CASCADE,
    chave           TEXT NOT NULL,
    valor           DOUBLE PRECISION,
    unidade         TEXT,
    data_coleta     DATE,
    criado_em       TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (paciente_uuid, chave, data_coleta)
);

CREATE TABLE pemap.variantes_genomicas (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    paciente_uuid       UUID NOT NULL REFERENCES pemap.pacientes(id) ON DELETE CASCADE,
    gene                TEXT NOT NULL,
    cromossomo          INTEGER NOT NULL,
    posicao             BIGINT NOT NULL,
    ref                 TEXT NOT NULL,
    alt                 TEXT NOT NULL,
    mudanca_proteica    TEXT,
    consequencia        TEXT,
    impacto_vep         TEXT,
    frequencia_alelica  DOUBLE PRECISION DEFAULT 0.0,
    cobertura           INTEGER DEFAULT 0,
    criado_em           TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE pemap.metadados_paciente (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    paciente_uuid   UUID NOT NULL REFERENCES pemap.pacientes(id) ON DELETE CASCADE,
    chave           TEXT NOT NULL,
    valor           TEXT,
    criado_em       TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (paciente_uuid, chave)
);

-- ============================================================================
-- 2. DOMAIN: Pipeline Execution
-- ============================================================================

CREATE TABLE pemap.pipeline_runs (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    paciente_uuid       UUID NOT NULL REFERENCES pemap.pacientes(id) ON DELETE CASCADE,
    idioma              TEXT DEFAULT 'pt' CHECK (idioma IN ('pt', 'en', 'es')),
    status              TEXT NOT NULL DEFAULT 'pendente'
                        CHECK (status IN ('pendente', 'executando', 'concluido', 'falhou')),
    inicio              TIMESTAMPTZ,
    fim                 TIMESTAMPTZ,
    duracao_s           DOUBLE PRECISION,
    sucesso             BOOLEAN DEFAULT FALSE,
    num_modulos         INTEGER DEFAULT 0,
    num_modulos_ok      INTEGER DEFAULT 0,
    config_snapshot     JSONB DEFAULT '{}',
    criado_em           TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE pemap.modulo_execucoes (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    pipeline_run_uuid   UUID NOT NULL REFERENCES pemap.pipeline_runs(id) ON DELETE CASCADE,
    nome_modulo         TEXT NOT NULL,
    versao              TEXT DEFAULT '0.1.0',
    status              TEXT NOT NULL DEFAULT 'pendente'
                        CHECK (status IN ('pendente', 'inicializando', 'executando', 'concluido', 'falhou')),
    fase_lmo            TEXT DEFAULT 'inicio'
                        CHECK (fase_lmo IN ('inicio', 'meio', 'completude')),
    depende_de          TEXT[] DEFAULT '{}',
    inicio              TIMESTAMPTZ,
    fim                 TIMESTAMPTZ,
    tempo_execucao_s    DOUBLE PRECISION DEFAULT 0.0,
    sucesso             BOOLEAN DEFAULT FALSE,
    erro                TEXT,
    ordem_execucao      INTEGER,
    criado_em           TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE pemap.modulo_resultados (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    modulo_execucao_uuid    UUID NOT NULL REFERENCES pemap.modulo_execucoes(id) ON DELETE CASCADE,
    chave                   TEXT NOT NULL,
    valor                   JSONB,
    tipo                    TEXT DEFAULT 'json',
    criado_em               TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (modulo_execucao_uuid, chave)
);

CREATE TABLE pemap.pipeline_logs (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    pipeline_run_uuid   UUID NOT NULL REFERENCES pemap.pipeline_runs(id) ON DELETE CASCADE,
    modulo              TEXT,
    nivel               TEXT DEFAULT 'INFO'
                        CHECK (nivel IN ('DEBUG', 'INFO', 'WARN', 'ERROR')),
    mensagem            TEXT NOT NULL,
    timestamp           TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============================================================================
-- 3. DOMAIN: LMO Observability
-- ============================================================================

CREATE TABLE pemap.lmo_registros (
    id                          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    modulo_execucao_uuid        UUID NOT NULL REFERENCES pemap.modulo_execucoes(id) ON DELETE CASCADE,
    modulo                      TEXT NOT NULL,
    construcao                  TEXT NOT NULL,
    fase                        TEXT NOT NULL DEFAULT 'inicio'
                                CHECK (fase IN ('inicio', 'meio', 'completude')),
    dominio                     TEXT DEFAULT 'pemap.etfactura.guaranicolaborativo',
    interacao                   INTEGER DEFAULT 1,
    observador                  TEXT DEFAULT 'hablarcon.marvila@gmail.com',
    timestamp_ultima_atualizacao TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE pemap.lmo_bifurcacoes (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    lmo_registro_uuid   UUID NOT NULL REFERENCES pemap.lmo_registros(id) ON DELETE CASCADE,
    ponto               TEXT NOT NULL,
    condicao_anterior   TEXT,
    condicao_nova       TEXT,
    impacto             TEXT,
    data                TEXT,
    criado_em           TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE pemap.lmo_eventos (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    lmo_registro_uuid   UUID NOT NULL REFERENCES pemap.lmo_registros(id) ON DELETE CASCADE,
    descricao           TEXT NOT NULL,
    dados               JSONB DEFAULT '{}',
    timestamp           TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============================================================================
-- 4. DOMAIN: Morpheus Simulation
-- ============================================================================

CREATE TABLE pemap.morpheus_simulacoes (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    pipeline_run_uuid       UUID NOT NULL REFERENCES pemap.pipeline_runs(id) ON DELETE CASCADE,
    modulo_execucao_uuid    UUID NOT NULL REFERENCES pemap.modulo_execucoes(id) ON DELETE CASCADE,
    tempo_total_h           DOUBLE PRECISION DEFAULT 0.0,
    num_passos              INTEGER DEFAULT 0,
    metodo_integracao       TEXT DEFAULT 'rk45',
    config                  JSONB DEFAULT '{}',
    condicoes_iniciais      JSONB DEFAULT '{}',
    criado_em               TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE pemap.morpheus_estados (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    morpheus_simulacao_uuid UUID NOT NULL REFERENCES pemap.morpheus_simulacoes(id) ON DELETE CASCADE,
    tempo_h                 DOUBLE PRECISION NOT NULL,
    rigidez_kpa             DOUBLE PRECISION,
    colageno_i              DOUBLE PRECISION,
    colageno_iii            DOUBLE PRECISION,
    cafs                    DOUBLE PRECISION,
    tgf_beta                DOUBLE PRECISION,
    mmp2                    DOUBLE PRECISION,
    mmp9                    DOUBLE PRECISION,
    fak_atividade           DOUBLE PRECISION,
    integrina_beta1         DOUBLE PRECISION,
    massa_tumoral           DOUBLE PRECISION,
    estado_completo         JSONB,
    timestamp               TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============================================================================
-- 5. DOMAIN: Vivarium Simulation
-- ============================================================================

CREATE TABLE pemap.vivarium_simulacoes (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    pipeline_run_uuid       UUID NOT NULL REFERENCES pemap.pipeline_runs(id) ON DELETE CASCADE,
    modulo_execucao_uuid    UUID NOT NULL REFERENCES pemap.modulo_execucoes(id) ON DELETE CASCADE,
    tempo_total_h           DOUBLE PRECISION DEFAULT 0.0,
    num_passos              INTEGER DEFAULT 0,
    metodo_integracao       TEXT DEFAULT 'rk45',
    config                  JSONB DEFAULT '{}',
    condicoes_iniciais      JSONB DEFAULT '{}',
    criado_em               TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE pemap.vivarium_estados (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    vivarium_simulacao_uuid UUID NOT NULL REFERENCES pemap.vivarium_simulacoes(id) ON DELETE CASCADE,
    tempo_h                 DOUBLE PRECISION NOT NULL,
    cd8                     DOUBLE PRECISION,
    tregs                   DOUBLE PRECISION,
    ifng                    DOUBLE PRECISION,
    tgf_beta                DOUBLE PRECISION,
    il10                    DOUBLE PRECISION,
    pdl1_tumor              DOUBLE PRECISION,
    pd1_t                   DOUBLE PRECISION,
    glicose                 DOUBLE PRECISION,
    lactato                 DOUBLE PRECISION,
    ph                      DOUBLE PRECISION,
    vegf                    DOUBLE PRECISION,
    massa_tumoral           DOUBLE PRECISION,
    estado_completo         JSONB,
    timestamp               TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============================================================================
-- 6. DOMAIN: Coupling (Morpheus <-> Vivarium)
-- ============================================================================

CREATE TABLE pemap.acoplamento_estados (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    pipeline_run_uuid       UUID NOT NULL REFERENCES pemap.pipeline_runs(id) ON DELETE CASCADE,
    tempo_h                 DOUBLE PRECISION NOT NULL,
    tgfb_morpheus           DOUBLE PRECISION,
    tgfb_vivarium           DOUBLE PRECISION,
    rigidez                 DOUBLE PRECISION,
    cd8                     DOUBLE PRECISION,
    fator_infiltracao       DOUBLE PRECISION,
    massa_tumoral            DOUBLE PRECISION,
    massa_morpheus          DOUBLE PRECISION,
    massa_vivarium          DOUBLE PRECISION,
    timestamp               TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============================================================================
-- 7. DOMAIN: Therapeutic Protocol
-- ============================================================================

CREATE TABLE pemap.protocolo_execucoes (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    pipeline_run_uuid       UUID NOT NULL REFERENCES pemap.pipeline_runs(id) ON DELETE CASCADE,
    paciente_uuid           UUID NOT NULL REFERENCES pemap.pacientes(id) ON DELETE CASCADE,
    fase03_validada         BOOLEAN DEFAULT FALSE,
    duracao_total_dias      INTEGER DEFAULT 93,
    inicio                  TIMESTAMPTZ,
    fim                     TIMESTAMPTZ,
    sucesso                 BOOLEAN DEFAULT FALSE,
    criado_em               TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE pemap.fase_execucoes (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    protocolo_execucao_uuid UUID NOT NULL REFERENCES pemap.protocolo_execucoes(id) ON DELETE CASCADE,
    fase                     TEXT NOT NULL
                            CHECK (fase IN ('fase_01_desmascaramento', 'fase_02_destruicao', 'fase_03_incineracao')),
    nome                     TEXT,
    duracao_dias             INTEGER NOT NULL,
    inicio                   TIMESTAMPTZ,
    fim                      TIMESTAMPTZ,
    sucesso                  BOOLEAN DEFAULT FALSE,
    massa_tumoral_inicial    DOUBLE PRECISION,
    massa_tumoral_final      DOUBLE PRECISION,
    reducao_percentual       DOUBLE PRECISION,
    resumo                   JSONB DEFAULT '{}',
    criado_em                TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE pemap.farmaco_administracoes (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    fase_execucao_uuid      UUID NOT NULL REFERENCES pemap.fase_execucoes(id) ON DELETE CASCADE,
    farmaco                 TEXT NOT NULL,
    mecanismo               TEXT,
    concentracao_um         DOUBLE PRECISION,
    dose_mg                 DOUBLE PRECISION,
    frequencia              TEXT,
    dia_inicio              INTEGER NOT NULL,
    dia_fim                 INTEGER,
    ativo                   BOOLEAN DEFAULT TRUE,
    criado_em               TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE pemap.letalidade_sintetica_resultados (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    fase_execucao_uuid      UUID NOT NULL REFERENCES pemap.fase_execucoes(id) ON DELETE CASCADE,
    tipo                    TEXT NOT NULL
                            CHECK (tipo IN ('parp_niraparibe', 'wee1_adavosertibe', 'sox2_sirna')),
    brca1_status            TEXT,
    brca2_status            TEXT,
    hrd_score               DOUBLE PRECISION,
    hrd_status              TEXT,
    tp53_status             TEXT,
    concentracao_um         DOUBLE PRECISION,
    sensibilidade_total     DOUBLE PRECISION,
    eficiencia              DOUBLE PRECISION,
    mortalidade_fracao      DOUBLE PRECISION,
    validado                BOOLEAN DEFAULT FALSE,
    justificativa           TEXT,
    detalhes                JSONB DEFAULT '{}',
    criado_em               TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============================================================================
-- 8. DOMAIN: AlphaFold
-- ============================================================================

CREATE TABLE pemap.alphafold_resultados (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    pipeline_run_uuid       UUID NOT NULL REFERENCES pemap.pipeline_runs(id) ON DELETE CASCADE,
    proteina_alvo           TEXT NOT NULL,
    farmaco                 TEXT NOT NULL,
    confidence_score        DOUBLE PRECISION,
    kd                      DOUBLE PRECISION,
    ki                      DOUBLE PRECISION,
    ic50                    DOUBLE PRECISION,
    estrutura_pdb           TEXT,
    docking_score           DOUBLE PRECISION,
    detalhes                JSONB DEFAULT '{}',
    criado_em               TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE pemap.parametros_farmacologicos (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    farmaco                 TEXT NOT NULL UNIQUE,
    alvo                    TEXT NOT NULL,
    km                      DOUBLE PRECISION,
    ic50_sensivel           DOUBLE PRECISION,
    ic50_resistente         DOUBLE PRECISION,
    concentracao_clinica    DOUBLE PRECISION,
    mecanismo               TEXT,
    fonte                   TEXT,
    criado_em               TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============================================================================
-- 9. DOMAIN: Configuration & Reports
-- ============================================================================

CREATE TABLE pemap.configuracoes (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    pipeline_run_uuid       UUID NOT NULL REFERENCES pemap.pipeline_runs(id) ON DELETE CASCADE,
    camada                   TEXT NOT NULL
                            CHECK (camada IN ('constantes', 'defaults_modulos', 'paciente', 'usuario')),
    chave                    TEXT NOT NULL,
    valor                    JSONB,
    criado_em                TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (pipeline_run_uuid, camada, chave)
);

CREATE TABLE pemap.relatorios (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    pipeline_run_uuid       UUID NOT NULL REFERENCES pemap.pipeline_runs(id) ON DELETE CASCADE,
    formato                  TEXT NOT NULL
                            CHECK (formato IN ('console', 'json', 'html')),
    idioma                   TEXT DEFAULT 'pt',
    conteudo                 TEXT,
    caminho_arquivo          TEXT,
    criado_em                TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============================================================================
-- 10. DOMAIN: Audit Trail
-- ============================================================================

CREATE TABLE pemap.auditoria_pipeline (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    pipeline_run_uuid       UUID NOT NULL REFERENCES pemap.pipeline_runs(id) ON DELETE CASCADE,
    acao                     TEXT NOT NULL,
    entidade                 TEXT,
    entidade_uuid            UUID,
    dados_anteriores         JSONB,
    dados_novos              JSONB,
    usuario                  TEXT DEFAULT 'system',
    timestamp                TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============================================================================
-- INDEXES
-- ============================================================================

CREATE INDEX idx_pacientes_paciente_id      ON pemap.pacientes(paciente_id);
CREATE INDEX idx_genomicos_paciente         ON pemap.dados_genomicos(paciente_uuid);
CREATE INDEX idx_clinicos_paciente          ON pemap.dados_clinicos(paciente_uuid);
CREATE INDEX idx_laboratoriais_paciente     ON pemap.dados_laboratoriais(paciente_uuid);
CREATE INDEX idx_variantes_paciente         ON pemap.variantes_genomicas(paciente_uuid);
CREATE INDEX idx_variantes_gene             ON pemap.variantes_genomicas(gene);

CREATE INDEX idx_runs_paciente              ON pemap.pipeline_runs(paciente_uuid);
CREATE INDEX idx_runs_status                ON pemap.pipeline_runs(status);
CREATE INDEX idx_runs_criado                ON pemap.pipeline_runs(criado_em DESC);

CREATE INDEX idx_mod_exec_run               ON pemap.modulo_execucoes(pipeline_run_uuid);
CREATE INDEX idx_mod_exec_nome              ON pemap.modulo_execucoes(nome_modulo);
CREATE INDEX idx_mod_exec_status            ON pemap.modulo_execucoes(status);

CREATE INDEX idx_resultados_mod_exec        ON pemap.modulo_resultados(modulo_execucao_uuid);

CREATE INDEX idx_logs_run                   ON pemap.pipeline_logs(pipeline_run_uuid);

CREATE INDEX idx_lmo_reg_mod_exec           ON pemap.lmo_registros(modulo_execucao_uuid);
CREATE INDEX idx_lmo_bif_lmo                ON pemap.lmo_bifurcacoes(lmo_registro_uuid);
CREATE INDEX idx_lmo_evt_lmo                ON pemap.lmo_eventos(lmo_registro_uuid);

CREATE INDEX idx_morph_sim_run              ON pemap.morpheus_simulacoes(pipeline_run_uuid);
CREATE INDEX idx_morph_est_sim              ON pemap.morpheus_estados(morpheus_simulacao_uuid);
CREATE INDEX idx_morph_est_tempo            ON pemap.morpheus_estados(tempo_h);

CREATE INDEX idx_viv_sim_run                ON pemap.vivarium_simulacoes(pipeline_run_uuid);
CREATE INDEX idx_viv_est_sim                ON pemap.vivarium_estados(vivarium_simulacao_uuid);
CREATE INDEX idx_viv_est_tempo              ON pemap.vivarium_estados(tempo_h);

CREATE INDEX idx_acopl_run                  ON pemap.acoplamento_estados(pipeline_run_uuid);

CREATE INDEX idx_proto_exec_run             ON pemap.protocolo_execucoes(pipeline_run_uuid);
CREATE INDEX idx_fase_exec_proto            ON pemap.fase_execucoes(protocolo_execucao_uuid);
CREATE INDEX idx_farmaco_fase               ON pemap.farmaco_administracoes(fase_execucao_uuid);
CREATE INDEX idx_letalidade_fase            ON pemap.letalidade_sintetica_resultados(fase_execucao_uuid);

CREATE INDEX idx_af_run                     ON pemap.alphafold_resultados(pipeline_run_uuid);
CREATE INDEX idx_config_run                 ON pemap.configuracoes(pipeline_run_uuid);
CREATE INDEX idx_relatorios_run             ON pemap.relatorios(pipeline_run_uuid);
CREATE INDEX idx_auditoria_run              ON pemap.auditoria_pipeline(pipeline_run_uuid);

-- ============================================================================
-- ROW LEVEL SECURITY (RLS)
-- ============================================================================

ALTER TABLE pemap.pacientes                 ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.dados_genomicos           ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.dados_clinicos            ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.dados_laboratoriais       ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.variantes_genomicas       ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.metadados_paciente        ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.pipeline_runs             ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.modulo_execucoes          ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.modulo_resultados         ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.pipeline_logs             ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.lmo_registros             ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.lmo_bifurcacoes           ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.lmo_eventos               ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.morpheus_simulacoes       ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.morpheus_estados          ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.vivarium_simulacoes       ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.vivarium_estados          ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.acoplamento_estados       ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.protocolo_execucoes       ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.fase_execucoes            ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.farmaco_administracoes    ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.letalidade_sintetica_resultados ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.alphafold_resultados      ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.parametros_farmacologicos ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.configuracoes             ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.relatorios                ENABLE ROW LEVEL SECURITY;
ALTER TABLE pemap.auditoria_pipeline        ENABLE ROW LEVEL SECURITY;

-- Authenticated users can do everything within the schema
GRANT ALL ON ALL TABLES IN SCHEMA pemap TO authenticated;
GRANT ALL ON ALL SEQUENCES IN SCHEMA pemap TO authenticated;

-- Anonymous users: read-only (for public reports)
GRANT SELECT ON ALL TABLES IN SCHEMA pemap TO anon;

-- RLS Policies: authenticated users can access all data
CREATE POLICY pemap_all_authenticated ON pemap.pacientes
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.dados_genomicos
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.dados_clinicos
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.dados_laboratoriais
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.variantes_genomicas
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.metadados_paciente
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.pipeline_runs
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.modulo_execucoes
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.modulo_resultados
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.pipeline_logs
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.lmo_registros
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.lmo_bifurcacoes
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.lmo_eventos
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.morpheus_simulacoes
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.morpheus_estados
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.vivarium_simulacoes
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.vivarium_estados
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.acoplamento_estados
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.protocolo_execucoes
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.fase_execucoes
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.farmaco_administracoes
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.letalidade_sintetica_resultados
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.alphafold_resultados
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.parametros_farmacologicos
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.configuracoes
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.relatorios
    FOR ALL TO authenticated USING (true) WITH CHECK (true);
CREATE POLICY pemap_all_authenticated ON pemap.auditoria_pipeline
    FOR ALL TO authenticated USING (true) WITH CHECK (true);

-- Anonymous: read-only on reports
CREATE POLICY pemap_anon_read_relatorios ON pemap.relatorios
    FOR SELECT TO anon USING (true);

-- ============================================================================
-- TRIGGERS: Auto-update atualizado_em
-- ============================================================================

CREATE OR REPLACE FUNCTION pemap.trigger_set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.atualizado_em = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER set_updated_at_pacientes
    BEFORE UPDATE ON pemap.pacientes
    FOR EACH ROW EXECUTE FUNCTION pemap.trigger_set_updated_at();

-- ============================================================================
-- COMMENTS
-- ============================================================================

COMMENT ON SCHEMA pemap IS 'PEMAP — Pipeline de Análise Oncológica (Modular)';
COMMENT ON TABLE pemap.pacientes IS 'Patient profiles — any patient, not just Melissa';
COMMENT ON TABLE pemap.dados_genomicos IS 'Genomic data with computed PARP sensitivity and Phase 03 validation';
COMMENT ON TABLE pemap.dados_clinicos IS 'Clinical data: diagnosis, staging, treatments';
COMMENT ON TABLE pemap.dados_laboratoriais IS 'Flexible lab results (key-value with units)';
COMMENT ON TABLE pemap.variantes_genomicas IS 'Individual genomic variants from VCF or lab reports';
COMMENT ON TABLE pemap.pipeline_runs IS 'Each pipeline execution — full historical tracking';
COMMENT ON TABLE pemap.modulo_execucoes IS 'Module execution within a pipeline run (LMO-tracked)';
COMMENT ON TABLE pemap.modulo_resultados IS 'Module output data (key-value JSONB)';
COMMENT ON TABLE pemap.lmo_registros IS 'LMO observability records (início → meio → completude)';
COMMENT ON TABLE pemap.lmo_bifurcacoes IS 'Decision points (e.g., BRCA1+ → HRD+ → PARP 4.0x)';
COMMENT ON TABLE pemap.lmo_eventos IS 'Individual observability events';
COMMENT ON TABLE pemap.morpheus_estados IS 'Morpheus state snapshots over time (10 state variables)';
COMMENT ON TABLE pemap.vivarium_estados IS 'Vivarium state snapshots over time (12 state variables)';
COMMENT ON TABLE pemap.acoplamento_estados IS 'Bidirectional coupling: TGF-β, rigidity→CD8, tumor mass sync';
COMMENT ON TABLE pemap.protocolo_execucoes IS '3-phase therapeutic protocol execution';
COMMENT ON TABLE pemap.fase_execucoes IS 'Individual phase: 01 (immune unmasking), 02 (stromal destruction), 03 (CSC incineration)';
COMMENT ON TABLE pemap.farmaco_administracoes IS 'Drug administration records per phase';
COMMENT ON TABLE pemap.letalidade_sintetica_resultados IS 'Synthetic lethality calculations (PARP, WEE1, Sox2)';
COMMENT ON TABLE pemap.alphafold_resultados IS 'AlphaFold 3 docking/protein structure results';
COMMENT ON TABLE pemap.parametros_farmacologicos IS 'Drug parameters (Km, IC50, clinical concentration)';
COMMENT ON TABLE pemap.configuracoes IS 'Layered configuration snapshots (4-layer merge)';
COMMENT ON TABLE pemap.relatorios IS 'Generated clinical reports (console, JSON, HTML)';
COMMENT ON TABLE pemap.auditoria_pipeline IS 'Full audit trail for compliance and traceability';
