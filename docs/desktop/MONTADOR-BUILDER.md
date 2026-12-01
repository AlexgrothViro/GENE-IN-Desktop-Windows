# Montador Gene-In Builder (opcional)

[Guia do Desktop](LEIA-ME.md) · [Uso e bancos](../uso-e-bancos.md)

O Gene-In Desktop traz Velvet, SPAdes, metaSPAdes e MULTI prontos. O **Gene-In Builder 1.0.1** é um montador adicional, opcional, que só é instalado se você pedir.

## O que ele é

O Builder não é um montador novo: a montagem é o MEGAHIT 1.2.9 com `--min-count 1 --min-contig-len 1`. O que ele acrescenta é o que fica em volta: filtro opcional de hospedeiro e contaminantes, entrega dos pares não montados com a conta fechada e uma saída estável. Ele entrega contigs de 200 pb ou mais, fragmentos de 50 a 199 pb e fragmentos restritos de menos de 50 pb.

O Builder realiza montagem, não identificação viral. A compatibilidade de software não acrescenta validação científica.

## Instalar

Na tela **Ambiente e importação**, com o painel encerrado e o ambiente já preparado, clique em **Instalar montador Builder…** e confirme.

A instalação cria um ambiente separado dentro do Gene-In, em `builder-env`, ao lado do ambiente científico. São cerca de 220 MB baixados, com MEGAHIT 1.2.9 e minimap2 2.28 próprios. **O ambiente científico atual não é alterado nem reinstalado**, e os montadores existentes continuam como estão. Repetir a instalação é seguro.

Sem o Builder instalado, escolher essa opção de montador falha com erro explícito: o Gene-In não troca por outro montador no lugar dele.

## Usar

Em **Nova análise → Configuração**, escolha **Gene-In Builder (opcional)** no campo de montagem. O Builder não entra no MULTI: a escolha é sempre explícita.

As threads escolhidas no Gene-In chegam ao MEGAHIT do Builder. As saídas originais ficam em `builder_raw/`, dentro da pasta de montagem da amostra, com o manifesto, as tabelas e o RESUMO da execução. A versão, o commit, o motor e o estado ficam em `builder_provenance.env`.

O FASTA publicado ao Gene-In sai das tabelas de fragmentos, uma vez por registro, com cabeçalhos que trazem a faixa de tamanho e a restrição de cada sequência. Os fragmentos restritos (< 50 pb, especificidade não validada) ficam de fora por padrão, como pede o README do Builder, e a proveniência conta quantos (`BUILDER_RESTRICTED_EXCLUDED`); para incluí-los, defina `GENEIN_BUILDER_INCLUDE_RESTRICTED=1`. Sequências com menos de 20 pb não são publicadas e ficam contadas na proveniência.

## Limites conhecidos

Os **pares não montados** que o Builder entrega ainda não são aproveitados pelo Gene-In: o coletor desta versão lê as leituras de 20 a 100 pb e as sequências montadas, e os pares não montados de 150 pb ficam de fora. Aceitar qualquer tamanho é trabalho em andamento no motor, fora desta entrega.

O filtro de hospedeiro e contaminantes do próprio Builder (`--hospedeiro`, `--contaminantes`) não é acionado por esta integração. O filtro de hospedeiro do Gene-In continua sendo o da própria análise.

Nenhuma execução integrada do Builder dentro do Gene-In Desktop foi feita em Windows até agora, nem em dado real com verdade conhecida. Se o Gene-In identifica mais com a saída do Builder do que sem ela é uma pergunta em aberto, não medida.
