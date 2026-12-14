# Histórico de entregas

## 0.2.1 — candidata ainda não publicada

- **Base atualizada para o Motor 2.1.1 e Builder 1.1.2:** `desktop/BASE.json` aponta para `AlexgrothViro/Gene-In` no commit `bf85952` (Motor `2.1.1`, versão do Desktop `2.1.1+desktop.0.2.1`) e traz o espelho oficial do GitHub para o `micromamba` em `bundle/install_wsl.sh` (mantendo o SHA-256 fixado), com atualização de hash em `desktop/environment-recipe.json`.
- **Gene-In Builder 1.1.2 embutido:** `third_party/genein-builder/` atualizado para `genein-builder-1.1.2` (`80c226c`); adaptador e coletor aceitam `1.1.2` mantendo compatibilidade com `1.1.1`, `1.1.0`, `1.0.2`, `1.0.1`, `1.0.0`, `3.0.0b1` e `0.4.0`.
- **Correções no workflow `Desktop Windows`:** `desktop/scripts/renderer-smoke.cjs` passa a usar `save-diagnostic` (botão atual da interface), e `desktop/linux/install-builder.sh` corrige a captura síncrona de stderr do `micromamba` para exibir a mensagem offline com orientação de internet antes do `grep` no log.

## 0.2.0 — candidata histórica

O instalador final verificável está indisponível. A abertura do executável empacotado no CI da base e a instalação histórica da `0.1.7` em VM são verificações distintas. A `0.2.0` aguarda aceite em VM Windows com o instalador final, em instalação limpa e atualização com preservação de dados.

### Correções do parecer do painel crítico (10/12/2026)

- **Lote com amostra limpa não bloqueia mais o `DETECTED` das outras (F-6, ensaio de lote da Fase A do protocolo de validação, 10/12/2026).** `evaluate_controls.py` exigia medida de suporte de **todas** as linhas do grupo (lote, alvo), inclusive das outras amostras analíticas. Uma amostra limpa não tem medida (`NA`; o zero medido só vale para controle negativo), então bastava uma no lote para todas ficarem `NOT_EVALUATED` (`MISSING_NORMALIZED_READ_SUPPORT`) e no máximo `REVIEW`. Agora a comparação usa a própria amostra e os controles negativos, como a regra documentada diz. Uma possível doadora de index hopping (que compartilha sequência do alvo) sem medida continua retendo a comparação. **Afeta o veredito** de lotes mistos: no ensaio (`LOTE_F3_MISTO`), a amostra positiva passou de `REVIEW`/`NOT_EVALUATED` para `DETECTED`/`CONTROL_NOT_DETECTED`; o lote sem amostra limpa não mudou. A regra (Regra 5) e os limiares não mudaram.
Sem mudança científica; detalhes em `docs/desenvolvimento/desktop/RESULTADOS.md`.

