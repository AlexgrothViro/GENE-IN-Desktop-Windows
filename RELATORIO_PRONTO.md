# Gene-In Desktop — verificação na GENEIN-TEST

Em 10/11/2026, os nove critérios operacionais passaram na GENEIN-TEST. A validação se restringe às amostras e ao painel descritos abaixo.

## Instalador e código

- Desktop 0.1.7; motor 2.0.2.
- Commit congelado do instalador: `9a09c3a05330a394489663df462dc6cbcf06a794`.
- Branch: `fix/windows-ready-20261109` no repositório `AlexgrothViro/GENE-IN-Desktop-Windows`. Nenhuma alteração na main, merge ou release publicada.
- Instalador: `C:\Users\Gene-in\Documents\Codex\2026-11-09\objetivo-deixar-o-gene-in-desktop-2\outputs\Gene-In-Desktop-0.1.7-Windows-x64.exe`.
- Tamanho: 122690060 bytes.
- SHA-256: `b93c7327f3ed72ecf723e7537f30ecb846e5a226cfbec2019f3688a1df87a8b6`.
- SHA-256 de source.tar: `a81d5704b709dae96535934f2fa8a08802930b298bdc64ca0e7791d15166dca3`.
- Recibo original: `CANDIDATO.json`; conteúdo empacotado: `ASSETS.json`. A cópia versionada do recibo está em `docs/desenvolvimento/desktop/readiness-20261110/CANDIDATO.json`. O recibo conserva a classificação de candidato de engenharia usada pelo empacotador. Este relatório documenta os testes na VM.
- A verificação do pacote comparou o código no ASAR com os bytes do commit, fonte, hash, bootstrap externo, ícone e fuses: `evidence/build-9a09.log`.

Todos os caminhos de evidência abaixo são relativos à pasta `outputs` acima. Uma cópia deste relatório também é mantida na raiz do repositório. Commits posteriores de documentação não alteram o código congelado do instalador.

## Critérios solicitados

| # | Critério | Estado | Evidência |
|---|---|---|---|
| 1 | EXE de commit registrado, SHA-256, instala/abre/desinstala | PASSOU | Recibo e build acima; `evidence/uninstall-final.json`, `evidence/reinstall-final.json`, `evidence/runtime-final.json`. Desinstalação e reinstalação com saída 0. Os hashes das entradas, do manifesto do banco e do resultado do lote foram conferidos antes e depois em `evidence/lifecycle-data-before.sha256` e `evidence/lifecycle-data-after.sha256`. |
| 2 | Preparação inicial ou indicação clara de pendência | PASSOU | `evidence/native-ui-preparation-9a09.txt` e `evidence/native-ui-reopened-final.txt`: dependências verificadas, botão Abrir Gene-In habilitado, painel aberto. gcc/git/python3-venv foram instalados no ambiente desta VM durante o reparo; Node foi instalado no WSL para executar todos os testes. Não foi alterado WSL/.wslconfig do PC principal. |
| 3 | Positiva, negativa e inválida pela interface | PASSOU | PhiX174 `NC_001422.1` recuperado na positiva; negativa aleatória de 150 pb com zero candidatos; entrada inválida recusada como FASTQ truncado. `evidence/native-ui-negative-99ec.txt`, `evidence/native-ui-invalid-99ec.txt`, `evidence/ui-runs/SUMMARY.json` e lote final abaixo. Identificação positiva limitada a similaridade quando competição/remapeamento não foram solicitados. |
| 4 | Fragmentos curtos reais e distinção entre não rodar e zero hits | PASSOU | `evidence/short-arm-final/RESULT.json` e artefatos integrais. POS: 48 queries de 20–100 pb, 2708 linhas brutas, 42 candidatos; NOHIT: 3 queries, zero hits, `executed_no_hits`. Execução sem braço curto registra `not_run`, contagens não medidas NA. Estados do suplemento e do braço C de contigs são separados no laudo. |
| 5 | Quatro níveis, empates e não avaliados | PASSOU | Níveis implementados: SINAL_POR_SIMILARIDADE, ATRIBUIDO_A_REFERENCIA, SUPORTADO_POR_READS e CONFIRMADO_EXTERNAMENTE. Testes, `MUDANCAS_CIENTIFICAS.md`, `evidence/real-tool-grades.json`, `evidence/desktop-tests-9a09.log` e `evidence/desktop-tests-9a09-python.log`. UI exibe empate Não avaliado quando não medido. Registro externo exige referência, PCR/sequenciamento, identificador, autor e data; fica separado dos artefatos assinados. Nenhum ensaio externo fictício foi cadastrado nos resultados desta VM. |
| 6 | Versão/commit reais, hash do banco e origem de parâmetros | PASSOU | Laudos individuais e laudo graduado do lote incluem identidade do build, manifesto/índices do banco, parâmetros efetivos e origens. `evidence/batch-final/8387d61e35d947a389884cc3d5b773d1/`, `evidence/LAUDO_LOTE_FINAL_UI.md`, `evidence/runtime-final.json`. Laudos antigos preservam seu commit original; não recebem retroativamente o commit novo. |
| 7 | Lote | PASSOU | Manifesto `samples/VM_UI_BATCH_5B1.tsv`, duas amostras, execução final `8387d61e35d947a389884cc3d5b773d1`; `evidence/native-ui-batch-9a09.txt` e `evidence/batch-final/8387d61e35d947a389884cc3d5b773d1/`. Positiva recupera referência, negativa não recupera candidato. Controle sem RPM medido permanece NOT_EVALUATED/NA. |
| 8 | Interrupção sem corrupção e nova execução | PASSOU | Execução `182c04ca9eb54336b57286db65349969` cancelada pela UI. Reexecução da mesma amostra de 300000 pares `8ecf0604aad641f4af028f29456cc9ce` concluiu com Velvet, SPAdes e metaSPAdes. `evidence/native-ui-cancel-99ec.txt`, `evidence/native-ui-rerun-99ec.txt`, `evidence/cancellation-before.sha256` e `evidence/cancellation-after.sha256` idênticos, `evidence/ui-runs/SUMMARY.json`. Parcial é marcado cancelled, sem conclusão final inventada. |
| 9 | make test e make test-operational | PASSOU | `evidence/checks-9a09/make-test.log`, `evidence/checks-9a09/make-operational.log` e respectivos `.exit`, ambos 0. A suíte de engenharia registrou 647 testes e 322 subtestes em scripts, além de 149 testes na suíte de API, CLI, lote e grafo. Ferramentas reais: fastp, BLAST, Bowtie2/Samtools, UMI-tools, Velvet, SPAdes/metaSPAdes. Testes Windows adicionais: desktop 35/35, dashboard 33/33; desktop Python 45/45. Artefatos completos: `evidence/checks-9a09-artifacts.tar.gz`. |

