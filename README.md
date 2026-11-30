# Gene-In Desktop para Windows — candidata 0.1.8

O **Gene-In Desktop é instalado no Windows e abre pelo menu Iniciar**, com janela própria. O WSL2 roda o motor Gene-In 2.0.2 por baixo. O aplicativo cria e administra uma distribuição WSL própria; Ubuntu, Debian e outros ambientes WSL já existentes no computador são preservados. Código científico preservado na base d3aab5742683a80a74c31f4f3d7786b400ec945b.

## Instalação

Requisitos: Windows 11 x64 (build 22000 ou posterior), internet na primeira preparação e espaço livre em disco local.

1. Execute o instalador `Gene-In-Desktop-<versão>-Windows-x64.exe` e escolha a pasta.
2. Abra **Gene-In Desktop** pelo menu Iniciar.
3. Siga a ação indicada na tela de ambiente:

| Estado detectado | Ação na tela |
|---|---|
| WSL disponível, com ou sem distribuições | **Preparar / reparar Gene-In Desktop** cria ou recupera o ambiente próprio do aplicativo. |
| WSL ausente | **Habilitar WSL no Windows**. Se o Windows pedir, reinicie e abra o Gene-In Desktop de novo pelo menu Iniciar. |
| Falha de acesso, serviço ou virtualização | A tela mostra o erro original e oferece **Verificar novamente** e **Salvar diagnóstico**. |
| Ambiente já preparado | **Abrir Gene-In**. O reparo continua disponível na tela de ambiente. |

4. Clique em **Abrir Gene-In**. O painel abre dentro do aplicativo.

O [guia do Gene-In Desktop](docs/desktop/LEIA-ME.md) detalha dados, atualização, reparo, backup e solução de problemas. O [andamento](docs/desenvolvimento/desktop/ANDAMENTO.md) e as [verificações e pendências](docs/desenvolvimento/desktop/RESULTADOS.md) registram o estado da candidata. A receita do instalador fica em `desktop/`; a ação **Desktop Windows** gera o instalador NSIS x64. A versão é de engenharia, com aceites em Windows limpo e percursos completos ainda pendentes.

