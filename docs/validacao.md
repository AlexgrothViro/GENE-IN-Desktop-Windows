# Estado da validação científica

A entrega atual organiza candidatos de alinhamento para revisão humana. Hospedeiro e banco são escolhas da análise. O interesse declarado continua sendo fragmentos de 20–100 pb e poucas leituras. A rota curta pública não foi demonstrada de ponta a ponta. O PASS das fixtures sintéticas de 150 pb não é esse domínio.

## Domínio de validação

Nenhum campo tem valor sugerido.

| Campo | Estado |
|---|---|
| Tarefa/uso | PENDENTE DE DECISÃO DO AUTOR |
| Resolução taxonômica | PENDENTE DE DECISÃO DO AUTOR |
| Catálogo e versão | PENDENTE DE DECISÃO DO AUTOR |
| Plataforma/biblioteca | PENDENTE DE DECISÃO DO AUTOR |
| Matrizes | PENDENTE DE DECISÃO DO AUTOR |
| Significado de poucas reads | PENDENTE DE DECISÃO DO AUTOR |
| Interferentes | PENDENTE DE DECISÃO DO AUTOR |
| Custo dos erros | PENDENTE DE DECISÃO DO AUTOR |

Leitura permitida, quando o dado existe: candidato de alinhamento no catálogo X versão Y; suporte observado; não avaliado; fora do envelope; requer revisão humana e confirmação ortogonal.

Este texto não alega uso clínico, conformidade regulatória nem quantificação de carga. O [contrato de saídas](CONTRATO_SAIDAS.md) separa candidato, atribuição, suporte observado e confirmação externa. O programa não emite a confirmação externa.

Como contexto, não como conformidade: o sumário do Manual Terrestre da WOAH, consultado em 2026-11-09, lista o capítulo 1.1.7 como “Standards for high throughput sequencing, bioinformatics and computational genomics”, versão adotada em maio de 2016 ([sumário](https://www.woah.org/fileadmin/Home/eng/Health_standards/tahm/A_summry.htm)). O capítulo de validação de ensaios nesse mesmo sumário é o 1.1.6. Nenhum dos dois é aceite deste repositório.

Nota de comparador, não resultado do Gene-In: a ajuda do CZ ID registra que alinhamentos de nucleotídeo menores que 36 pb são filtrados pelo pipeline ([Filter Sample Report Table](https://chanzuckerberg.zendesk.com/hc/en-us/articles/360036305973-Filter-Sample-Report-Table), consulta em 2026-11-09). O manual do Kraken 2 registra k = 35 como padrão e que sequências menores que k não são classificadas ([Custom Databases](https://kraken2.readthedocs.io/en/latest/custom_databases.html)). Com esse padrão, Kraken 2 não é comparador para 20–34 pb. Não há, neste repositório, declaração verificada de outra ferramenta como validação dessa faixa.

## O que os registros sustentam, por camada

O PASS de 150 pb não entra na linha de 20–100 pb.

| Camada | O que o registro sustenta | O que não sustenta |
|---|---|---|
| Técnica, Linux, fixtures de 150 pb no snapshot local 0694ec6 | Desfechos declarados do teste canônico nas duas fixtures sintéticas, com hospedeiro desligado e perfil A | Domínio de 20–100 pb, poucas leituras, matriz ou táxon |
| Analítica, módulo curto isolado em outra candidata | Auto-recuperação de queries do próprio genoma quando ele está no catálogo daquele ensaio, e hits locais também fora desse desenho, como registro histórico | Fluxo público de ponta a ponta, ranking entre ferramentas, generalização |
| Real, uma run pública com spike-in no pacote daquele módulo | Alinhamentos de um subconjunto a um catálogo de três referências, sem verdade por read | Desempenho por amostra, coorte, uso clínico |
| Windows | Registro de verificação de pacote; instalador final da 0.1.7 não aceito | Produto instalável |
| IA / avaliador | Proposta escrita, sem execução neste material | Benefício de um avaliador ou de um modelo de linguagem |

## Registro histórico

Material suíno e de picornavírus, e listas como PTV, PSV, SVA e EV-G, ficam como estudos já feitos, com data nos relatórios de origem. Não foram invalidados. Não são requisito atual. Também não autorizam leitura universal. Sus scrofa é exemplo opcional de hospedeiro.

Checagens funcionais antigas, quando existiram, usaram referências exatas, uma semente, sem erro de sequenciamento e com filtro de hospedeiro desligado. Não estimam sensibilidade ou precisão em material biológico degradado. Alinhamentos e bases alinhadas não são identificação. Candidatos espúrios continuam possíveis e devem permanecer visíveis para revisão.

A campanha histórica de 27 bibliotecas sintéticas e 108 braços comparativos foi concluída. Ela pertence a uma configuração anterior, apresentou discordâncias de atribuição taxonômica e conserva G0.8 reprovado e validação integral não aprovada. Não foi reexecutada nem reclassificada com esta entrega. Seus resultados não comprovam o desempenho da nova recuperação de reads/candidatos de 20–100 pb.

As correções de 05/10 separaram disponibilidade e qualificação, corrigiram a redundância de posições alinhadas e explicitaram atribuição taxonômica e competição por referência/query/perfil. Qualificação científica permanece `NOT_EVALUATED`; preferência taxonômica é restrita aos hits rotulados reportados no painel.

Permanecem pendentes uma avaliação da recuperação por comprimento, quantidade de fragmentos, divergência e erros, depois que o domínio existir; a contagem de candidatos indesejados e da triagem; a comparação pareada dos componentes; e reprodução independente em ambiente novo. O desenho e os critérios devem ser definidos antes da avaliação final. Fundo de hospedeiro só entra se o domínio o incluir.

A [integração 2.0.2](integracao-memoria-22out.md) altera como determinadas etapas guardam e percorrem os dados. Equivalência de saídas, testes de falha, medições sintéticas de recursos e execução do pacote são verificações de engenharia. Não são uma repetição do piloto, não acrescentam métricas de sensibilidade/especificidade e não reclassificam G0.8 ou SAT4–6. O Gene-In Builder é um trabalho separado e seus resultados não são transferidos para esta distribuição.

Publicar esta fonte no GitHub registra a entrega de software. Esse ato não representa aprovação dos portões históricos, confirmação biológica ou aceitação acadêmica da dissertação.
