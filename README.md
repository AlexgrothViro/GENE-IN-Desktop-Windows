# Gene-In Desktop — análise metagenômica viral no Windows

[![Desktop Windows](https://github.com/AlexgrothViro/GENE-IN-Desktop-Windows/actions/workflows/desktop.yml/badge.svg)](https://github.com/AlexgrothViro/GENE-IN-Desktop-Windows/actions)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)

[English](README.en.md) · [Guia do Desktop](docs/desktop/LEIA-ME.md) · [Motor Gene-In](https://github.com/AlexgrothViro/GENE-IN-2.0.0) · [Citação](docs/citacao.md)

## O que é

O Gene-In Desktop é o instalador Windows do [Gene-In](https://github.com/AlexgrothViro/GENE-IN-2.0.0). O Gene-In recupera sequências virais candidatas a partir de leituras de sequenciamento e as organiza para revisão humana. O aplicativo abre pelo menu Iniciar, em janela própria. Por baixo, o motor Gene-In 2.0.2 roda numa distribuição WSL2 criada e administrada pelo próprio aplicativo. Ubuntu, Debian e outros ambientes WSL que já existam no computador não são alterados.

Resumo do fluxo: controle de qualidade (fastp) → filtro opcional do hospedeiro (Bowtie2) → montagem (Velvet, SPAdes, metaSPAdes, MULTI ou o montador opcional Gene-In Builder) → fragmentos de 20–100 pb e resgate de leituras → BLAST contra o banco escolhido → relatório de evidência. Cada etapa está explicada em [Como funciona](https://github.com/AlexgrothViro/GENE-IN-2.0.0#how-it-works). A recuperação de fragmentos de **20–100 pb** é complementar à montagem.

O Desktop acrescenta ao motor uma **evidência graduada** por candidato, em quatro níveis:

| Nível | O que foi observado |
|---|---|
| `SINAL_POR_SIMILARIDADE` | Há alinhamento a uma referência do banco. No modo curto, isso também acontece por acaso: amostras sem o alvo produziram centenas de sinais neste nível |
| `ATRIBUIDO_A_REFERENCIA` | No painel competitivo rotulado, a referência do alvo foi a preferida, sem empate |
| `SUPORTADO_POR_READS` | Além do anterior, o remapeamento achou pelo menos 2 templates e 2 inícios distintos no locus (convenção interna, não limiar de presença) |
| `CONFIRMACAO_EXTERNA_REGISTRADA` | O usuário registrou um ensaio externo (PCR ou sequenciamento). O Gene-In não verifica esse ensaio |

Sem painel competitivo e remapeamento, os candidatos ficam no primeiro nível. Similaridade, sozinha, não confirma origem, espécie ou diagnóstico clínico.

## Instalação

Requisitos: Windows 11 x64 (build 22000 ou posterior), internet na primeira preparação e espaço livre num disco local.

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

Esta é a **candidata de engenharia 0.1.8**. O instalador é gerado e testado no CI. A instalação e as análises positiva, negativa e em lote foram testadas numa VM Windows com WSL2. **Ainda faltam:** o aceite em Windows realmente limpo (sem WSL), a rede com proxy institucional e o ensaio completo de cada percurso acessório. Os limites científicos são os mesmos do motor: até agora só há testes em dados sintéticos, e sensibilidade e especificidade em amostras reais ainda não foram medidas ([validação](docs/validacao.md)).

O registro técnico está em [docs/desenvolvimento/desktop/](docs/desenvolvimento/desktop/RESULTADOS.md).

## Documentação

| Para | Documento |
|---|---|
| Dados, atualização, reparo, backup e problemas | [Guia do Desktop](docs/desktop/LEIA-ME.md) |
| Montador opcional Gene-In Builder | [Montador Builder](docs/desktop/MONTADOR-BUILDER.md) |
| Bancos, entradas e interpretação | [Uso e bancos](docs/uso-e-bancos.md) |
| Instalação manual, Linux e linha de comando | [Repositório do motor](https://github.com/AlexgrothViro/GENE-IN-2.0.0) |
| Gerar o instalador (`npm ci`, `npm test`, `npm run dist` em `desktop/`) | [Guia do Desktop](docs/desktop/LEIA-ME.md#desenvolvimento-e-pacote) |

## Citação e licença

Cite o Gene-In como indicado em [docs/citacao.md](docs/citacao.md), com a versão do Desktop, o commit do motor, os bancos e os parâmetros.

Copyright © 2026 Alexsander Groth. Distribuído sob a [GNU General Public License v3.0 ou posterior](LICENSE). Componentes de terceiros, incluindo o Gene-In Builder (MIT), mantêm suas licenças; veja [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