- Análise com o Gene-In Builder e Evidence V2 não para mais na coleta de candidatos: a coleta aceita as mesmas versões do adaptador (1.1.1, 1.1.0, 1.0.2, 1.0.1, 1.0.0, 3.0.0b1), definidas num lugar só. `resumo.json` ausente, corrompido ou incoerente é recusado; os fragmentos restritos só são exigidos quando incluídos.
- Instalar ou atualizar o Gene-In Builder pela tela inicial mostra o andamento e pode ser cancelado; fechar a janela avisa qual operação está em curso. Um Builder antigo aparece como desatualizado, com **Atualizar montador Gene-In Builder…**. A instalação confere ~2 GB livres, usa o cache do ambiente, recusa uma segunda instalação simultânea e explica a falta de internet.
- Importação recusada (cópia, R1/R2 invertidos, FASTQ inválido) mostra uma linha em português, sem traceback. Qualidade fora do ASCII 33–126 é recusada.
- Tempo-limite opcional do SPAdes e do metaSPAdes (`GENEIN_SPADES_TIMEOUT_SECONDS`), desligado por padrão.
- Tela inicial: rótulo único do Builder, um só **Salvar diagnóstico**, **Verificar novamente** em destaque e orientação de `wsl --shutdown` no tempo esgotado do WSL. Painel: saídas parciais após cancelar, sem reexecução para importação e "Gene-In Builder" no lugar de `builder` (também no laudo).
- Builder embutido 1.1.1 (candidata de correção, commit `cf2cfad` da branch da madrugada do Builder; a tag `genein-builder-1.1.1` é decisão do autor): `.FASTQ.GZ` em maiúsculas, máscara com `n` minúsculo e nome repetido, portões antes de gravar, caminho com espaço ou acento avisado cedo, `pyproject.toml` aceito pelo setuptools < 77. Ciência do Builder igual à da 1.1.0. Um Builder 1.1.0 instalado aparece como desatualizado. Rodada 2 do Builder (`141a505`): máscara lê o nome como o minimap2 (NBSP) e avisa máscara vazia; gzip corrompido recusado em português; R1 e R2 com os mesmos registros recusados; linhas em branco no fim aceitas; BOM explicado; caminho recusado nomeia pasta e arquivo; conda em caminho com acento recusado no instalar.sh. Commit final `cf2cfad` (rodada cega): `.gitattributes` com `*.sh text eol=lf` e `INSTALACAO.md` sem BOM, fora da cópia embutida; o código embutido é o mesmo da `141a505`.
- O log da análise com o Gene-In Builder diz **Gene-In Builder**, não `builder`. O laudo de uma análise com `--contigs` dizia **Montador selecionado | velvet** sem o Velvet ter rodado; agora diz **Nenhum (contigs fornecidos)** (o perfil de busca grava `input_mode`), como no Motor.
- `genein --version` sem pacote instalado e identidade de checkout de outro dono, como no Motor. Cabeçalhos `X-Frame-Options`, `base-uri` e `form-action` como no Motor. Guia do SmartScreen. `verify-package` confere o Builder dentro do `source.tar`.

### Regras do motor 2.1.0 e Builder 1.1.0 (revisão de 09/12/2026)

Motor embutido `2.1.0+desktop.0.2.0`. Leva ao Desktop as correções do motor 2.1.0, feitas depois da revisão pré-lançamento de 02/12/2026 (amostra sintética suja e controle negativo). Nenhum dado real novo foi medido.

| Regra | Antes (0.1.8) | Agora (0.2.0) | Motivo |
|---|---|---|---|
| Alvo sem competidor | `NOT_EVALUATED` | `TARGET_SPECIFIC` com a flag informativa `NO_COMPETITOR_HIT_WITH_BACKGROUND`, só quando o banco tem hospedeiro, contaminante, vírus próximo ou vetor rotulado | Um banco com fundo que não alinha é informação; sem fundo, continua `NOT_EVALUATED` e o laudo avisa (`COMPETITION_NOT_TESTED`) |
| Locus | Agrupava contig viral e HSPs curtos de bactéria no mesmo trecho | Classe na chave: elegível (≥ 50 pb), melhor hit não-alvo, curto (< 50 pb); estado pelo trecho de maior cobertura | O controle negativo virava candidato com 86 pb emprestados |
| Veredito | Qualquer candidato → `DETECTED` | Candidato ≥ 20 pb com melhor hit no alvo; a amostra qualifica com ≥ 2 loci elegíveis somando ≥ 150 pb, ou 1 locus `TARGET_SPECIFIC` ≥ 150 pb ou cobertura 1× ≥ 0,2; sem controle negativo aprovado fica `REVIEW` (`CANDIDATES_FOR_REVIEW`) | Negativo com hospedeiro e bactéria saía como `DETECTED` |
| Leitura isolada | Uma leitura não montada bastava | Só leituras sem suporte por remapeamento ficam em `REVIEW` | Index hopping e carry-over |
| Templates | 2 no código do laudo graduado, 3 no perfil | 2 no perfil (`open-analysis` 3.1), lido pelo veredito e pelo laudo graduado (`desktop_graded_evidence_v3`) | Um valor só |
| `CONTROL_NOT_APPLICABLE` | Contava como controle aprovado | Não conta | Não é controle aprovado |

