# Como ler o resultado

[README](../README.md) · [Verificações adicionais](decoy-e-remapeamento.md) · [Validação](validacao.md)

O Gene-In Desktop não diz "o vírus X está na amostra". Ele mostra **quais sequências da amostra se parecem com quais referências do banco**, e **quanta evidência** sustenta cada uma. A decisão é de quem revisa.

## Estado da amostra

No topo de **Resultados**, a amostra recebe um destes estados:

| O que aparece | O que significa |
|---|---|
| **Candidatos para revisão** | Há candidatos, e a amostra cumpre a regra de qualificação, com controle negativo aprovado no lote |
| **Candidatos para revisão (amostra não qualificada ou sem controle negativo aprovado)** | Há candidatos, mas falta pelo menos uma condição: controle negativo aprovado, quantidade suficiente de sequência ou suporte independente. É o estado normal de uma **análise avulsa**, feita sem lote |
| **Sem candidatos para revisão** | A análise terminou bem e não encontrou candidato nas condições configuradas. **Isso não prova que o vírus esteja ausente** |
| **Execução incompleta ou inválida** | A análise não pôde ser avaliada. Falha técnica não é resultado negativo: confira os avisos e o registro, corrija a causa e repita |

**Regra de qualificação da amostra.** Um candidato é um trecho de pelo menos 20 pb cujo melhor alinhamento é com o alvo. A amostra se qualifica quando tem:

- pelo menos 2 trechos de 50 pb ou mais, somando 150 pb ou mais; **ou**
- 1 trecho específico do alvo, com 150 pb ou mais; **ou**
- cobertura de pelo menos 20% da referência.

Mesmo qualificada, sem controle negativo aprovado no lote a amostra continua marcada como "para revisão". Leituras isoladas, sem suporte por remapeamento, também mantêm a amostra nesse estado.

Quando o melhor alinhamento de um trecho é com hospedeiro ou contaminante, ele vai para um bloco exploratório e não entra no resultado.

## Nível de evidência de cada candidato

No quadro **Evidência graduada**:

| Nível | O que foi observado |
|---|---|
| **Sinal por similaridade** | Há alinhamento com uma referência do banco. Em fragmentos curtos, isso acontece por acaso: amostras sem o alvo produziram centenas de sinais neste nível |
| **Atribuído à referência** | No [painel competitivo](decoy-e-remapeamento.md), a referência do alvo venceu, sem empate |
| **Suportado por leituras** | Além disso, o [remapeamento](decoy-e-remapeamento.md) encontrou pelo menos 2 moléculas independentes e 2 posições de início distintas no trecho |
| **Confirmação externa registrada** | Você registrou um ensaio de laboratório. O Gene-In guarda o registro, mas não verifica o ensaio |

Os três primeiros níveis são cumulativos. Sem o painel competitivo e o remapeamento, todos os candidatos ficam no primeiro.

O relatório também avisa quando a evidência é fraca, por exemplo quando o mesmo sinal aparece no controle negativo ou quando a competição entre referências não foi testada.

### Registrar uma confirmação externa

Se você confirmou um candidato por PCR ou sequenciamento, abra **Registrar confirmação externa**, no quadro de evidência graduada. Informe a referência confirmada, o método, o identificador do laudo ou do ensaio e quem registrou. O registro fica separado da análise original, que não é alterada.

## Termos que aparecem no relatório

| Termo | Significado |
|---|---|
| **Empate** (`AMBIGUOUS`) | O alvo e um não-alvo ficaram muito próximos no alinhamento. O candidato não sobe de nível |
| **Não avaliado** (`NOT_EVALUATED`) | A verificação não foi feita ou os critérios não permitem decidir. Isso não conta a favor do candidato |
| `COMPETITION_NOT_TESTED` | O banco não tinha competidores, então a especificidade não foi testada |
| `UNASSEMBLED_READS_ABOVE_LIMIT` | Havia leituras não montadas demais, e nenhuma foi usada. Considere ligar o filtro do hospedeiro |
| **Cobertura não medida** (`null`) | Faltou informação para medir. É diferente de cobertura zero |

Um mesmo trecho repetido muitas vezes não equivale a muitas moléculas: contagem de cópias não é suporte.

## Arquivos

Para baixar os arquivos, use **Resultados** ou **Abrir pasta de dados e resultados**.

| Arquivo | Conteúdo |
|---|---|
| `candidate_sequences.fa` | As sequências candidatas, para revisão. Não são necessariamente virais |
| `candidate_summary.tsv` | Uma linha por candidato, com o melhor alinhamento (maior bitscore), referência, identidade e contagens |
| `candidate_sequences.tsv` | Todos os alinhamentos de cada candidato |
| `evidence_report.md` | O relatório legível: estado da amostra, avisos e medidas |
| `sample_evidence.json` | Os mesmos dados em formato para programas |
| Laudo com evidência graduada | O nível de cada candidato, baixado pelo botão **Baixar laudo com evidência graduada** |
| `run_state.json`, `artifact_manifest.json` | Estado final e hashes de integridade dos arquivos |

## O que guardar

Para que a análise possa ser conferida e citada, guarde a pasta inteira do resultado, o banco usado (com o manifesto) e, se possível, as entradas. O bloco `build_identity` do relatório traz a versão do aplicativo e a identificação exata do código usado.
