# Gene-In Desktop — instruções de trabalho

Escopo: aplicativo Windows/WSL2 do Gene-In (`desktop/`, `dashboard/`, `scripts/`, `third_party/genein-builder/`). Base científica em `desktop/BASE.json`.

## Regras técnicas essenciais

- **Estabilidade do ambiente (`desktop/BASE.json`):** mantenha `commit` em `c4da44a796dd8da983497a41910dbda1d8698bce` salvo pedido explícito do autor (alterá-lo muda o `environment_id` e força reinstalação do WSL2 nos usuários).
- **Receita (`desktop/environment-recipe.json`):** incremente `version` apenas quando mudar instalação de pacotes/núcleo/prefixo. Se editar algum script listado em `sources`, atualize seu hash SHA-256 na receita.
- **Proteção do ambiente local:** não apague resultados, bancos ou distribuições existentes; não execute `wsl --shutdown` global; nunca inclua credenciais, caches privados ou dados de usuários em commits ou pacotes.
- **Mudanças científicas vs. engenharia:** correções de código, UX e testes podem ser feitas e verificadas diretamente. Alterações em limiares ou regras científicas exigem teste mostrando o efeito e registro em `docs/desenvolvimento/desktop/RESULTADOS.md`.

## Verificação e entrega

- Rode os testes proporcionais à alteração (ex.: `node --test desktop/tests/*.test.cjs`, testes Python/JS afetados) sem declarar funcionamento além do que foi executado.
- Separe entrega de software (testes verdes + empacotamento) de validação biológica externa; não abra rodadas extras de auditoria fora do escopo pedido.
- Evite `force push`; merges em `main`, tags e releases são permitidos quando o autor pedir fechamento.
