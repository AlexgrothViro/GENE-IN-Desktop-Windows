# Montador opcional Gene-In Builder

[README](../README.md) · [Instalação](instalacao.md)

O Gene-In Desktop já vem com Velvet, SPAdes, metaSPAdes e MULTI prontos. O **Gene-In Builder 1.0.2** é um montador adicional, instalado só se você pedir.

## O que ele é

O Builder usa o MEGAHIT 1.2.9 para montar (`--min-count 1 --min-contig-len 1`). O que ele acrescenta é o que fica em volta da montagem: a entrega das leituras que não foram montadas e uma saída estável, separada por tamanho:

| Saída | Tamanho |
|---|---|
| Contigs | 200 pb ou mais |
| Fragmentos | 50 a 199 pb |
| Fragmentos restritos | menos de 50 pb |

O Builder monta; ele não identifica vírus. Usá-lo não acrescenta validação científica à análise.

## Instalar

1. Prepare o ambiente normalmente e clique em **Encerrar painel**.
2. Na tela de ambiente, clique em **Instalar montador Builder…** e confirme.

São cerca de 220 MB baixados, com MEGAHIT 1.2.9 e minimap2 2.28 próprios. A instalação cria um ambiente separado: as ferramentas científicas principais **não são alteradas nem reinstaladas**. Repetir a instalação não causa problema.

## Usar

Em **Nova análise → 4. Configuração**, escolha **Gene-In Builder (opcional)** no campo **Montagem**. Se o Builder não estiver instalado, a análise falha com um erro claro: o Gene-In não troca por outro montador sem avisar. O Builder não faz parte do MULTI.

- As threads escolhidas na análise são usadas pelo MEGAHIT.
- Os **fragmentos restritos** (menos de 50 pb) ficam fora da busca por padrão, porque a especificidade deles não foi validada. O relatório informa quantos ficaram de fora.
- Sequências com menos de 20 pb nunca entram na busca.
- As saídas originais do Builder ficam na pasta `builder_raw/` da montagem, e a versão usada fica registrada em `builder_provenance.env`.

## Leituras não montadas

As leituras que o Builder não conseguiu montar entram na busca inteiras, a partir de 20 pb. Elas se somam às sequências montadas e à recuperação de fragmentos curtos. O fim do relatório mostra quantas sequências vieram de cada caminho.

Se houver mais de 250.000 leituras não montadas, nenhuma delas é usada, e o relatório mostra o aviso `UNASSEMBLED_READS_ABOVE_LIMIT`. Isso costuma indicar que quase tudo é do hospedeiro. Nesse caso, ligue o [filtro do hospedeiro](bancos.md#filtro-do-hospedeiro).

A mesma leitura repetida várias vezes não conta como suporte. O suporte vem do [remapeamento](decoy-e-remapeamento.md), que exige moléculas independentes.
