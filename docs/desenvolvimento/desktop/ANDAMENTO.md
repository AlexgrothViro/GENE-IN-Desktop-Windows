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

## Correções posteriores às revisões — candidata 0.1.2

As revisões independentes da 0.1.0 e 0.1.1 foram recebidas e levaram a correções no adaptador. Na 0.1.2: propriedade da home após useradd, listagem WSL sem distribuições, vida da sessão por stdin, recuperação transacional de importações, reconhecimento de interrupções, registro gravado só quando muda e ambientes reutilizados por identidade dos locks/base. Bancos passam a ser opcionais no backup; a preparação Windows trata retomada e não grava RunOnce se a elevação falhar.

Foram aprovados 13 testes Node, 17 Python, ShellCheck, três testes de documentação, importação artificial de 544 MB e preparação/abertura/reinício/EOF em uma distribuição WSL nova. O primeiro ensaio revelou uma falha de encerramento Python, corrigida e repetida em outra distribuição nova; ambos os logs estão preservados. Ver RESULTADOS.md e REVISAO_0_1_2.md para alcance, evidências e pendências.

Revisão externa não equivale a teste instalado. Continuam pendentes os aceites de Windows limpo, interface instalada, suspensão, redes/armazenamentos especiais, restauração/rollback e percursos científicos integrais. Nenhum algoritmo ou limiar científico foi alterado.

## Revisão da 0.1.2 e candidata 0.1.3

Corrigidos os achados de canal stdin herdado, EOF sem corroboração, reconhecimento de avisos no backend legado, durabilidade e corrida de importações, avisos legados repetidos, identidade sem receita e backup contendo apenas links. O teste Electron revelou falha real de carregamento file://; a preparação passou a usar protocolo próprio sem relaxar os fuses. A resposta detalhada está em REVISAO_0_1_3.md e os resultados atuais em RESULTADOS.md.

## Revisão da 0.1.3 e candidata 0.1.4

Prazo curto nos controles de sessão, falhas de recuperação/ack convertidas em avisos, cleanup do parcial próprio de backup, receita com versão explícita, normalização da listagem asar e recuperação segura de .new-* órfãos. Ver REVISAO_0_1_4.md e RESULTADOS.md para evidências e limites. O aceite completo do produto e a equivalência científica continuam pendentes.

## Correções restantes da revisão da 0.1.4 — candidata 0.1.5

Autor pediu tratar também as melhorias menores: reconhecimento por estágio com recibos preservados, mensuração real no verificador de recuperação, revisão de .new-* com conteúdo, guarda de hashes da receita, testes de falha do backup Windows, remoção do destino próprio com checksum divergente e prazo finito de encerramento. Detalhes em REVISAO_0_1_5.md. A receita científica não mudou; version permanece 1. Aceites operacionais e científicos continuam separados das correções.

## Candidata 0.1.7

Revisão parcial integrada a partir do PR #4: registro persistente do processo principal, verificação de dependências antes de liberar análises, diagnóstico de virtualização indisponível, seleção de arquivos opcionais pelo painel e receita de ambiente na versão 2. Reinstalação pelo NSIS e abertura após reinício foram registradas em RESULTADOS.md. Não há registro de uma 0.1.6. As mudanças de regra competitiva, resgate e remapeamento do PR #3 ficaram fora.

## Análise de lançamento e candidata 0.1.8 — 16/11/2026

O autor pediu uma análise do repositório voltada ao lançamento e, em seguida, a correção dos achados e o envio para a main. A 0.1.8 parte da 0.1.7 e acrescenta:

- saída explícita quando o ambiente não confirma o encerramento, sem encerrar processos à força;
- checagem de espaço antes de baixar ou importar, com limites estimados;
- escolha do local do disco virtual antes de o ambiente existir, mantendo o padrão anterior;
- pedido para o Windows não suspender durante trabalhos, preparação e backup;
- diário de trabalhos que continua após falha de escrita e a registra uma vez por período;
- acompanhamento visível da preparação e retomada do acompanhamento de uma importação;
- remoção, sob confirmação, apenas de instalações de dependências interrompidas, e da imagem temporária após a importação;
- pacote sem docs/desenvolvimento, ferramentas de verificação declaradas, CI acionado também pelas pastas do motor que entram no instalador e teste de contrato com o painel.

A receita de dependências não mudou: os cinco arquivos guardados por hash ficaram intactos e version permanece 2. Nenhum algoritmo, perfil ou limiar foi alterado.

Continuam fora desta candidata: restauração do backup, retorno à versão anterior, remoção da distribuição, assinatura do instalador, atualização automática e os PRs #1 a #3. O recibo CANDIDATO.json desta pasta é o histórico da 0.1.0; o recibo de cada instalador é gerado junto dele. Evidências e limites em RESULTADOS.md.
