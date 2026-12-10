# Montador Gene-In Builder (opcional)

[Guia do Desktop](LEIA-ME.md) · [Uso e bancos](../uso-e-bancos.md)

O Gene-In Desktop traz Velvet, SPAdes, metaSPAdes e MULTI prontos. O **Gene-In Builder `1.1.1`** (cópia embutida da candidata de correção `1.1.1`, commit `c7a3121`; a tag `genein-builder-1.1.1` é decisão do autor) é um montador adicional, opcional, que só é instalado se você pedir.

## O que ele é

O Builder não é um montador novo: a montagem é o MEGAHIT 1.2.9 com `--min-count 1 --min-contig-len 1`. O que ele acrescenta é o que fica em volta: filtro opcional de hospedeiro e contaminantes, entrega dos pares não montados com a conta fechada e uma saída estável. Ele entrega contigs de 200 pb ou mais, fragmentos de 50 a 199 pb e fragmentos restritos de menos de 50 pb.

O Builder realiza montagem. O Desktop `0.2.0` usa a cópia embutida `1.1.1` (e aceita também `1.0.0`, `1.0.1`, `1.0.2`, `1.1.0` e a `3.0.0b1`), alinhada ao `--builder-dir` do Motor `2.1.0`. O `resumo.json` de cada execução precisa existir e concordar com o manifesto e com os arquivos; senão a montagem é recusada. A compatibilidade de software não acrescenta validação científica.

## Instalar

Na tela **Ambiente e importação**, com o painel encerrado e o ambiente já preparado, clique em **Instalar montador Gene-In Builder…** e confirme.

A instalação cria um ambiente separado dentro do Gene-In, em `builder-env`, ao lado do ambiente científico. São cerca de 220 MB baixados, com MEGAHIT 1.2.9 e minimap2 2.28 próprios, e é preciso ter cerca de 2 GB livres no disco do ambiente (sem isso, a instalação é recusada antes do download). O cache de pacotes é o mesmo do ambiente científico. **O ambiente científico atual não é alterado nem reinstalado**, e os montadores existentes continuam como estão. Repetir a instalação é seguro.

O andamento aparece na linha de estado e no diagnóstico. **Cancelar instalação do Builder** interrompe o download; fechar a janela durante a instalação pergunta se você quer aguardar ou cancelar. Sem internet, a tela diz que não foi possível baixar os pacotes e que o ambiente principal não foi alterado. Uma segunda instalação ao mesmo tempo é recusada.

## Atualizar

Se houver um Gene-In Builder mais antigo instalado (por exemplo `1.0.2`), a tela mostra a versão instalada e o botão vira **Atualizar montador Gene-In Builder…**. Até a atualização, a versão instalada continua disponível nas análises. Se a atualização não terminar (cancelada, sem internet), a versão anterior volta a ficar instalada.

Sem o Builder instalado, escolher essa opção de montador falha com erro explícito: o Gene-In não troca por outro montador no lugar dele.

## Usar

Em **Nova análise → Configuração**, escolha **Gene-In Builder (opcional)** no campo de montagem. O Builder não entra no MULTI: a escolha é sempre explícita.

As threads escolhidas no Gene-In chegam ao MEGAHIT do Builder. As saídas originais ficam em `builder_raw/`, dentro da pasta de montagem da amostra, com o manifesto, as tabelas e o RESUMO da execução. A versão, o commit, o motor e o estado ficam em `builder_provenance.env`.

O FASTA publicado ao Gene-In sai das tabelas de fragmentos, uma vez por registro, com cabeçalhos que trazem a faixa de tamanho e a restrição de cada sequência. Os fragmentos restritos (< 50 pb, especificidade não validada) ficam de fora por padrão, como pede o README do Builder, e a proveniência conta quantos (`BUILDER_RESTRICTED_EXCLUDED`); para incluí-los, defina `GENEIN_BUILDER_INCLUDE_RESTRICTED=1`. Sequências com menos de 20 pb não são publicadas e ficam contadas na proveniência.

## Leituras não montadas

As leituras que o Builder **não conseguiu montar** entram na busca inteiras, a partir de 20 pb; as acima de 100 pb vão pela busca convencional (blastn, word size 11), sem fatiar nem aparar. Elas se somam às sequências montadas, às leituras curtas e ao resgate do próprio Gene-In: nenhum desses braços é desligado quando o Builder é escolhido. O balanço da coleta, no fim do relatório, mostra quantas sequências entraram por cada caminho.

Se houver mais de 250.000 leituras não montadas, nenhuma delas é coletada e o relatório registra o aviso `UNASSEMBLED_READS_ABOVE_LIMIT`. É um limite de engenharia, não científico: evita mandar uma amostra inteira para o BLAST quando quase nada foi montado, o que costuma indicar leituras do hospedeiro. Ative o filtro de hospedeiro ou defina outro valor em `UNASSEMBLED_MAX_READS=` no arquivo `config/picornavirus.env` da pasta de dados (**Abrir pasta de dados e resultados**).

Repetir a mesma leitura não cria suporte: ocorrências são proveniência, e o suporte continua vindo do remapeamento, que exige templates independentes.

## Limites conhecidos

O filtro de hospedeiro e contaminantes do próprio Builder (`--hospedeiro`, `--contaminantes`) não é acionado por esta integração. O filtro de hospedeiro do Gene-In continua sendo o da própria análise.

Nenhuma execução integrada do Builder dentro do Gene-In Desktop foi feita em Windows até agora, nem em dado real com verdade conhecida. Se o Gene-In identifica mais com a saída do Builder do que sem ela é uma pergunta em aberto, não medida.
