# Resposta à revisão independente da 0.1.2

Escopo: corrigir os achados N-1 a N-9 no adaptador desktop. A base científica permanece preservada. Uma correção no código não constitui, por si só, aceite de instalação, suspensão ou recuperação de falha física.

| Achado | Mudança | Verificação e limite |
|---|---|---|
| N-1 | Canal de vida duplicado para descritor privado não herdável; fd 0 redirecionado a /dev/null antes de iniciar trabalhos. | Processo real de teste recebe EOF e o descritor privado ainda detecta o fechamento do dono. |
| N-2 | EOF só encerra trabalhos se o heartbeat também estiver ausente por pelo menos 30 segundos. Pipe aberto com perda de rede continua preservando a sessão. | Watchdog testado com heartbeat recente e vencido. Ociosidade de horas e suspensão física permanecem pendentes. |
| N-3 | Reconhecimento de interrupções tolera HTTP 404 do backend antigo, inclusive resposta HTML. Falha de abertura solicita shutdown autenticado antes de fechar stdin, também para o protocolo legado. | Teste HTTP e teste Electron com backend 0.1.1 real, aviso de interrupção, painel/importação e liberação de lock aprovados. |
| N-4 | Protocolo próprio genein-ui, limitado aos três arquivos da preparação, substitui file://. IPC exige a URL exata da janela principal de preparação. Fuses de segurança permanecem restritos. | O primeiro pacote de teste reproduziu ERR_FILE_NOT_FOUND apesar de os arquivos existirem no asar. Após a correção, pacote de teste carrega CSS/JS/preload e executa o botão real de diagnóstico por IPC. |
| N-5 | fsync de saídas, marcador, manifesto e diretórios antes/depois da publicação. Manifesto presente mas truncado ou divergente preserva todos os arquivos para revisão. Erro de fsync após o link conserva saídas e é reportado como falha. | Testes de manifesto truncado e erro artificial de fsync; não prova durabilidade universal sob queda física do host/VM. |
| N-6 | Staging nasce com nome não examinado pela recuperação, adquire lock e só então recebe nome público. Colisão com manifesto ou variante SE/PE é recusada antes da validação/cópia. | Testes de recuperação concorrente no instante da publicação e de colisão precoce. |
| N-7 | Ao reconhecer o aviso, armazenamento ambíguo é movido para data/import-review, sem apagar saídas publicadas. Sai das varreduras futuras e permanece acessível pela pasta de dados. | Testes da persistência da revisão e da rota HTTP real. A revisão manual não equivale a restauração automática. |
| N-8 | Identidade do ambiente inclui os locks, a base científica e os bytes de desktop/linux/prepare.sh. Uma mudança de receita invalida o prefixo; documentação isolada não o invalida. | Teste da identidade. A primeira adoção desta regra pode criar um novo prefixo; versões anteriores/quarentenas são preservadas. Poda e interface de rollback continuam fora desta correção. |
| N-9 | Medição e TAR seguem links, incluindo os bytes de arquivos externos. Links quebrados, ciclos/inacessibilidade e colisão com arquivo parcial impedem um backup incompleto ou sobrescrita silenciosa. | Teste de TAR com arquivo externo e rejeição de link quebrado, mais exportação real Windows/WSL com inspeção de bytes e hash. Não representa restauração completa nem todas as condições de rede/disco. |

## Teste Electron

`node desktop/scripts/verify-electron.cjs` constrói um pacote isolado com main/preload/UI reais e os mesmos fuses de produção. A única entrada adicional é um executor de teste, exclusivo desse pacote; ele automatiza respostas dos diálogos e registra métricas do renderer. Não é incluído no instalador entregue.

Sem argumentos, confere preparação, CSS/JS, preload, política de botões e exportação real de diagnóstico por IPC. `--with-runtime` usa o perfil dedicado descrito em generated/fresh-state.json para abrir o painel e importar dados inteiramente artificiais. Perfis de teste, logs e distribuição são preservados. O teste não deve ser apontado para dados pessoais.

Isso amplia a evidência além de WslRuntime direto, mas não é instalação NSIS, avaliação humana dos diálogos ou teste de Windows sem WSL. A captura de imagem pode falhar em uma estação sem compositor gráfico; essa limitação é registrada separadamente dos resultados funcionais.

Resultados consolidados, logs e pendências: RESULTADOS.md. Não se declara produto completo, restauração/rollback ou equivalência científica aprovados.
