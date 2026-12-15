# Como ler os resultados do Gene-In

Um relatório do Gene-In descreve o que o programa registrou em uma execução. Um candidato merece revisão humana. A similaridade observada não confirma a presença de um vírus, sua origem, a espécie ou a causa de uma doença.

## Do arquivo à conclusão

| Pergunta | Onde procurar | Limite de interpretação |
|---|---|---|
| A qual amostra pertence o resultado? | Identificador da amostra e, se houver, do lote | Uma mesma amostra pode aparecer em mais de uma execução. |
| Qual versão gerou o arquivo? | Nome do produto, versão do programa e identificador da revisão do código | A versão do formato Evidence descreve a estrutura dos dados. |
| O processamento terminou? | Estado da execução e verificação dos arquivos | A conclusão de uma tarefa informa o estado técnico. A interpretação científica é uma avaliação separada. |
| O que foi observado? | Síntese da amostra, tabela de candidatos e observações técnicas | O resultado se limita aos dados, às referências e às condições registradas. |
| O que permanece incerto? | Limitações, estado dos controles e campos sem medida | Ausência de candidato não exclui a presença do alvo. |

O relatório de lote resume várias amostras. A linha de uma amostra não substitui as observações do relatório individual. A síntese e o relatório detalhado podem contar unidades diferentes.

## Unidades e denominadores

| Termo | Significado no relatório |
|---|---|
| Leitura (*read*) | Registro individual de sequenciamento. Um par reúne duas leituras correspondentes, R1 e R2. |
| Contig | Sequência montada. A contagem de contigs difere da contagem de leituras. |
| Segmento de alinhamento (HSP) | Trecho de alinhamento local. Uma sequência pode contribuir com vários segmentos. |
| Referência | Registro do banco consultado. O número de identificadores distintos não equivale ao número de espécies. |
| Região (*locus*) | Porção delimitada de uma referência. Uma medida local não caracteriza necessariamente o genoma inteiro. |
| Comprimento (pb) | Comprimento em pares de bases. O cabeçalho informa se a medida corresponde à sequência ou ao alinhamento. |
| Identidade (%) | Proporção de posições idênticas no alinhamento considerado. Não expressa a probabilidade de presença do alvo. |
| Cobertura | Fração de uma sequência ou região abrangida pela medida indicada. O denominador deve acompanhar qualquer valor citado. |

**Exemplo de leitura de uma porcentagem.** Em uma tabela ilustrativa, 8 de 10 registros correspondem a 80% dos registros avaliados. Se a unidade for um alinhamento, o percentual descreve alinhamentos. Não se pode atribuir esse percentual às amostras sem uma contagem por amostra.

## Zero, ausência de medida e códigos

| Registro | Leitura |
|---|---|
| `0` em uma contagem medida | A avaliação resultou em contagem nula. |
| `NA` ou `null` em uma métrica | O valor não está disponível. Consulte o estado da medida. |
| `NOT_EVALUATED` | O critério não foi avaliado. |
| `DETECTED` em um registro de compatibilidade | Candidato para revisão humana. O código não comprova presença. |
| `REVIEW` | Registro mantido para revisão. O campo de origem informa se a classificação se refere à amostra ou ao candidato. |

Os identificadores e códigos nos arquivos estruturados permanecem na grafia original para permitir a comparação entre registros. A tradução dos rótulos no painel não modifica esses arquivos.

## Limitações atuais

**Em espera.** A distinção entre cobertura de uma região e cobertura genômica, a especificidade em múltiplas regiões e o estado dos controles com suporte zero permanecem em revisão. Essas pendências podem afetar a interpretação de `DETECTED`. O aviso não indica que os critérios tenham sido corrigidos ou desativados.

**Em desenvolvimento.** Remapeamento e comparação competitiva (*decoy*) são recursos experimentais. O registro de que um recurso foi configurado não comprova sua execução nem a validade de sua interpretação.

## Redação para comunicação científica

**Com candidatos**

> A execução registrou candidatos para revisão humana nas condições avaliadas.

**Sem candidatos**

> A execução não recuperou candidatos nas condições avaliadas. Esse resultado não exclui a presença do alvo.

Ao citar uma tabela, inclua a unidade, o denominador, a versão do programa e a identificação da execução. Mantenha as limitações junto dos resultados ao compartilhar um trecho fora do relatório.

[Estado da validação](validacao.md) · [Citação](citacao.md) · [Documentação](README.md)
