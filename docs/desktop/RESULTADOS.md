# Verificações da candidata desktop — 05/11/2026

## Executado

- Base GitHub reconferida: d3aab5742683a80a74c31f4f3d7786b400ec945b.
- Construção do aplicativo Windows e instalador NSIS x64, sem assinatura de código.
- Quatro testes Node de política: endereço backend, credencial, origem e conversão de caminhos com espaços/acentos.
- Testes HTTP Python: credencial ausente recusada, sessão válida aceita, origem/Host/site alheios recusados; transmissão de arquivo artificial preserva bytes e nome Unicode.
- Verificação de sintaxe dos scripts Bash e módulos JavaScript desktop.
- Instalação real em nova distribuição WSL2 dedicada, criada a partir de Ubuntu Base 24.04.3 com SHA-256 fixado. Preparação das dependências pelos locks originais, pip check aprovado.
- Início do backend com o Python do novo ambiente; painel, health, preflight, histórico e configuração de ambiente responderam HTTP 200 autenticado. Pedidos sem sessão e com origem alheia retornaram 403. Encerramento autenticado sem trabalhos aprovado.
- Auditoria npm de dependências de produção: zero vulnerabilidades reportadas naquele comando. Não equivale a auditoria completa do Electron, do sistema Linux ou das dependências de construção.

Não foram usadas sequências biológicas nesses ensaios nem executada análise científica. Fonte científica em src/, scripts/, config/ e locks permanece sem alterações em relação à base. O adaptador desktop fica inteiramente em desktop/.

## Limites da evidência

O Windows deste computador já tinha WSL2 e outras distribuições. Uma distribuição nova com dependências novas não comprova habilitação de WSL num Windows limpo. Não foram ensaiados reinicialização, elevação negada, bloqueio institucional, instalação manual do NSIS em máquina vazia, uso visual integral ou compatibilidade universal.

Não foram conferidos integralmente análise, lote, filogenia, construção de bancos/índices, importação real de FASTQ grande, exportação de relatórios volumosos, cancelamento com descendentes reais e equivalência científica. Os testes existentes da base são evidência histórica, não reexecutada integralmente nesta entrega.

## Próximos aceites

1. Revisão independente da candidata pelo Claude, concentrada em desktop/, instalação, sessão, caminhos, processos e dados.
2. Exercício visual do instalador e aplicativo; máquinas com Windows sem WSL e com WSL existente.
3. Ensaios artificiais de importação/volume, cancelamento e falhas; preservar todos os dados anteriores.
4. Percursos integrais e comparação com a base segundo critérios definidos antes dos ensaios.
5. Implementar/validar backup, rollback de formatos e recuperação após queda abrupta do backend antes de anunciar distribuição estável.

Estado: candidata de engenharia; instalação universal e todos os aceites do produto completo ainda não aprovados.
