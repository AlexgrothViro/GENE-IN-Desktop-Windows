# Gene-In Desktop — Windows e WSL2

**Candidata · ainda não publicada** (`0.2.1`), com motor próprio `2.1.1+desktop.0.2.1`. O instalador final verificável está indisponível. O [guia Começar](../COMECAR.md) descreve o percurso previsto. O Gene-In apoia a análise metagenômica viral. O relatório organiza as sequências candidatas por nível de evidência para revisão humana. Na análise, a recuperação de fragmentos curtos é complementar. Similaridade não identifica a origem nem a espécie. Os resultados apoiam revisão especializada e não constituem diagnóstico clínico. Interface Electron 45.2.3 e motor original Linux. REA/Bancada/Geneious não integram este produto. O Gene-In Builder entra apenas como montador opcional, instalado sob demanda.

Plataforma prevista para esta candidata — Windows 11 x64, build 22000 ou posterior. Windows 10 e ARM não foram validados e estão fora do escopo de suporte atual. Essa restrição é uma decisão técnica registrada, não uma afirmação de incompatibilidade universal do WSL com Windows 10.

## Leitura dos relatórios

O relatório individual identifica a amostra. O relatório de lote reúne os registros por amostra. Ambos requerem revisão humana. O remapeamento e a comparação competitiva (decoy) estão em desenvolvimento. Consulte o [guia de leitura dos resultados](../leitura-dos-resultados.md) e o [contrato de saídas](../contrato-saidas.md).

## Instalação e uso

Este é o único percurso de instalação do Gene-In Desktop: **instalador `.exe` → menu Iniciar → preparar ambiente → abrir Gene-In**. A edição manual, com lançadores `.bat` e uma distribuição Ubuntu criada pelo usuário, não faz parte deste aplicativo e continua no repositório original.

