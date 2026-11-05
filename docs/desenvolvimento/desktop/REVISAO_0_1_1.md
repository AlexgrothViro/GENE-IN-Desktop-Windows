# Resposta à revisão da candidata 0.1.0

Autorização do autor: conferir o parecer do Claude e corrigir o necessário. Alterações limitadas ao adaptador desktop e distribuição; algoritmos, perfis e limiares científicos preservados.

## Achados e tratamento

| Achado | Tratamento nesta revisão | Limite de aceite |
|---|---|---|
| F-01 | Fonte somente do commit limpo via git archive, metadados determinísticos, desktop_commit estampado, recibo após build e inspeção do pacote. | Horário anterior ao commit isoladamente não prova divergência; a falta de vínculo explícito era real. Comparar duas fontes do mesmo commit e asar com Git. |
| F-02 | Bootstrap PowerShell como recurso externo ao asar e caminho próprio no instalado. | UAC/Windows limpo ainda exige máquina específica. |
| F-03 | Estados WSL separados, lista vazia aceita, decodificação UTF8/UTF16, mínimo Windows 11, RunOnce após instalação e mensagem de reinício. | Ainda não há ensaio real de todas as condições de Windows limpo. |
| F-04 | Marcador de dono já no rootfs importado; extração repetível; ambiente incompleto isolado; prefixo por pacote; registro de identidade com backup. | Interrupções em todas as fases e disco cheio ainda precisam matriz completa. |
| F-05 | Importação recusa identificador existente, exclusão por amostra e publicação exclusiva sem sobrescrita. | Substituição nativa não é oferecida; usar outro identificador. |
| F-06 | Tradução explícita entre o alias persistente e o caminho montado; escape por symlink recusado. | Construção integral a partir de execução promovida ainda pendente. |
| F-07 | userData explícito em LocalAppData; scripts e aplicativo compartilham localizador; identidade anterior é preservada no local legado. | Migração física de VHD legado não é automática. |
| F-08 | Espaço do volume Windows e do Linux; cópia como trabalho cancelável; sem timeout de cópia HTTP; checksum relido; promoção sem cópia permanente duplicada; limpeza em finally. | Volume grande, kill -9 durante importação e expansão VHD requerem ensaios adicionais. |
| F-09 | Falta de heartbeat deixa de ser prova de morte; PID e instante de criação do processo Windows são conferidos antes de cancelar. Falha de consulta preserva processamento. | Suspensão/hibernação reais ainda não ensaiadas. |
| F-10 | Registro durável antes de spawn, token de propriedade herdado pelos descendentes, reconciliação de grupos próprios, SIGTERM e espera por finalização, aviso ao reabrir. | Processo legado 0.1.0 sem token não é adotado ou sinalizado por suposição. Falha extrema no sistema exige ensaio próprio. |
| F-11 | Desafio HMAC antes de enviar a credencial; servidor falso recusado sem receber o segredo. | Confirmar também no aplicativo instalado e rede real. |
| F-12 | Ambiente científico por hash do pacote e versão anterior preservada. Atualização com arquivos exige backup exportado e verificado. Nenhuma migração de schema foi adicionada. | Rollback/restauração completa de schemas permanece pendente; não anunciar atualização estável. |
| F-13 | Backup TAR com hash, botão de reparo/preparação repetível e bloqueio do rebuild sobre ambiente ativo. Desinstalação preserva dados. | Restauração automatizada e remoção da distribuição com dados ainda não são oferecidas. |
| F-14 | Diagnóstico de rede permanece explícito. | Proxy/certificados corporativos e modalidades de rede restritivas ainda não suportados/ensaiados integralmente. |
| F-15 | Rootfs 24.04.5 fixado por hash oficial, pacote de sistema inventariado, metaspades/IQ-TREE verificados, identidade desktop no diário de trabalhos. | Pacotes apt não possuem snapshot reproduzível fixado; manifest registra versões observadas. |
| F-16 | Montagem e execução na mesma chamada WSL, com verificação fail-closed no lançador do usuário. | Encerramento abrupto do WSL é tratado como interrupção, sem promessa de retomada. |
| F-17 | Unidade local selecionada é montada sob demanda; leitura Windows preliminar e orientação para arquivos em nuvem. | Dispositivos/remotos específicos requerem teste; UNC genérico não é suportado. |
| F-18 | Cancelamento da preparação identifica PID/instante/grupo próprios; trava antes da preparação; bandeja para reabrir janela oculta. | Cancelamento no download/import do rootfs e backup ainda tem limites próprios. |
| F-19 | Ícone externo, metadados do executável e fuses restritivos; mínimo Windows 11 declarado. | Instalador continua sem assinatura de código. |

Também corrigidos segredo não ASCII (403), seleção R1=R2, single-end, mensagem/atualização de estado e arquivos locais ignorados no empacotamento. Nenhuma conclusão científica nova.

Os testes focados desta revisão usam entradas artificiais e processos de espera. O recibo gerado em desktop/dist/CANDIDATO.json identifica o binário efetivo, commit desktop e fonte. O recibo 0.1.0 anterior é histórico.
