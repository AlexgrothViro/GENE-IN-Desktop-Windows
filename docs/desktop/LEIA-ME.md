# Gene-In Desktop — Windows e WSL2

Aplicação desktop em desenvolvimento 0.1.1 sobre Gene-In 2.0.2, base d3aab5742683a80a74c31f4f3d7786b400ec945b. Interface Electron 45.2.3 e motor original Linux. REA/Bancada/Geneious e Builder separado não integram este produto.

## Uso

1. Execute o instalador Windows e escolha a pasta.
2. Abra Gene-In Desktop. Se necessário, clique em **Preparar o Windows**, aceite a solicitação do Windows e reinicie quando solicitado.
3. Clique em **Preparar Gene-In**. O programa baixa Ubuntu Base com checksum fixado, cria sua própria distribuição WSL2 e instala as versões científicas registradas na base. Esta etapa requer internet e espaço para o ambiente, dados e temporários.
4. Clique em **Abrir Gene-In**. O painel abre dentro do programa, com suas opções existentes de análise, bancos, lotes, montagem, comparação e filogenia condicionada aos requisitos.
5. Use **Gene-In → Ambiente e importação** para importar FASTQ grandes por seleção de arquivos, construir Evidence Graph de uma execução já promovida ou abrir a pasta de dados.

Bancos não acompanham o instalador. Prepare ou importe as referências pelos percursos existentes do painel. Falha de requisito continua sendo falha, nunca resultado negativo.

## Dados e processos

A distribuição tem nome GeneIn-Desktop seguido de identificador aleatório, com marcador de propriedade. Não altera a distribuição padrão, .wslconfig ou ambientes existentes. Não usa encerramento global do WSL.

Código: /home/genein/apps/<hash-do-pacote>. Ambiente científico: /home/genein/runtimes/<commit-base>. Dados: /home/genein/work. Os diretórios de dados são montados dentro de cada versão para preservar contratos de caminhos do núcleo. Configuração de usuário e temporários também ficam em work.

O fechamento normal recusa abandonar trabalhos ativos: a janela pode continuar aberta ou ser ocultada, com acesso pela bandeja. A falta de heartbeat exige conferir a identidade do processo Windows antes de cancelar: falha de rede ou suspensão não é presumida como morte do aplicativo. Isso não equivale a retomada de montagem interrompida.

O histórico adicional registra interrupções em work/desktop. Queda abrupta do próprio backend/WSL e recuperação de processos órfãos ainda exigem ensaio específico; não há promessa de checkpoint universal.

## Atualização, reparo e remoção

Instalar uma nova versão do aplicativo preserva seus dados de usuário e a distribuição. A preparação confere o novo pacote antes de adotar a versão e mantém o caminho anterior no recibo. **Rollback automático de schemas ainda não está implementado**; não use esta candidata para migrar uma única cópia de dados insubstituíveis.

Para repetir a preparação, clique em Encerrar painel e em Preparar / reparar Gene-In. A janela oferece cancelamento da preparação e exportação do diagnóstico. Antes de atualizar um ambiente com dados, exporte um backup TAR verificado pelo botão Exportar backup. A desinstalação Windows remove o aplicativo, preservando ambiente/dados; não executa unregister da distribuição.

## Desenvolvimento e pacote

Em desktop/: npm ci, npm test, npm run dist. O instalador NSIS é gerado em desktop/dist/. npm start usa o arquivo preparado por npm run prepare:source.

O arquivo fonte do motor inclui apenas diretórios e arquivos explicitamente enumerados. Não inclui .git, amostras, resultados ou ambientes. Licença original e avisos de terceiros permanecem na árvore. O pacote baixa as ferramentas de suas fontes configuradas; não inclui bancos biológicos.

## Alcance da candidata

Esta é uma candidata de engenharia 0.1.1. A existência do instalador não comprova instalação em Windows sem WSL, compatibilidade universal, todos os percursos científicos, equivalência biológica, recuperação de falhas de sistema ou verificação completa de segurança. Consulte [a resposta à revisão](../desenvolvimento/desktop/REVISAO_0_1_1.md) e [os ensaios da 0.1.0](../desenvolvimento/desktop/RESULTADOS.md).

Pendências: instalação em Windows realmente limpo/reboot, política completa de rollback e backup e ensaio integral de cada percurso acessório. A rota desktop de arquivos estáticos/resultados transmite em blocos; endpoints JSON de relatórios ainda precisam de ensaio de volume. Downloads Ubuntu retomam quando o servidor aceita Range, e a integridade é verificada antes da importação.