1. Confira o SHA-256 do instalador `Gene-In-Desktop-<versão>-Windows-x64.exe` (`Get-FileHash -Algorithm SHA256` no PowerShell) contra o `SHA256SUMS.txt` da mesma entrega, execute-o e escolha a pasta. O instalador não é assinado (Authenticode): se aparecer **O Windows protegeu o computador**, clique em **Mais informações** e depois em **Executar mesmo assim**, somente com o hash conferido. O passo a passo está no [guia Começar](../COMECAR.md#2-instalar-quando-a-entrega-estiver-disponível).
2. Abra **Gene-In Desktop** pelo menu Iniciar. A tela de ambiente consulta a lista de distribuições do WSL e indica uma ação:

| Estado detectado | O que a tela mostra |
|---|---|
| **WSL disponível**, com ou sem distribuições | **Preparar / reparar Gene-In Desktop**. Cria ou recupera o ambiente próprio do aplicativo. Uma lista vazia também significa WSL disponível. |
| **WSL ausente** | **Habilitar WSL no Windows**. Aceite o pedido de administrador. Se o Windows pedir, reinicie e retome pelo menu Iniciar. |
| **Falha de acesso, serviço ou virtualização** | O erro original do Windows, com **Verificar novamente** e **Salvar diagnóstico**. Nada é alterado. |
| **Desktop já preparado** | **Abrir Gene-In**. O reparo continua nesta mesma tela. |

3. Clique em **Preparar / reparar Gene-In Desktop**. O programa baixa Ubuntu Base com checksum fixado, cria sua própria distribuição WSL2 e instala as versões científicas registradas na base (com espelho oficial no GitHub caso o endereço principal do micromamba esteja indisponível, mantendo o SHA-256 fixado). Esta etapa requer internet e espaço para o ambiente, dados e temporários.
4. Clique em **Abrir Gene-In**. O painel abre dentro do programa, com suas opções existentes de análise, bancos, lotes, montagem, comparação e filogenia condicionada aos requisitos.
5. Em **Nova análise**, os montadores Velvet, SPAdes, metaSPAdes e MULTI já estão prontos. O [montador Gene-In Builder](MONTADOR-BUILDER.md) é opcional e se instala por um botão na tela de ambiente, num ambiente separado que não altera o ambiente científico.
6. Use **Gene-In → Ambiente e importação de arquivos** para importar FASTQ grandes por seleção de arquivos, construir Evidence Graph de uma execução já promovida ou abrir a pasta de dados.

### Se a tela pedir para habilitar o WSL e o WSL já existir

No PowerShell da mesma conta do Windows, rode `wsl --list --verbose`. Se a lista carregar (mesmo vazia), o WSL está disponível: clique em **Verificar novamente**. Se a tela continuar pedindo **Habilitar WSL no Windows**, clique em **Salvar diagnóstico** e envie o arquivo junto com a saída do comando. O diagnóstico registra a resposta original do WSL, o que permite separar um erro de detecção do aplicativo de um problema do Windows.

O ambiente é criado pelo próprio aplicativo: não é preciso instalar uma distribuição Linux nem criar conta ou senha no WSL. Antes da primeira preparação, **Local dos dados…** permite escolher a pasta de um disco local que receberá o disco virtual do ambiente, com ferramentas, amostras, bancos e resultados. Sem escolha, o local é a pasta de dados do aplicativo em %LOCALAPPDATA%. Pastas de rede não são aceitas, e o local não é alterado pelo aplicativo depois que o ambiente existe.

Bancos não acompanham o instalador. No painel, abra **Nova análise → Banco viral**, escolha um perfil disponível ou **Outro vírus — query NCBI**, e clique em **Preparar banco selecionado**. Essa ação baixa referências do NCBI e cria índices locais; exige internet, espaço e tempo. Escolher um banco não o prepara automaticamente: aguarde a conclusão e confira o manifesto local antes de continuar. Esta tela não importa um arquivo FASTA local. Falha de requisito continua sendo falha, nunca resultado negativo.

## Dados e processos

A distribuição tem nome GeneIn-Desktop seguido de identificador aleatório, com marcador de propriedade. Não altera a distribuição padrão, .wslconfig ou ambientes existentes. Não usa encerramento global do WSL.

Código: /home/genein/apps/<hash-do-pacote>. Dependências: /home/genein/runtimes/<hash-dos-locks-base-e-versão-da-receita>. Dados: /home/genein/work. A identidade usa a versão explícita de environment-recipe.json; editar mensagens, usuário ou montagem não exige reinstalação. Alterar dependências ou sua receita exige incrementar essa versão. A adoção deste formato na 0.1.4 cria um novo prefixo uma vez, preservando os anteriores. Os diretórios de dados são montados dentro de cada versão para preservar contratos de caminhos do núcleo. Configuração de usuário e temporários também ficam em work.

O fechamento normal recusa abandonar trabalhos ativos: a janela pode continuar aberta ou ser ocultada, com acesso pela bandeja. A sessão nova mantém um canal de vida privado, não herdado pelos trabalhos; seu fechamento só causa cancelamento após pelo menos 30 segundos sem heartbeat. Perda de heartbeat sozinha não é presumida como morte. O modo legado conserva a confirmação por processo Windows. Isso não equivale a retomada de montagem interrompida.

O histórico adicional registra interrupções em work/desktop. Queda abrupta do próprio backend/WSL e recuperação de processos órfãos ainda exigem ensaio específico; não há promessa de checkpoint universal.

Importações com armazenamento ambíguo são preservadas para revisão. Ao reconhecer o aviso, seus temporários são movidos para data/import-review, acessível por Abrir pasta de dados e resultados; saídas já publicadas não são apagadas. Reconhecer o aviso não confirma integridade nem conclui uma importação interrompida.

O reconhecimento trata cada diretório separadamente e inclui .new-* com conteúdo desconhecido. Se um diretório falhar, os demais continuam e cada movimentação/aviso é registrado. O encerramento do painel tem prazo de 60 segundos para confirmação; ao vencer, o aplicativo avisa e não presume que o ambiente está livre para reparo.

Se faltar permissão ou espaço para recuperar/mover temporários, o painel abre com aviso e os arquivos afetados são preservados. O diagnóstico informa o caminho; corrija a causa antes de reutilizar aquela amostra. Pedidos de reconhecimento/encerramento têm limite de cinco segundos; reconhecer um aviso sem resposta não bloqueia a abertura.

Antes de baixar ou importar qualquer coisa, a preparação mede o espaço livre do disco do ambiente. Ela é recusada abaixo de 4 GB na primeira instalação das dependências (1 GB quando só o código muda) e registra um aviso abaixo de 12 GB. Esses limites são estimativas, não medições do ambiente completo; as análises exigem espaço adicional. Se a medição falhar, a preparação continua e o diagnóstico registra o motivo.

Enquanto houver trabalho ativo, preparação ou backup, o aplicativo pede ao Windows para não suspender o computador. Fechar a tampa, hibernação forçada e falta de energia não são evitados.

Se o ambiente não confirmar o encerramento, o aviso oferece **Voltar** ou **Encerrar mesmo assim**. A segunda opção fecha o aplicativo sem a confirmação: o próprio ambiente deve cancelar os trabalhos em andamento cerca de 30 segundos depois de perder o contato, e os arquivos já gravados são preservados. O aplicativo continua sem encerrar processos à força; confira o diagnóstico na abertura seguinte.

Uma janela de preparação reaberta durante uma importação volta a acompanhar e a permitir o cancelamento dessa importação.

## Atualização, reparo e remoção

O instalador foi projetado para preservar os dados e a distribuição WSL na atualização. A preservação ainda exige aceite em VM Windows com o instalador final da `0.2.1`. A preparação confere o novo pacote antes de adotar a versão e mantém a versão anterior disponível se falhar ou se a rede estiver indisponível. **Rollback automático de schemas ainda não está implementado**. Uma futura mudança de schema exige backup verificado; atualizações comuns do aplicativo sem migração não exigem copiar todos os bancos.

Para repetir a preparação, clique em Encerrar painel e em Preparar / reparar Gene-In Desktop. A janela oferece cancelamento da preparação e exportação do diagnóstico. Exportar backup permite escolher projetos/resultados/configuração/logs ou incluir bancos também. Referências próprias sem outra cópia devem ser incluídas. O destino é validado antes de encerrar o painel. Arquivos referenciados por links são copiados para o TAR; links quebrados ou inacessíveis impedem a exportação. O desinstalador Windows foi projetado para preservar o ambiente e os dados, sem remover a distribuição WSL.

**Liberar espaço** remove somente instalações de dependências que não chegaram ao fim (runtimes/<id>/env.interrupted.*), depois de mostrar o tamanho e pedir confirmação, com o painel encerrado. O tamanho mostrado é um teto: parte dele pode continuar ocupada pelo cache de pacotes, que é mantido. Versões anteriores de código e dependências, amostras, bancos e resultados não são removidos. O arquivo de disco virtual no Windows não diminui automaticamente depois da remoção.

## Desenvolvimento e pacote

Em desktop/: npm ci, npm test, npm run dist. O instalador NSIS é gerado em desktop/dist/ com o recibo CANDIDATO.json, o manifesto ASSETS.json e o arquivo SHA256SUMS.txt para conferência independente do instalador. npm start usa o arquivo preparado por npm run prepare:source.

O arquivo fonte do motor inclui diretórios e arquivos explicitamente enumerados. O `CITATION.cff`, o `CHANGELOG.md` e o `README.en.md` da raiz estão disponíveis na fonte Git, fora do arquivo fonte embutido. Não inclui `.git`, amostras, resultados, ambientes ou registros internos de desenvolvimento. Licença original e avisos de terceiros permanecem na árvore. O pacote baixa as ferramentas de suas fontes configuradas; não inclui bancos biológicos.

## Alcance da candidata

Esta é uma candidata de engenharia 0.2.1 (`Candidata · ainda não publicada`). A existência de código ou empacotamento não comprova instalação em Windows sem WSL, compatibilidade universal, todos os percursos científicos, equivalência biológica, recuperação de falhas de sistema ou verificação completa de segurança. Qualificação científica e testes de instalação são dimensões distintas; os limites originais do Gene-In continuam vigentes. O aceite desta candidata em máquina virtual Windows ainda está pendente.

Pendências: instalação em Windows realmente limpo/reboot, política completa de rollback e backup e ensaio integral de cada percurso acessório. A rota desktop de arquivos estáticos/resultados transmite em blocos; endpoints JSON de relatórios ainda precisam de ensaio de volume. Downloads Ubuntu retomam quando o servidor aceita Range, e a integridade é verificada antes da importação.

Na 0.1.8, o local escolhido para os dados, a checagem de espaço em uma preparação real, a liberação de espaço, o encerramento sem confirmação e o bloqueio de suspensão têm testes unitários e passam pela janela empacotada no CI, mas não foram exercitados em Windows com WSL. Também seguem sem ensaio: rede com proxy institucional, backup para discos FAT32/exFAT e o limite de memória que o Windows atribui ao WSL2, que pode restringir montagens grandes.