- O laudo e o relatório trazem no topo: uso em pesquisa e triagem, não diagnóstico; competição não testada; leituras não montadas acima do limite.
- Montagem com fallback: o nome do TSV, a linha `Montador:` e o `assembly_method` registram o montador que de fato rodou.
- Documentos e execuções da 0.1.8 continuam legíveis: o documento da revisão anterior é aceito com a identidade do perfil 3.0; o painel mostra a execução antiga como legado e pede para reexecutar.
- Convenções iguais às do motor 2.1.0: sem referência elegível, a cobertura principal é 0 pb com `reference_coverage_status` `NO_ELIGIBLE_REFERENCE` (antes `null`); bitscore a favor do alvo com o competidor cobrindo mais da consulta fica `NOT_EVALUATED` com `SCORE_COVERAGE_CRITERIA_NOT_MET`, e um não-alvo só um pouco à frente é empate (`AMBIGUOUS`), regras que o motor adotou do Desktop. Coordenadas ausentes ficam `null` (não medido) nos dois; o motor também passou a gravar assim.
- Builder embutido 1.1.0 (`0479899`): incorpora PhiX embutido e índice próprio da mitocôndria do hospedeiro, portão de disco antes do download no `catalogo`, `lote`, `tela`, `instalar.sh`, além de manter os portões de memória no `indice`. O adaptador aceita também 1.0.2, 1.0.1, 1.0.0 e 3.0.0b1 já instalados.
- Base pública: `desktop/BASE.json` passa de `8f8891e` (2.0.2) a `c4da44a` (motor 2.1.0 na `main`). A base e o `pyproject.toml` entram na identidade do ambiente: a próxima preparação reinstala o ambiente uma vez.
- Regressões novas em `make e2e`: amostra suja (positiva `REVIEW` com locus `TARGET_SPECIFIC`; negativa `NO_SIGNAL`) e fallback de montador.

## 2026-12-02 — organização da fonte

