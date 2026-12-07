# O que já foi validado

[README](../README.md) · [Como ler o resultado](resultados.md)

O Gene-In Desktop é uma **versão beta para pesquisa**. Esta página separa o que foi testado do que ainda não foi.

## Resumo

| Pergunta | Resposta atual |
|---|---|
| O programa instala e roda no Windows? | Uma versão anterior (0.1.7) foi instalada numa VM Windows 11 que já tinha WSL e rodou análises positiva, negativa e em lote. PREENCHER: teste da versão publicada |
| A análise funciona de ponta a ponta? | Sim, em dados sintéticos, no Linux e nos testes automáticos de cada versão |
| O caminho dos fragmentos de 20–100 pb funciona? | O caminho roda nos testes, com sequências sintéticas de 20 a 100 pb. Isso mostra que o software funciona, **não** que ele recupere esses fragmentos em amostras reais |
| Qual a sensibilidade e a especificidade? | **Não medidas.** Não há avaliação em amostras reais |
| Serve para diagnóstico clínico? | **Não.** Não há alegação de uso clínico, conformidade regulatória nem quantificação de carga viral |

## O que os testes sustentam

- **Software:** cada versão passa por testes automáticos. Eles incluem amostras sintéticas positivas e negativas, uma amostra "suja", com hospedeiro e bactéria misturados, e a troca de montador quando um falha.
- **Instalação:** o instalador é gerado e conferido automaticamente a cada versão.
- **Regras de evidência:** foram revisadas depois que um controle negativo sintético com hospedeiro e bactéria aparecia como positivo na versão anterior. Hoje esse caso fica sem sinal. As mudanças estão no [histórico de versões](../CHANGELOG.md).

## O que ainda falta

- Definir formalmente o domínio de validação: uso pretendido, organismos, plataformas de sequenciamento, tipos de amostra e o custo de cada tipo de erro.
- Medir a recuperação por comprimento do fragmento, quantidade de leituras, divergência em relação à referência e erros de sequenciamento.
- Contar os candidatos falsos e o trabalho de triagem que eles geram.
- Reproduzir os resultados de forma independente, num ambiente novo.
- Instalar num Windows sem WSL e numa rede com proxy institucional.

## Como usar o resultado com responsabilidade

- Trate cada candidato como **hipótese** a confirmar por um método independente, como PCR ou sequenciamento dirigido.
- Use **controles negativos** no lote. Sem eles, a amostra fica sempre "para revisão".
- Use o [painel competitivo](decoy-e-remapeamento.md) com hospedeiro e contaminantes da sua matriz.
- A ausência de candidatos **não exclui** a presença do vírus.
- Similaridade com uma referência não estabelece espécie, origem nem táxon novo, e não estima a completude do genoma.

## Estudos anteriores

Estudos com picornavírus e com o hospedeiro *Sus scrofa*, feitos em versões anteriores do Gene-In, continuam como registro histórico. Eles usaram outra configuração e não medem o desempenho desta versão. Uma campanha sintética anterior, com 27 bibliotecas, não atingiu o critério de aceite definido para ela. Esse resultado não foi reclassificado.
