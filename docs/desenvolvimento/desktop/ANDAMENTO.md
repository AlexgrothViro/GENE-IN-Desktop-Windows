# Andamento do Gene-In Desktop

05/11/2026 — autor autorizou implementação direta pelo Codex, seguida de revisão externa pelo Claude e correções. Autorizou usar a pasta da Área de Trabalho e criar novo repositório. Nenhum modelo adicional foi acionado.

Base: Gene-In 2.0.2, commit d3aab5742683a80a74c31f4f3d7786b400ec945b.

## Implementado nesta candidata

- Aplicação Electron com assistente de preparação, janela do painel, menus e exportação de diagnóstico.
- Instalador NSIS Windows x64 e receita de construção em CI.
- Ambiente WSL2 próprio com marcador de propriedade e usuário comum.
- Imagem Ubuntu fixada por SHA-256; ferramentas obtidas pelos locks da base.
- Dados persistentes separados do código e montagens compatíveis com os caminhos existentes.
- Sessão desktop autenticada e controle de Host/origem, renderer isolado e ponte limitada.
- Importação nativa de pares FASTQ, cópia em blocos, hashes, orçamento de espaço e acionamento do validador original.
- Construção de Evidence Graph usando o comando original e diretório de resultados selecionado.
- Fechamento com proteção de trabalhos ativos, heartbeat e diário adicional de interrupções.
- Transmissão de artefatos em blocos, sem carregar o arquivo inteiro na memória.
- Preparação repetível, preservação da versão de código anterior e desinstalação Windows preservando dados.

## Ainda necessário para o produto completo

- Revisão independente e exercício visual integral da candidata.
- Instalação em Windows sem WSL, reinicialização e cenários de bloqueio.
- Verificação de todos os percursos científicos e acessórios da base.
- Testes de volume, cancelamento com descendentes e falhas em cada fronteira.
- Backup e rollback completo de formatos; recuperação após queda abrupta do backend.
- Assinatura do instalador e decisão de distribuição pública, se desejadas.

Não declarar conclusão das 30 tarefas do plano nem equivalência científica com base nesta construção. Os resultados realmente executados estão em RESULTADOS.md.