- O Histórico mostra o recibo individual de cada análise, e o desinstalador avisa que os dados e o ambiente ficam preservados (PR #16).
- Organização, como no motor: removidos arquivos e funções sem uso (`descarte/`, scripts antigos de alinhamento e árvore PTV, `build_viral_db.sh`, `validate_host_index.sh`, `freeze_validation_snapshot.py`, `route_queries.py`, dois roteiros de teste avulsos, `genein_dark.ico` e imports mortos). O ícone do instalador vai para `desktop/genein.ico`; `config.env.example` vai para `config/`; documentos com nomes simples (`hospedeiro.md`, `memoria-e-disco.md`, `contrato-saidas.md`) e registros antigos em `docs/desenvolvimento/historico/` e `docs/desenvolvimento/desktop/historico/`. O guia de uso dizia que a memória não era ajustada; agora descreve o `-m` do SPAdes e do metaSPAdes. Os arquivos que definem a identidade do ambiente (`pyproject.toml`, locks e as fontes da receita) não mudam, então a próxima preparação não reinstala o ambiente.

## 2026-12-01 — coletor de qualquer tamanho na `main`

- As leituras que o montador declara não montadas entram na busca inteiras a partir de 20 pb (até 250.000; acima disso, aviso `UNASSEMBLED_READS_ABOVE_LIMIT` e nenhuma é coletada). A rota curta de 20–100 pb não muda. As leituras da amostra acima de 100 pb continuam fora, agora contadas no balanço da coleta, que vai para o fim do relatório.
- Esse trabalho (PR #9) tinha sido fundido numa branch que já estava na `main` e não tinha chegado a ela. Ao trazê-lo, os fragmentos restritos do Builder ficam fora também pelo manifesto, salvo `GENEIN_BUILDER_INCLUDE_RESTRICTED=1`, e o manifesto do Builder 1.0.1 é aceito.

## 2026-12-01 — itens da execução de ponta a ponta

- O Builder embutido passa a ser o 1.0.1 (`27f6e68`): conferência do índice `.mmi`, interrupção limpa, cgroup, README público. O adaptador ainda aceita 1.0.0 e 3.0.0b1 já instalados.
- SPAdes e metaSPAdes recebem o `--phred-offset` lido das primeiras leituras; com qualidade constante o painel não cai mais no metaSPAdes por "Failed to determine offset".
- `/api/desktop/graded` responde 409 ("conferência em andamento") em vez de 400 enquanto a validação da análise roda.
- README e `docs/validacao.md` explicitam que o teste em VM Windows anterior ocorreu na candidata 0.1.7 e que o pacote 0.2.0 aguarda aceite em VM.

## 2026-12-01 — correções da revisão de QA antes da release

- Mesmas correções aplicadas ao motor público: injeção pelo nome do FASTQ no painel (`make ux`), chave de sessão e conferência de `Host`/`Origin` no painel fora do aplicativo, teto de memória do SPAdes/metaSPAdes, `TMPDIR` dentro da saída, remapeamento sem SAM completo, checagens de espaço, entradas inválidas recusadas antes da saída, SIGHUP, banco protegido durante a análise, `db` interrompido sem resto, cancelamento no início do Evidence, CI fixado por SHA e cabeçalhos SPDX. O servidor do aplicativo continua com a própria sessão.
- Identidade: o motor do Desktop passa a se chamar `2.0.2+desktop.0.1.8`, porque não é o mesmo código do motor público 2.0.2; `desktop/BASE.json` registra a base real (`8f8891e`). Isso muda a identidade do ambiente: a próxima preparação instala o ambiente de novo, uma vez. `CITATION.cff` e `RELEASE.json` são do Desktop; cite a versão e o commit do Desktop.
- Builder: os `fragmentos_restritos` (< 50 pb, especificidade não validada) deixam de entrar nas consultas por padrão, como pede o README do Builder; a proveniência registra quantos ficaram de fora (`BUILDER_RESTRICTED_EXCLUDED`). `GENEIN_BUILDER_INCLUDE_RESTRICTED=1` volta ao comportamento anterior. Um cancelamento do montador Builder remove a pasta temporária. O diagnóstico mostra a versão real do Builder.
- Windows: `wsl.exe` e `powershell.exe` são chamados pelo caminho de `System32`; o workflow do instalador tem `permissions: contents: read`.
- Textos: README com requisitos de memória e disco, origem do instalador e conferência do SHA-256 (o instalador não é assinado); `docs/validacao.md` atualizado para a 0.1.8, com o Builder incluído e sem os campos pendentes; "identificação viral" retirada do guia; links quebrados para os guias Linux apontam para o repositório do motor (`Gene-In`); nome de usuário e de VM retirados dos registros; `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` e `SECURITY.md`.

## 2026-12-01 — documentação para publicação e licença GPL-3.0

- Licença alterada de Gene-In Limited Public Use License v1.0 para **GNU GPL v3.0 ou posterior**. As versões anteriores continuam com a licença em que foram distribuídas.
- README reescrito: um só documento, com o que o aplicativo faz, os níveis de evidência graduada conforme o código, a instalação, a primeira análise e o estado da candidata. O Builder aparece como montador opcional. O espelho em inglês segue a mesma estrutura.
- Documentos internos de revisão do pacote anterior permanecem apenas no histórico privado do Git (fora da distribuição). Código, parâmetros e contrato Evidence não mudam.

## 2026-11-03 — fechamento de engenharia e identidade dos pacotes

- PR #10 incorporado à main: herança das opções do painel, recusa de configurações incompatíveis, conferência de IDs, cobertura restaurada e evidências de instalação/E2E de software. Resultados científicos não são reclassificados.
- Integração selecionada de melhorias de distribuição das candidatas: `git archive` preenche `SOURCE_COMMIT`; o empacotador inclui o mesmo commit em `RELEASE.json` e preserva a fonte original.
- Identificação rejeita marcadores não expandidos e tokens inválidos; metadados JSON não objetos conservam o fallback para a versão em `pyproject.toml`, sem exceção inesperada.
- Índice de repositórios e READMEs atualizados. Software 2.0.2 e contrato Evidence preservados; Builder continua separado.

## 2026-11-02 — painel, opções por execução e caminhos com espaços

- Comparação competitiva/decoy e remapeamento ficam disponíveis como opções independentes, inicialmente desligadas, na análise individual. O painel confere os arquivos e registra as escolhas; o [manual](docs/decoy-e-remapeamento.md) descreve campos e limites.
- Ferramentas do painel reunidas por função, inspeção pendente atualizada automaticamente e comparação distinguindo cobertura não medida de zero medido. Montagem individual preserva formato de entrada e relatório próprio.
- Preparo de índices aceita espaços também no nome do prefixo BLAST, conservando o nome interno dos componentes e um alias para o caminho escolhido. Cache compartilhado permite verificar cada indexador sem reconstrução desnecessária.
- Integração selecionada diretamente da main, sem Builder. Algoritmos, limiares, versão de software 2.0.2 e contrato Evidence permanecem preservados. Os novos testes reais verificam somente criação, inspeção e integridade de índices artificiais; não demonstram validação biológica integral.

## 2026-10-27 — correções de primeira execução (QA)

- O diagnóstico de ambiente não anuncia sucesso quando `blastdbcmd` falha, aborta ou o manifesto JSON é inválido/corrompido; encerra com mensagem PT/EN e código diferente de zero.
- Ctrl+C / SIGINT no wrapper e na CLI encerra a árvore de processos, imprime cancelamento e não trata a execução como concluída. O wrapper conserva o stdin do chamador no filho em background e espera o PID (até 120 s) escrever o recibo `cancelled` antes de um SIGKILL de último recurso.
- FASTQ gzip ou binário ilegível deixa de expor `utf-8 codec can't decode`; a mensagem pede reimportar o arquivo original.
- Documentação alinhada à main (PR #2 memória, PR #3 instalador). O ZIP não inclui banco BLAST nem FASTQ. `SOURCE_COMMIT` continua sendo gravado pelo empacotador para `genein --version` sem `.git`.

## 2026-10-22 — 2.0.2, integração de memória

- Integra o processamento em disco do resgate à distribuição 2.0.1, mantendo suas saídas, identidade, configuração e leitura de metadados de referência.
- Deduplica o BLAST do resgate em SQLite, sem fallback para carregar a tabela inteira em memória. Preserva o filtro em duas passagens e os hashes em fluxo já presentes na 2.0.1; melhora o tratamento de falhas, mantendo ledger/proveniência e o contrato da entrada: raw ausente encerra com erro; arquivo existente vazio produz somente cabeçalhos.
- Exporta a tabela completa e `candidate_summary.tsv` em fluxo; mantém um melhor hit por candidato, ordem/desempate, catálogo FASTA/BLAST, descrições, táxon e validação correspondente do resumo.
- Preserva byte a byte os quatro módulos de disco da b3: `aggregate_hsps.py`, `build_loci.py`, `build_hsp_evidence.py` e `competitive_hits.py`.
- Retira atribuições de configuração sem uso e documenta os globais consumidos pelos helpers, sem mudar a resolução da configuração.
- Mantém autoria/licença, VERSION/contrato Evidence `2.0.0-alpha.2`, parâmetros, perfis, locks e resultados históricos. Builder continua separado.
- A identificação 2.0.2 distingue o pacote da 2.0.1; não anuncia teto universal de RAM, solução geral de disco ou nova avaliação biológica. A integração de memória está na main (PR #2). Verificações e limites em [integração de memória](docs/memoria-e-disco.md).

## 2026-10-20 — 2.0.1, correção de distribuição

- A versão de software passa a 2.0.1. O arquivo `VERSION` e o contrato Evidence permanecem `2.0.0-alpha.2`. Parâmetros, perfis e locks científicos não mudam.
- O gerenciador de banco aceita um FASTA local com nome escolhido, e os padrões podem ir para `GENEIN_WORK_ROOT`.
- O relatório e o painel mostram `CANDIDATOS_PARA_REVISAO`. Os JSON conservam os códigos do contrato.
- Há `candidate_summary.tsv`, com um melhor hit por candidato, além da tabela completa.
- O pacote grava `SOURCE_COMMIT` para leitura sem a pasta `.git`.
- O micromamba do instalador fica em 2.9.0, com hash do tar.bz2.
- Registros internos de reteste ficam em `docs/desenvolvimento/` e fora do pacote.
- O texto de preparação de 20/10 fica em `descarte/` e não entra no pacote.
- Make, os scripts e o painel leem `picornavirus.env` e o banco BLAST na mesma ordem: `GENEIN_CONFIG_FILE`, o diretório de trabalho, `~/.gene-in` e a fonte. Na 2.0.0 essa leitura ficava só na fonte. Um perfil nomeado ignora `DB_QUERY`; só `custom` grava a consulta no manifesto.

## 2026-10-20 — 2.0.0, distribuição final de pesquisa

- Fecha a versão de software 2.0.0 para recuperação de sequências candidatas e triagem humana, preservando integralmente a rc1, seus pacotes, evidências e histórico Git.
- Atualiza os guias em português/inglês, apresentação, exemplos de instalação e citação para a versão 2.0.0. Originais documentais da rc1 preservados com SHA-256 antes das alterações.
- Mantém autoria, licença, contrato Evidence `2.0.0-alpha.2`, recuperação `fragment_recovery_20_100_v1`, revisão `scientific_review_20261005_v1`, parâmetros e conclusões científicas anteriores.
- Distingue as verificações aprovadas da rc1 dos recibos que identificarão os novos pacotes 2.0.0; não anuncia nova validação biológica ou reprodução independente.
- Registros e alcance neste histórico. A entrega é local, sem publicação remota de tag ou release nesta preparação.

## 2026-10-20 — 2.0.0rc1, candidata ao lançamento

- Consolida a base b3 para preparação de uma entrega de pesquisa e triagem humana; Gene-In Builder permanece desenvolvimento separado e fora do pacote desta candidata.
- Reorganiza README em português/inglês, entrada rápida, guias de instalação e uso, índice da documentação e acesso aos registros históricos.
- Documenta utilidades, entradas paired/single/contigs, MULTI, bancos e manifestos, controles, lotes, filtro de hospedeiro, servidor local e interpretação de arquivos/estados.
- Acrescenta `CITATION.cff` e guia de citação com autoria identificada na licença, sem inventar DOI, ORCID ou referência acadêmica.
- Corrige a ajuda do Makefile e a seleção explícita do ambiente nas trilhas de verificação; conserva os padrões científicos do processamento.
- Corrige o estado das trilhas para que falhas realmente executadas permaneçam `FAIL` também em `all-safe`; código 77 identifica teste não executado. Ajusta a leitura de versões BLAST e rejeita texto de ajuda como versão em cache/proveniência.
- Acrescenta preparação de ZIP/tar.gz a partir da fonte rastreada, com recusa de sobrescrita, manifesto de arquivos, hashes dos pacotes e conferência de membros; preserva o wrapper de empacotamento anterior.
- Organiza nomes internos de verificação e retira orientações e registros de desenvolvimento da distribuição; originais preservados separadamente. Parâmetros experimentais preservados, com identificadores de metadados atualizados.
- Preserva contrato Evidence `2.0.0-alpha.2`, recuperação `fragment_recovery_20_100_v1`, revisão `scientific_review_20261005_v1`, parâmetros científicos e resultados anteriores.
- Estado das verificações e do fechamento do pacote neste histórico. A preparação local não implica publicação remota ou nova validação biológica.

## 2026-10-09 — 2.0.0b3, reteste de engenharia

- BLAST curto em blocos com equivalência byte a byte; validação antecipada de controles e banco composto.
- Falhas de memória/sinais, limpeza de temporários, arquivos FASTQ simples, progresso de upload e revalidação de artefatos.
- Parâmetros científicos preservados. Relatório e limites da b3: `docs/desenvolvimento/` no repositório Git, fora do pacote distribuído.

## 2026-10-08 — 2.0.0b2, usabilidade

- Correções individuais de instalação, memória e interface registradas em `docs/desenvolvimento/` no repositório Git, fora do pacote distribuído.

## 2026-10-08 — 2.0.0b1, beta de pesquisa

- Guia de instalação, aplicações, primeira execução, limites, citação e retorno para pesquisadores convidados.
- Inventário das licenças do ambiente e avisos OFL das fontes locais; licença própria preservada.
- Diagnóstico respeita o ambiente explicitamente selecionado, sem usar silenciosamente outra instalação.
- Instalador rejeita plataformas incompatíveis antes de baixar ferramentas e prepara permissões dos scripts extraídos de ZIP.
- Apresentação editorial revisada e comando público `make test-tracks` para as trilhas de testes.
- Contratos e parâmetros científicos preservados. A beta identifica a distribuição; a validação científica adicional permanece pendente.
- Evidências e limites da verificação: `docs/desenvolvimento/` no repositório Git, fora do pacote distribuído.

## 2026-10-06 — entrega funcional organizada

- Integra a recuperação `fragment_recovery_20_100_v1` e as correções `scientific_review_20261005_v1`. O nome de repositório daquela etapa era `gene-in-estabilizado`; esta fonte está em `AlexgrothViro/GENE-IN-2.0.0`.
- Organiza documentação de instalação, bancos, arquitetura, desenvolvimento, resultados e limites científicos, com índice e README em português/inglês.
- Corrige a preparação da suíte para verificar a instalação da árvore atual e evitar downloads de build desnecessários.
- Acrescenta instalação explícita e testes de interface à integração contínua.
- Confere pré-requisitos da instalação nativa e trata falhas HTTP no download do micromamba.
- Retira identificação 1.1 dos lançadores de instalação atuais e documenta fontes dinâmicas para ShellCheck.
- Mantém o contrato Evidence `2.0.0-alpha.2`, parâmetros científicos, sequências históricas e resultados congelados.

## 2026-10-05 — correções científicas implementadas

Disponibilidade de candidatos separada de qualificação; união de bases alinhadas por referência/segmento; competição por query/referência/perfil; atribuição taxonômica com ambiguidade e alcance explícitos. O registro está em `docs/desenvolvimento/` no repositório Git, fora do pacote distribuído.

## 2026-10-02 a 2026-10-03 — recuperação integrada de 20–100 pb

Queries unificadas de contigs, fragmentos montados e reads; preservação de curtos na presença de longos; busca e proveniência; exportação de sequências; integração de MULTI/adaptadores na interface; verificações funcionais com ferramentas reais. O registro histórico está em `docs/desenvolvimento/` no repositório Git, fora do pacote distribuído.

O desenvolvimento anterior permanece no histórico Git e na branch de preservação da versão anterior. Resultados de campanhas anteriores não foram recalculados para esta publicação.
