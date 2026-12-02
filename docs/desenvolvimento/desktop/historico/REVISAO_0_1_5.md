# Correções restantes do parecer da 0.1.4

O autor pediu tratar também as melhorias que haviam sido classificadas como não bloqueantes. Esta rodada não amplia os algoritmos científicos nem troca ferramentas/dependências.

| Ponto do parecer | Tratamento e verificação |
|---|---|
| Reconhecimento tudo ou nada | Cada estágio tem tratamento independente. O retorno interno é {review_directories, warnings}; server.py adapta esse retorno ao contrato HTTP existente. Movimentações anteriores são preservadas no recibo, inclusive quando o fsync falha após o rename. Testes cobrem um estágio que falha entre outros válidos. |
| Campos declarativos do verificador | O teste mede UID, modos e negação real de escrita/acesso. O Electron salva o diagnóstico após a abertura e registra as linhas da falha de reconhecimento com identificador exclusivo. Painel/importação e liberação do lock são conferidos antes do resultado, em vez de flags incondicionais. |
| .new-* com conteúdo e aviso recorrente | O reconhecimento também move esses diretórios para data/import-review, sob lock, preservando o conteúdo para inspeção. Teste verifica o arquivo desconhecido preservado. |
| Guarda mecânica da receita | sources contém hashes dos scripts de preparação, instalação e validação. package-source/CI recusa alterações não reconhecidas. Após inspecionar, atualiza-se o hash; version é incrementada quando a mudança afeta dependências/instalação, conforme AGENTS.md. Reconhecer uma alteração sem esse efeito não invalida o prefixo. A guarda detecta a edição, mas a classificação semântica continua sendo responsabilidade da revisão. |
| Finally do backup Windows sem teste | Cinco testes Windows com arquivos reais e transporte/falhas selecionadas simuladas. Conferem cleanup do parcial e preservação de arquivo antigo/alheio/substituído, além do destino corrompido. |
| Destino criado com hash divergente | A publicação registra sua identidade. Se a verificação falhar, só o destino criado nesta tentativa é removido, com conferência de dispositivo/inode e sem seguir symlink. Destino com checksum aprovado é preservado mesmo se uma etapa posterior de metadados falhar. |
| stopBackend sem prazo | session-api.stop aguarda confirmação de término por no máximo 60 s; temporizador e listener são limpos em qualquer saída. Não mata processos à força nem permite reparo supondo que pararam. Teste cobre processo que não confirma término e encerramento normal. |

Não houve alteração da receita de dependências; version permanece 1 e o prefixo pode ser reutilizado. Provas finais em RESULTADOS.md e nos logs junto do recibo.

Ensaios operacionais do parecer continuam distintos destas correções: NSIS instalado, Windows sem WSL/UAC/reinício, seletores humanos, atualização com disco apertado, corrida científica comparada, suspensão e lotes. As correções não constituem aprovação desses ensaios nem entrega completa de restauração/rollback/gestão de bancos.
