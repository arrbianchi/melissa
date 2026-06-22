# LMO — Léxico Modular de Observação

## Propósito

O diretório `LMO/` contém arquivos `.yml` que documentam o estado de cada construção
do projeto **Et Factura / Mundo Guaraní Colaborativo**.

Cada arquivo representa um módulo em construção, com suas premissas, decisões,
status e observador responsável.

## Estrutura do arquivo .yml

```yaml
dominio: string                # Chave chain a ser atribuída a cada interação
modulo: string                 # Tecnologia envolvida, e.g - supabase, svelte, solana
construcao: string             # O que precisa construir
interação: int                 # Incremental até completude do aceite
observador: string             # Email do responsável
premissas: string              # o que estamos construindo precisa estar x ou y para concluir
avaliacao: string               # Comentário qualitativo pós-ação
analise:                        # Perguntas e respostas OB ↔ CPLO
  - pergunta: string
    resposta: string
  # quantas forem necessárias
síntese: string                # Resumo da análise, decisões e próximos passos
status: string                 # início | meio | completude
```

## Regra de nomeação

```
{modulo}-{construcao}-{categoria}-{interacao}.yml
```

## Mandamento do Observador

> **Nenhuma ação pode ser executada sem autorização explícita do observador.**
> A cada nova folha de um novo modulo, precisa necessariamente avaliar se a estrutura já existe, quando não, seguir a ordem específicada na regra de nomeção, criando pasta e arquivo. Quando sim, apenas acompanhar o fluxo orgânico que já se encontra.
> O status é atribuído somente pelo observador.
> O observador é o único que pode alterar o status de uma construção.
> O modelo generativo pode usar da estrutura da analise para fazer as perguntas para o observador. O modelo generativo não pode responder as próprias perguntas que fizer ao Observador. Deve aguardar a resposta do observador
> A cada nova interação na mesma construção, deve-se incrementar o campo `interação` contando a partir da primeira e garantindo o incremental até a última ordenada e cronologicamente do maior para o menor e assim gerar um novo arquivo da mesma folha que originou-se
> na folha existente — nunca sobrescrever a interação anterior sem registro.
>
> Toda vez que você bater no arquivo, lembre-se:
> "Preciso passar por este mandamento — o status só muda quando o observador disser que mudou,
> e nenhuma ação pode ser tomada sem sua autorização."
> A síntese é aonde o plano de ação ocorre a partir do modelo .generativo, descritivo e comandos a serem executados