## Usabilidade exercitada

Foram percorridos preparação, nova análise, escolha de banco/amostra, execução, acompanhamento, cancelamento, reexecução, resultados, arquivos, download e histórico. O caso relatado de abrir um resultado e não conseguir voltar foi reproduzido e corrigido: arquivos de texto têm “Voltar aos resultados”, “Início” e download do original; o menu Navegação oferece Alt+Esquerda/Alt+Direita. Evidências: `evidence/native-artifact-navigation-99ec.txt`, `evidence/native-artifact-return-99ec.txt`, `evidence/native-alt-back.txt` e `evidence/native-ui-navigation-9a09.txt`.

A atualização do acompanhamento conserva a rolagem e não rouba o foco da confirmação de cancelamento. HTML do QC é baixado, com rótulo explícito, em vez de ser executado dentro da origem do painel. O download do laudo graduado foi exercitado pelo diálogo Salvar do Windows sem abandonar a tela de resultados.

O lote passou a apresentar conclusão por amostra, evidência graduada por amostra, laudo conjunto, controles e rastreabilidade. O status técnico deixou de herdar o estado de uma etapa individual que não se aplica ao lote. O histórico abre os resultados correspondentes. O contexto superior acompanha a execução selecionada.

## Mudanças científicas e comparação antes/depois

Documentação completa em `MUDANCAS_CIENTIFICAS.md` e, no repositório, `docs/desenvolvimento/desktop/MUDANCAS_CIENTIFICAS.md`.

| Commit próprio | Motivo e antes/depois nas mesmas amostras |
|---|---|
| `0bea705` | Acrescenta interpretação graduada aos mesmos candidatos. Antes: código bruto DETECTED uniforme; depois: nível condicionado a especificidade, taxonomia, suporte ou registro externo. Candidatos e buscas não mudam. Mesmos três documentos e hashes em `evidence/graded-before-after.json`. |
| `0e6fb54` | Lote com RPM ausente abortava ao converter NA. Depois: amostra NOT_EVALUATED por MISSING_NORMALIZED_READ_SUPPORT, razões e RPM não medidos NA, sem imputar zero. Entradas idênticas, antes/depois em `evidence/batch-controls-comparison/`. Fórmulas de grupos medidos preservadas. |
| `9a09c3a` | Normalização de wrappers NCBI mantendo accession.version. Mesmas reads/FASTA/banco/parâmetros: antes falha de ID, depois remapeamento SUPPORT_AVAILABLE. BLAST bruto idêntico (SHA-256 61e851b8f48948139cb393d6aa8e2d26329d21b1ed5ba3158f4d3dda6d6d8397). Comparação em evidence/ncbi-identity-comparison/; no repositório, docs/desenvolvimento/desktop/ncbi-identity-comparison/comparison.json. |
| `501a63a` | Empate não avaliado aparecia false/Não marcado. Depois: null/Não avaliado. Comparação na mesma positiva `17dc66464e1f4cb59e6a241b5e33b3de`; mesmo candidato e mesmo nível SINAL_POR_SIMILARIDADE. AMBIGUOUS verdadeiro continua marcado. |

