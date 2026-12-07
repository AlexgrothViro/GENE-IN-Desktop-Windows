# Verificações adicionais: painel competitivo e remapeamento

[README](../README.md) · [Bancos](bancos.md) · [Resultados](resultados.md)

Sem estas duas verificações, todo candidato fica no nível mais baixo de evidência, **sinal por similaridade**. Elas são o que permite chegar aos níveis **atribuído à referência** e **suportado por leituras**.

| Verificação | Pergunta que ajuda a responder |
|---|---|
| **Painel competitivo** (decoy) | A sequência se parece mais com o vírus alvo ou com uma explicação alternativa, como hospedeiro, contaminante, vetor ou vírus próximo? |
| **Remapeamento** | As leituras originais da amostra sustentam o trecho, com moléculas independentes? |

As duas são independentes: dá para ligar uma, a outra ou as duas. O aplicativo **não monta esses arquivos por você**. Ele confere os arquivos que você informa, mas não escolhe referências, contaminantes, tipo de biblioteca nem identificadores moleculares.

## Arquivos necessários

**Painel competitivo:**

- um banco BLAST local com o alvo e os competidores, com o manifesto de integridade;
- uma tabela de rótulos (TSV) que diga a categoria de cada referência do banco: `TARGET_VIRUS`, `NEAR_NON_TARGET_VIRUS`, `HOST`, `VECTOR_ADAPTER`, `KNOWN_CONTAMINANT` ou `SYNTHETIC_SEQUENCE`. Os identificadores da tabela precisam ser exatamente os do banco.

**Remapeamento:**

- o FASTA da referência;
- o índice dessa mesma referência, feito a partir das mesmas sequências;
- as leituras pareadas da análise.

Guarde os componentes de cada conjunto juntos e preserve os originais. Ter categorias na tabela não garante que o painel cubra todas as explicações alternativas que importam para a sua amostra.

## Espaço e tempo

As duas verificações podem usar bem mais disco e tempo que a análise básica.

- **Painel competitivo:** a tabela de resultados cresce com *consultas × referências do painel*. Por exemplo, 10.000 consultas contra 2.000 referências podem gerar até 20 milhões de linhas. Prefira painéis pequenos e bem escolhidos.
- **Remapeamento:** antes de começar, a etapa confere se há espaço livre de cerca de **6 vezes o tamanho dos FASTQ comprimidos**. Se não houver, para com uma mensagem de disco insuficiente.

## Como ligar

Em **Nova análise → 4. Configuração → Verificações adicionais (opcionais)**, cada verificação tem três estados:

| Estado | O que acontece |
|---|---|
| **Usar configuração** | Vale o que está na configuração salva. O painel mostra o valor e os caminhos em uso |
| **Ligado nesta execução** | Liga só para esta análise, com os caminhos que você informar |
| **Desligado nesta execução** | Desliga só para esta análise, mesmo que a configuração salva a ligue |

Preencha os campos:

| Campo | O que informar |
|---|---|
| Prefixo do banco competitivo | O caminho do banco, sem a extensão de um dos arquivos |
| Tabela de rótulos (TSV) | O caminho da tabela desse banco |
| Referência do remapeamento (FASTA) | O caminho do FASTA |
| Prefixo do índice de remapeamento | O caminho comum dos arquivos do índice, sem a extensão |
| Tipo de biblioteca | O tipo da biblioteca, ou **Não informado** se você não souber |

Estes campos aceitam caminhos do Windows (`D:\...`) e do WSL (`/mnt/d/...`). Prefira pastas sem espaços no nome.

## Conferir antes de rodar

Clique em **Conferir arquivos opcionais**. A conferência verifica:

- se o manifesto do banco existe e se os arquivos não foram alterados;
- se a tabela de rótulos está bem formada, sem identificadores repetidos e só com categorias aceitas;
- se o banco e a tabela têm exatamente os mesmos identificadores. Se não tiverem, a mensagem mostra quantos e até 20 exemplos;
- se a referência e o índice do remapeamento têm as mesmas sequências;
- se o tipo de biblioteca é válido.

**Arquivos opcionais conferidos** quer dizer só que os arquivos passaram nessas verificações. Não quer dizer que o painel seja completo nem que haja confirmação biológica. Se você mudar algum arquivo ou seleção, confira de novo.

## Mensagens comuns

| Mensagem | O que fazer |
|---|---|
| Complete as opções | Falta preencher algum campo da verificação ligada |
| Manifesto ou rótulos não encontrado | Confira o caminho e se os arquivos que acompanham o banco estão juntos |
| Banco alterado ou incompleto | Algum arquivo do banco não confere com o manifesto. Use uma cópia íntegra. Não edite os hashes para passar na conferência |
| Rótulos inválidos ou duplicados | Corrija a tabela para que corresponda ao banco |
| Referência e índice incompatíveis | Use referência e índice da mesma preparação |
| `perfil B pedido, mas a competição está desligada` | A configuração pede a busca competitiva, mas o painel competitivo foi desligado. Ligue o painel ou ajuste a configuração |

## Depois da análise

Em **Resultados**, a existência de um arquivo de competição ou de suporte, sozinha, não prova que a verificação rodou por completo: o arquivo pode estar vazio ou registrar que a etapa ficou indisponível. Confira os avisos do relatório.

Para repetir uma análise com as mesmas escolhas, use **Revisar antes de repetir** e confira os caminhos de novo, porque os arquivos podem ter mudado.
