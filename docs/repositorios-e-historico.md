# Gene-In: repositório principal e histórico

O motor público está em [AlexgrothViro/Gene-In](https://github.com/AlexgrothViro/Gene-In) (antes `GENE-IN-2.0.0`); este repositório é o Gene-In Desktop, cujo motor é um build próprio (`2.0.2+desktop.0.1.8`). O nome anterior `gene-in-estabilizado` não é este repositório. Esta árvore identifica a versão de software **2.0.2**, com memória em disco, painel e fechamento de engenharia incorporados à main; consulte a [nota da integração](memoria-e-disco.md), o [histórico](../CHANGELOG.md), o [guia de uso](../README.md) e os [limites científicos](validacao.md). A rc1 e seus registros permanecem preservados como etapa anterior.

## Escolha da distribuição — consulta de 03/11/2026

A linha principal do motor é a `main` do repositório `Gene-In`. A base desta revisão é o commit `42fa5177a6c5f11d4ea3a6bf0f842104c6a7a5d7`, cujas verificações de engenharia, integridade, testes de ponta a ponta de software e análise estática ShellCheck passaram na origem. A instalação independente documentada na revisão do motor refere-se apenas ao pacote e ambiente ali ensaiados; não é uma instalação repetida a cada commit.

| Linha examinada | Decisão de engenharia |
|---|---|
| `Gene-In/main` (antes `GENE-IN-2.0.0/main`) | Base da distribuição: reúne painel, memória, instalação, contratos e CI atual. Fixar o commit usado. |
| `gene-in-estabilizado/main` | Histórico de desenvolvimento; a main de 22/10 antecede as correções posteriores da distribuição. |
| Linhas 1.0/1.1 e Alpha | Histórico de maio–julho; não substituem a distribuição atual. |
| Proposta separada histórica de montador em rascunho | Proposta divergente da main em estágio anterior, não integrada em bloco. |
| `genein-builder` e `REA_GENE-IN_Geneious` | Produtos complementares, com escopo próprio; não são versões completas do Gene-In. |

Dessa comparação foram aproveitadas apenas melhorias independentes de identidade e empacotamento: commit nos arquivos gerados por Git, fallback de identificação pelo `RELEASE.json` e tratamento de metadados que não são objetos JSON. O empacotador grava a identidade dentro dos arquivos ZIP/TAR sem alterar a fonte. As demais mudanças das branches não estão implicitamente aprovadas ou incluídas.

O número **2.0.2** identifica o software; `VERSION=2.0.0-alpha.2` identifica o contrato Evidence congelado. Para distinguir revisões, registre o commit de `genein --version`/`SOURCE_COMMIT` e o hash do pacote. A conferência de engenharia não altera o status da validação científica.

## Endereços atuais

| Necessidade | Endereço |
|---|---|
| Código e histórico da fonte | [Repositório](https://github.com/AlexgrothViro/Gene-In) |
| Versões publicadas | [Releases](https://github.com/AlexgrothViro/Gene-In/releases) |
| Propostas de alteração | [Pull requests](https://github.com/AlexgrothViro/Gene-In/pulls) |
| Relatar ou consultar problemas | [Issues](https://github.com/AlexgrothViro/Gene-In/issues) |
| Instalar e usar esta cópia | [Documentação](README.md) |

A atualização 2.0.2 (integração de memória) foi incorporada à linha principal do motor antes da candidata 2.1.0. Um ZIP local, uma release no GitHub e o commit de uma análise continuam estados distintos: cite o commit realmente usado. O Builder permanece separado. Propostas históricas não integram automaticamente a versão atual. Mudanças aproveitadas precisam ser verificadas contra a arquitetura, os contratos e os testes da fonte distribuída. A existência de uma release identifica software e não aprova resultados científicos.

## Repositórios históricos

Os nomes abaixo preservam linhas anteriores do projeto. Esses endereços não estão publicados. Conteúdo antigo, quando existir na cópia local do autor, deve ser lido com sua própria versão, sem substituir os guias e perfis desta entrega.

| Repositório | Contexto histórico |
|---|---|
| `GENE_IN-ALPHA` | Linha Alpha anterior |
| `Gene-in-Alpha-pre-release` | Preparação e congelamento técnico anteriores |
| `Gene-in-Alpha-2` | Desenvolvimento da Alpha.2 |
| `Gene-In-Limitado` | Etapas anteriores de instalação, integridade e hospedeiro |
| `Gene-in-private` | Revisões, empacotamento e lançadores anteriores |
| `Gene-In` (repositório antigo, de junho de 2026; renomeado para liberar o nome) | Linha 1.0 |
| `Gene-In_1.1` | Linha 1.1 |
| `Gene-In_1.0` | Desenvolvimento inicial |

O registro de organização de 06/10 foi associado ao nome anterior `gene-in-estabilizado`. Esse nome não aponta para este repositório. Ele não substitui a identificação e as verificações do pacote 2.0.0.

## Preservação dos registros

A organização histórica de 06/10 produziu espelhos Git e bundles dos nove repositórios antigos, com verificação de integridade, referências e SHA-256, mantidos apenas nos registros privados do autor (não incluídos na distribuição nem disponíveis como download público).

Os inventários internos de testes da preparação de 20/10 também permanecem fora da vitrine pública. A organização da documentação distribuída não altera os commits nem as conclusões das verificações anteriores.

O plano oficial mantido pelo autor continua sendo a referência de andamento das análises. Este índice serve à navegação do software e de suas versões; não é um plano de validação concorrente.
