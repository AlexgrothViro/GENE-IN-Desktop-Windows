# Gene-In Desktop — instruções de trabalho

Escopo: aplicativo Windows/WSL2 do próprio Gene-In. Base científica em desktop/BASE.json. Produtos externos ficam fora da entrega. O Gene-In Builder entra como montador opcional, com fonte embutida em third_party/ e ambiente separado criado sob demanda.

As instruções atuais do autor prevalecem. A implementação e a criação de repositório separado foram autorizadas em 05/11/2026. Em 30/11/2026 o autor autorizou alterar parâmetros, perfis, limiares e algoritmos científicos onde for preciso, com prioridade para a parte científica. Cada mudança científica precisa de teste ou ensaio que mostre o efeito, e de registro do valor anterior, do novo e do motivo em docs/desenvolvimento/desktop/RESULTADOS.md. Mudanças só para facilitar empacotamento continuam proibidas. Este repositório pode divergir do upstream; não alterar o repositório upstream sem pedido explícito.

Use modelos simples em tarefas delimitadas. Modelos Astra e Argon são proibidos em qualquer papel. Fable também, salvo quando o autor o selecionar explicitamente na sessão; em 16/11/2026 o autor autorizou seu uso na revisão e nas correções da candidata 0.1.8. Não ativar serviços pagos ou créditos adicionais.

Antes de alterar, ler componentes envolvidos e definir verificação proporcional. Não declarar funcionamento integral sem evidência. Registrar verificações e limitações em docs/desenvolvimento/desktop/RESULTADOS.md.

Não apagar resultados, bancos ou distribuições existentes. Nenhum encerramento global de WSL. Não incluir credenciais, caches privados, dados de usuários ou ambientes em commits/pacotes.

A identidade das dependências usa locks, base e version de desktop/environment-recipe.json. Ao alterar a instalação/validação do ambiente (pacotes, instalação do núcleo, migração de prefixo), incremente essa versão. Mudanças só em usuário, montagem, mensagens ou interface não exigem prefixo novo.

Os hashes sources dessa receita são conferidos automaticamente no empacotamento/CI. Reconheça e atualize o hash de qualquer script listado que mudar; avalie a regra de incremento acima. Os hashes não entram na identidade: uma mudança reconhecida sem efeito nas dependências não provoca reinstalação.

Rotinas desktop ficam em desktop/. Documentação em docs/desktop/. O plano local do instalável permanece na pasta superior como planejamento; instruções de não implementação anteriores foram superadas pela autorização atual.
