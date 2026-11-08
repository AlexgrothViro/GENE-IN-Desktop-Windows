# Construção isolada 0.1.7 — origem da fonte

Atualização da entrega em 08/11/2026: após o empacotamento local, o compilador NSIS não iniciou por Realocação Inválida da DLL do Sistema. A tentativa de criar a árvore remota pelo conector GitHub foi recusada; nenhum workflow foi disparado e nenhuma branch remota foi criada nesta tarefa. O workflow preparado nesta árvore ainda não é evidência de execução. Está sendo coordenada uma construção em Linux isolado com ferramentas compatíveis, a partir de fonte congelada e identificada. Não houve merge na main nem instalação sobre o aplicativo em uso. Os resultados efetivos devem acompanhar a entrega.

Esta árvore local parte de um snapshot da candidata 0.1.6 observada, referência GitHub `7b18208288a4dff07e2fc92b838bfffc418e8cd2`, mais as correções documentadas no apêndice de RESULTADOS.md. Ela não é um clone do histórico GitHub: o commit de construção identifica o histórico local deste snapshot. Não foi feito push ou alteração de branch remota.

A fonte de execução foi lida do `source.tar` instalado, SHA-256 `a2c94e401a1834b7e954a6a7345dfca72755b5dfdba534fa7cf8abcc55a0d2d5`. Os arquivos desktop e metadados necessários foram obtidos pela conexão GitHub no commit de referência; o ícone instalado foi conferido contra o blob original `f811225c0054ff93dff90c95a44a5155df1e9321`. Foram restaurados no índice os modos executáveis dos arquivos da referência.

535 blobs iniciais de texto coincidiram com a referência antes das alterações. `SOURCE_COMMIT` é substituído por `git archive` e `DESKTOP_BUILD.json` é gerado pelo empacotamento; por isso não se presume igualdade desses dois arquivos com blobs normais da árvore GitHub. A construção atual gera novamente esses registros a partir do commit local e da base científica declarada.

As dependências desktop usam `npm ci` e o package-lock existente, alterado apenas no número da versão do produto. A receita Linux foi incrementada para 2. Não houve mudança nos locks científicos, algoritmos, perfis ou limiares. A criação do instalador não comprova instalação, preparação WSL ou análise de ponta a ponta; os respectivos resultados devem acompanhar a entrega separadamente.

O autor autorizou a construção e testes isolados em 07/11/2026 e também a coordenação com o Grok. O aplicativo em uso, suas pastas de dados e os ambientes WSL existentes não são destinos de instalação ou reparo deste processo de build.