As demais mudanças são restauração de arquivos omitidos, identidade/proveniência, integração, apresentação, instalador e testes. O ajuste de proveniência do suplemento curto observa execução e resultados; não muda algoritmo de busca ou limiares. Nenhuma PCR ou sequenciamento foi inferido automaticamente.

## Limitações e o que não foi validado

- O banco de verificação contém PhiX174 NC_001422.1 (5386 pb) e um decoy sintético. Não é um banco completo de vírus. Manifesto SHA-256 `9d14ed92665191ee13ef87be22e303f21b418b517c2ba933024c795ec7cfb658`; FASTA SHA-256 `614e2f4e4433d6feea507a7e86168dd705de3945b98c175765d7974b3f0b3f06`.
- O modo curto permissivo também recuperou 14 candidatos exploratórios nas reads aleatórias de 20–100 pb. São sinais por similaridade potencialmente casual, sem atribuição viral sustentada. O caso NOHIT demonstra execução com zero achados; não demonstra especificidade diagnóstica. É uma limitação científica real e foi preservada, sem ocultar resultados.
- Os testes de interface de positiva/negativa e lote não solicitaram competição/remapeamento; por isso o laudo não promove automaticamente a atribuição ou suporte. Esses braços foram exercitados com ferramentas reais na suíte operacional e na mesma positiva com painel competitivo válido (evidence/supported-9a09/). O candidato principal teve 286 templates únicos e 572 inícios distintos, mas a regra competitiva vigente marcou ambiguidade por diferença de cobertura da query; a graduação permaneceu similaridade. Os quatro níveis e a confirmação externa têm testes específicos.
- O ambiente WSL dispõe de cerca de 3,8 GiB de RAM; amostras metagenômicas complexas e bancos grandes não foram validados nesta VM. A interface informa a limitação de memória.
- O histórico abre os resultados corretamente, mas seu resumo de configuração de lotes ainda usa o texto genérico de configuração não registrada/execução antiga. Os parâmetros completos constam no laudo e na proveniência do lote; esse resumo da tabela não foi integrado.
- A função de análise complementar/filogenia a partir de pastas antigas continua fora do lançamento pela interface; a própria tela informa essa integração pendente. Ela não integra os nove critérios acima. Montagem e análise principal funcionam.
- A confirmação externa é uma declaração registrada pelo usuário; o programa não verifica o ensaio. Em lote, registre a confirmação na análise individual correspondente, não globalmente para todas as amostras.
- A revisão automática recusou a automação por depuração Electron (blocked by policy). A verificação de interface foi realizada pela automação nativa do Windows.

Os percursos dos nove critérios concluíram dentro das condições ensaiadas. Não foi feita afirmação de desempenho clínico, nem validação em amostras clínicas.

## Reprodução e preservação

Código local: `work/genein`. Instalado: `C:\Users\Gene-in\AppData\Local\Programs\Gene-In Desktop\Gene-In Desktop.exe`. Distro da VM: `GeneIn-Desktop-158b3f6e`. Dados: `/home/genein/work`. Ambiente: `/home/genein/runtimes/219ad94688538ab70dd5fc369b741c496219868fbe0de311ab35a970e9fffbe9/env`.

Os testes finais rodaram em clone ext4 `/home/genein/readiness-9a09`, preservando o Git real; o worktree Windows aponta para metadados Git em caminho Windows e não deve ser usado diretamente como checkout Git Linux. `PATH` inclui ambiente Conda e o venv de testes. `GENE_IN_ENV_BIN` e `GENEIN_BUNDLE_DIR` foram definidos para que os testes com ferramentas reais usem o ambiente instalado. Os logs registram as ferramentas e os comandos executados.

`COMMITS.txt` contém a lista completa. `genein-source-history.bundle` preserva o histórico Git para recuperação local. `SHA256SUMS.txt` identifica os principais arquivos da entrega. Candidatos anteriores, bancos, entradas e resultados foram preservados; versões anteriores dos instaladores estão em `candidates/` e em `work/dist-*-verified`. A configuração anterior está em `/home/genein/work/desktop-verification-20261109/config-before.env`.
