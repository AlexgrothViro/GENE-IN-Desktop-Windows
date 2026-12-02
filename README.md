# Gene-In Desktop — análise metagenômica viral no Windows

[![Desktop Windows](https://github.com/AlexgrothViro/GENE-IN-Desktop-Windows/actions/workflows/desktop.yml/badge.svg)](https://github.com/AlexgrothViro/GENE-IN-Desktop-Windows/actions)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/License-GPL--3.0--or--later-blue.svg)](LICENSE)

[English](README.en.md) · [Guia do Desktop](docs/desktop/LEIA-ME.md) · [Motor Gene-In](https://github.com/AlexgrothViro/Gene-In) · [Citação](docs/citacao.md)

## O que é

O Gene-In Desktop é o instalador Windows do [Gene-In](https://github.com/AlexgrothViro/Gene-In). O Gene-In recupera sequências virais candidatas a partir de leituras de sequenciamento e as organiza para revisão humana. O aplicativo abre pelo menu Iniciar, em janela própria. Por baixo, o motor do Gene-In roda numa distribuição WSL2 criada e administrada pelo próprio aplicativo. Esse motor é um build próprio, **2.1.0+desktop.0.2.0**: segue as regras de evidência do motor público 2.1.0 e acrescenta as funções abaixo, por isso não é o mesmo código do repositório do motor. Ubuntu, Debian e outros ambientes WSL que já existam no computador não são alterados.

Resumo do fluxo: controle de qualidade (fastp) → filtro opcional do hospedeiro (Bowtie2) → montagem (Velvet, SPAdes, metaSPAdes, MULTI ou o montador opcional Gene-In Builder) → fragmentos de 20–100 pb e resgate de leituras → BLAST contra o banco escolhido → relatório de evidência. Cada etapa está explicada em [Como funciona](https://github.com/AlexgrothViro/Gene-In#how-it-works). A recuperação de fragmentos de **20–100 pb** é complementar à montagem.

O Desktop acrescenta ao motor uma **evidência graduada** por candidato, em quatro níveis:

| Nível | O que foi observado |
|---|---|
| `SINAL_POR_SIMILARIDADE` | Há alinhamento a uma referência do banco. No modo curto, isso também acontece por acaso: amostras sem o alvo produziram centenas de sinais neste nível |
| `ATRIBUIDO_A_REFERENCIA` | No painel competitivo rotulado, a referência do alvo foi a preferida, sem empate |
| `SUPORTADO_POR_READS` | Além do anterior, o remapeamento achou pelo menos 2 templates e 2 inícios distintos no locus (valores do perfil ativo, `support`; convenção interna, não limiar de presença) |
| `CONFIRMACAO_EXTERNA_REGISTRADA` | O usuário registrou um ensaio externo (PCR ou sequenciamento). O Gene-In não verifica esse ensaio |

Sem painel competitivo e remapeamento, os candidatos ficam no primeiro nível. Similaridade, sozinha, não confirma origem, espécie ou diagnóstico clínico.

No nível da amostra, uma análise avulsa (sem controle negativo aprovado no lote) com candidatos fica **para revisão** (`CANDIDATES_FOR_REVIEW`). Um candidato é um locus de pelo menos 20 pb cujo melhor alinhamento é do alvo. Melhor alinhamento de hospedeiro ou contaminante fica num bloco exploratório, fora do resultado. Mudanças da 0.2.0 no [histórico](CHANGELOG.md).

## Instalação

Requisitos:

- Windows 11 x64 (build 22000 ou posterior) e internet na primeira preparação.
- **Disco:** a preparação recusa menos de 4 GB livres e avisa abaixo de 12 GB; bancos e análises precisam de espaço extra (para uma amostra de 300.000 pares de leituras, deixe cerca de 45 GB livres).
- **Memória:** o WSL2 recebe por padrão metade da RAM do Windows, e a montagem precisa de pelo menos 2 GiB livres dentro dele. Sugerimos 16 GB de RAM no computador (8 GB funciona para amostras pequenas). Para mudar o limite do WSL, use `memory=` no arquivo `%UserProfile%\.wslconfig`; o aplicativo não altera esse arquivo.

**Onde obter o instalador.** Ainda não há instalador publicado. Enquanto a candidata 0.2.0 não for aceita, ele é gerado pelo workflow **Desktop Windows** do GitHub Actions deste repositório (artefato `Gene-In-Desktop-Windows-candidate`, guardado por 3 dias, com `SHA256SUMS.txt`). O instalador **não é assinado** (Authenticode): o Windows pode avisar "editor desconhecido". Antes de executar, confira o hash no PowerShell e compare com o `SHA256SUMS.txt` do mesmo artefato ou release:

```powershell
Get-FileHash -Algorithm SHA256 .\Gene-In-Desktop-0.2.0-Windows-x64.exe
```

1. Execute o instalador `Gene-In-Desktop-<versão>-Windows-x64.exe`.
2. Abra **Gene-In Desktop** pelo menu Iniciar e siga a ação que a tela de ambiente indicar:

| Estado detectado | Ação na tela |
|---|---|
| WSL disponível, com ou sem distribuições | **Preparar / reparar Gene-In Desktop** cria ou recupera o ambiente do aplicativo |
| WSL ausente | **Habilitar WSL no Windows**. Se o Windows pedir, reinicie e abra o aplicativo de novo |
| Falha de acesso, serviço ou virtualização | Mostra o erro original, com **Verificar novamente** e **Salvar diagnóstico** |
| Ambiente já preparado | **Abrir Gene-In** |

3. Clique em **Abrir Gene-In**. O painel abre dentro do aplicativo.

## Primeira análise

1. **Banco.** O instalador não traz bancos. Em **Nova análise → Banco viral**, escolha um perfil ou **Outro vírus — query NCBI** e clique em **Preparar banco selecionado**. As referências são baixadas do NCBI.
2. **Amostra.** Escolha os FASTQ da mesma amostra. Arquivos grandes podem ser importados em **Gene-In → Ambiente e importação**.
3. **Configuração.** Escolha o montador. Em **Verificações adicionais**, ligue o painel competitivo (decoy) e o remapeamento quando tiver os arquivos ([manual](docs/decoy-e-remapeamento.md)).
4. **Resultado.** Confira estado, avisos, nível de evidência e suporte, e exporte as sequências e a proveniência.

As saídas são as mesmas do motor: `candidate_sequences.fa`, `candidate_summary.tsv`, `evidence_report.md` e os demais arquivos ([leitura dos arquivos](docs/uso-e-bancos.md#resultados-e-interpretação)).

## Estado desta versão

Esta é a **candidata de engenharia 0.2.0**. O instalador é gerado e conferido no CI (a cada commit; o artefato sai por *Actions → Desktop Windows → Run workflow*). A instalação e as análises positiva, negativa e em lote foram testadas numa VM Windows com WSL2 na **candidata 0.1.7** (commit `09ae582`); **este código ainda não foi instalado num Windows** (roteiro em [docs/desenvolvimento/desktop/ROTEIRO_TESTE_WINDOWS.md](docs/desenvolvimento/desktop/ROTEIRO_TESTE_WINDOWS.md)). No Linux, o motor e o servidor do aplicativo foram conferidos de ponta a ponta em 01/12/2026. **Ainda faltam:** o teste deste instalador e o aceite em Windows realmente limpo (sem WSL), a rede com proxy institucional e o ensaio completo de cada percurso acessório. Os limites científicos são os mesmos do motor: até agora só há testes em dados sintéticos, e sensibilidade e especificidade em amostras reais ainda não foram medidas ([validação](docs/validacao.md)).

O registro técnico está em [docs/desenvolvimento/desktop/](docs/desenvolvimento/desktop/RESULTADOS.md).

## Documentação

| Para | Documento |
|---|---|
| Dados, atualização, reparo, backup e problemas | [Guia do Desktop](docs/desktop/LEIA-ME.md) |
| Montador opcional Gene-In Builder | [Montador Builder](docs/desktop/MONTADOR-BUILDER.md) |
| Bancos, entradas e interpretação | [Uso e bancos](docs/uso-e-bancos.md) |
| Instalação manual, Linux e linha de comando | [Repositório do motor](https://github.com/AlexgrothViro/Gene-In) |
| Gerar o instalador (`npm ci`, `npm test`, `npm run dist` em `desktop/`) | [Guia do Desktop](docs/desktop/LEIA-ME.md#desenvolvimento-e-pacote) |

## Citação e licença

Cite o Gene-In Desktop com a **versão do Desktop e o commit deste repositório** (o laudo traz os dois em `build_identity`), os bancos e os parâmetros; veja [CITATION.cff](CITATION.cff) e [docs/citacao.md](docs/citacao.md). O commit do motor público não identifica uma análise feita no Desktop.

Copyright © 2026 Alexsander Groth. Distribuído sob a [GNU General Public License v3.0 ou posterior](LICENSE). Componentes de terceiros, incluindo o Gene-In Builder (MIT), mantêm suas licenças; veja [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