Este repositório contém somente o aplicativo Windows, o instalador, os testes, a documentação e os componentes do motor usados pelo Desktop. A edição manual (lançadores `.bat`, instalação em uma distribuição Ubuntu criada pelo usuário, instalação em Linux e linha de comando) continua no [repositório original](https://github.com/AlexgrothViro/GENE-IN-2.0.0).

# Gene-In — análise metagenômica viral

[English](README.en.md) · [Instalação](docs/desktop/LEIA-ME.md) · [Uso e bancos](docs/uso-e-bancos.md) · [Documentação](docs/README.md) · [Citação](docs/citacao.md)

O Gene-In apoia a detecção e identificação viral por metagenômica, organizando sequências candidatas para revisão humana. O percurso principal combina controle de qualidade, montagem, comparação com referências e relatório de evidência graduada; a recuperação de fragmentos de **20–100 pb** é complementar. O programa é geral: o hospedeiro e o banco de referência são escolhas de quem analisa. Suíno e picornavírus são apenas o caso-modelo usado na validação, não um limite do programa. O resultado depende das entradas, dos adaptadores e das referências; similaridade, sozinha, não confirma origem, espécie ou diagnóstico clínico.

**2.0.2 — integração de memória sobre a distribuição 2.0.1, na main desde o PR #2 (`572a827`); o instalador (PR #3) também já está na main.** O contrato Evidence continua `2.0.0-alpha.2`, com recuperação `fragment_recovery_20_100_v1` e revisão `scientific_review_20261005_v1`. A [nota da integração](docs/integracao-memoria-22out.md) explica o processamento em disco, as saídas preservadas e o alcance das verificações. Parâmetros, perfis e locks científicos permanecem os mesmos.

**Atualização de engenharia de 03/11/2026:** a main também incorpora o painel e os caminhos com espaços do [PR #9](https://github.com/AlexgrothViro/GENE-IN-2.0.0/pull/9) e o fechamento de configuração, testes e instalação do [PR #10](https://github.com/AlexgrothViro/GENE-IN-2.0.0/pull/10). A versão de software continua **2.0.2**; identifique a revisão pelo commit, pois há várias revisões com esse número. Os testes de software e a instalação têm evidências próprias; o estudo científico continua separado.

O motor vem do [repositório original](https://github.com/AlexgrothViro/GENE-IN-2.0.0), onde ficam suas entregas em [Releases](https://github.com/AlexgrothViro/GENE-IN-2.0.0/releases). O [índice de repositórios e histórico](docs/repositorios-e-historico.md) explica a escolha da distribuição e guarda os nomes anteriores.

## Uso no painel

O instalador não inclui banco BLAST nem FASTQ de exemplo: prepare um banco e forneça as leituras (veja [uso e bancos](docs/uso-e-bancos.md)). O painel roda localmente dentro do ambiente do aplicativo.

1. Em **Nova análise → Banco viral**, escolha o perfil e use **Preparar banco selecionado**, ou selecione um banco já preparado.
2. Escolha os FASTQ da mesma amostra e o montador. FASTQ grandes podem ser importados em **Gene-In → Ambiente e importação**. **MULTI** reúne Velvet, SPAdes e metaSPAdes; preserva também sequências encontradas por apenas um deles.
3. Informe os adaptadores reais da biblioteca quando houver read-through. Configure o filtro de hospedeiro somente com um índice correspondente e identidade documentada.
4. Confira o estado técnico, os avisos, o suporte e as referências antes de interpretar os candidatos. Exporte as sequências e a proveniência.

O resgate usa SQLite para deduplicar o BLAST em disco, e exportação e validação do resumo são feitas em fluxo. O filtro preserva as duas passagens e os hashes em fluxo que já existiam na 2.0.1, com melhorias no tratamento de falhas e o mesmo contrato: raw ausente é erro; arquivo existente vazio produz somente cabeçalhos. O programa preserva a tabela completa e um melhor hit por candidato, com descrições, táxon e proveniência. Essas mudanças não impõem um teto universal de RAM nem resolvem todo custo de disco. O Gene-In Builder continua separado.

Para dados no porte de 300.000 pares e cerca de 30 milhões de HSPs, o diagnóstico usa **45 GB livres** como aviso de espaço. RAM, tempo e disco variam com biblioteca, banco e montador; consulte [recursos e limites](docs/uso-e-bancos.md#recursos-e-limites).

Em bibliotecas com moléculas menores que a leitura, a detecção automática de adaptador pode falhar. Quando conhecidos, informe os adaptadores reais nos ajustes de qualidade da interface. Não há um adaptador universal.

## O que o programa entrega

O Evidence integra contigs, fragmentos montados e reads curtos após QC/filtro; reads maiores resgatados dependem da seleção do resgate. Ausência de montagem útil não impede a consulta dos reads curtos preservados.

| Artefato | Utilidade |
|---|---|
| `candidate_sequences.fa` | Sequências candidatas alinhadas, para revisão e análises posteriores |
| `candidate_sequences.tsv` | Tabela completa: uma linha por alinhamento (query, referência e tarefa) |
| `candidate_summary.tsv` | Uma linha por candidato. O melhor hit é o maior bitscore; `min_evalue` guarda também o menor e-value. Táxon e descrição vêm do rótulo ou do título da referência |
| `candidate_queries.json` | Proveniência e hashes das queries, incluindo as sem candidato alinhado |
| Relatórios Evidence | Estado da execução, suporte, competição, referências e avisos |
| `execution.json` | Recibo técnico da execução |

Confira também a configuração resolvida, os logs e o manifesto do banco. No painel, use os downloads da execução e preserve toda a pasta de saída. A tabela de [resultados e interpretação](docs/uso-e-bancos.md#resultados-e-interpretação) explica os estados e as unidades.

**Comprimento do read, comprimento da sequência emitida e comprimento do HSP são medidas distintas.** Repetições da mesma sequência não demonstram moléculas independentes. Cobertura é a união de posições alinhadas por referência/segmento, sem somar referências distintas como um único genoma.

O rótulo exibido no relatório e no painel é `CANDIDATOS_PARA_REVISAO` quando há sequências candidatas, e `SEM_CANDIDATOS_PARA_REVISAO` quando não há. Os arquivos JSON conservam os códigos contratuais `EVIDENCE_RECOVERED` e `DETECTED` (ou `NO_EVIDENCE_RECOVERED` e `NO_SIGNAL`). Essa compatibilidade está na tabela de [resultados](docs/uso-e-bancos.md#resultados-e-interpretação). A qualificação científica permanece `NOT_EVALUATED`. A preferência taxonômica se restringe aos hits rotulados reportados no painel. Empates, competição ausente e suporte não demonstrado precisam permanecer explícitos.

## Alcance, licença e registros

Verificações funcionais sintéticas demonstram caminhos do programa; não estimam sensibilidade clínica, precisão em amostras reais nem recuperação de todo fragmento. A campanha histórica de 27 bibliotecas pertence a outra configuração e conserva **G0.8 reprovado**. Veja [validação científica](docs/validacao.md).

A [Gene-In Limited Public Use License v1.0](LICENSE) permite avaliação acadêmica, ensino e pesquisa não comercial. Redistribuição, modificação e os demais usos restritos dependem de autorização prévia por escrito do titular. Componentes de terceiros mantêm suas [licenças próprias](THIRD_PARTY_NOTICES.md). Consulte [como citar](docs/citacao.md) e registre versão, bancos e parâmetros.

O [índice da documentação](docs/README.md) reúne o guia do Desktop, utilidades, solução de problemas e desenvolvimento. O [CHANGELOG](CHANGELOG.md) preserva as entregas. Dados, bancos, ambientes e resultados ficam separados do código versionado.

## Como o Gene-In confere se o sinal é do alvo

Na etapa Amostra, importe os FASTQ pareados R1 e R2. Em Configuração, abra Verificações adicionais e ative as opções desejadas para a execução.

- **Painel competitivo (decoy)** compara as sequências recuperadas com o alvo e com referências alternativas. Escolha o manifesto .db-manifest.json de um banco BLAST preparado e o TSV de rótulos que identifica as referências do alvo e as competidoras. Mantenha os componentes do banco junto ao manifesto.
- **Remapeamento** alinha novamente as leituras da amostra para medir o suporte e a cobertura. Escolha o FASTA de referência e um componente .bt2 ou .bt2l do índice Bowtie2 construído com esse FASTA. Mantenha os demais componentes do índice na mesma pasta.

Clique em Conferir arquivos opcionais e confira a seleção na etapa Revisão. No laudo, consulte a preferência no painel, o suporte por leituras e a cobertura do locus. A interpretação depende das referências e dos controles disponíveis.
