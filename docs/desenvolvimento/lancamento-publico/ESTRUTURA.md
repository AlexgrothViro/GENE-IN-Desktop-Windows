# Repositório público do Gene-In Desktop — estrutura proposta

Rascunho de 05/12/2026, com os documentos completados em 07/12/2026. Nada aqui foi publicado. O repositório de desenvolvimento (`GENE-IN-Desktop-Windows`, privado) continua sendo onde o código é escrito e testado; o repositório público recebe só o que uma pessoa usuária precisa.

Nome proposto: **`AlexgrothViro/Gene-In-Desktop`**. O README rascunhado aqui já usa esse nome nos links; trocar se o nome for outro.

## 1. Árvore do repositório público

```text
Gene-In-Desktop/
├── README.md                  ← página de entrada (rascunho nesta pasta)
├── README.en.md               ← versão em inglês do README (rascunho nesta pasta)
├── CHANGELOG.md               ← só versões publicadas, linguagem de usuário (rascunho nesta pasta)
├── CITATION.cff               ← versão pública (rascunho nesta pasta)
├── LICENSE                    ← GPL-3.0-or-later, cópia sem alteração
├── THIRD_PARTY_NOTICES.md     ← versão pública (rascunho nesta pasta)
├── SECURITY.md                ← versão pública (rascunho nesta pasta)
├── assets/
│   ├── gene-in-logo-dark.png  ← logo para tema claro (gerado nesta pasta)
│   ├── gene-in-logo-light.png ← logo para tema escuro (gerado nesta pasta)
│   └── tela-principal.png     ← FALTA: captura da 0.2.0 instalada
├── docs/                      ← os sete guias, rascunhados nesta pasta
│   ├── instalacao.md
│   ├── bancos.md
│   ├── decoy-e-remapeamento.md
│   ├── montador-builder.md
│   ├── resultados.md
│   ├── validacao.md
│   └── solucao-de-problemas.md
└── .github/
    └── ISSUE_TEMPLATE/
        ├── problema.yml       ← pede versão, Windows, diagnóstico salvo
        └── config.yml         ← desliga issue em branco; link para SECURITY.md
```

Não entram: código-fonte, `desktop/`, `scripts/`, `src/`, `tests/`, `dashboard/`, `third_party/`, locks, `Makefile`, `pyproject.toml`, `AGENTS.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `RELEASE.json`, `SOURCE_COMMIT`, `VERSION`, `docs/desenvolvimento/`, `docs/arquitetura.md`, `docs/guia-de-desenvolvimento.md`, `docs/contrato-saidas.md`, `docs/memoria-e-disco.md`, `docs/repositorios-e-historico.md` e workflows de CI. O código vai nos releases (seção 3).

Issues: ativar. Discussions, Wiki e Projects: desativar no início. Releases: ativar. Private vulnerability reporting: ativar (o `SECURITY.md` depende disso).

Descrição curta do repositório (campo "About"): *Recuperação de sequências virais candidatas a partir de FASTQ, no Windows. Beta para pesquisa.* Tópicos: `bioinformatics`, `metagenomics`, `virology`, `virus-discovery`, `windows`, `wsl2`, `ngs`.

## 2. Origem e ajuste de cada documento

Em 07/12/2026, todos os arquivos desta tabela foram escritos nesta pasta, exceto a captura de tela. Os modelos de issue estão em `.github/ISSUE_TEMPLATE/`. Os guias estão em português; o README tem versão em inglês, que avisa que a interface e os guias estão em português. As afirmações foram conferidas no código do painel (`dashboard/js/`), do servidor (`scripts/dashboard/`) e do aplicativo (`desktop/`).

| Arquivo público | Vem de | O que muda |
|---|---|---|
| `README.md` | rascunho desta pasta | Inserir a captura de tela; conferir links depois de criar os `docs/` |
| `README.en.md` | a escrever | Tradução do novo README; o `README.en.md` atual segue a estrutura antiga |
| `CHANGELOG.md` | rascunho desta pasta | Só a 0.2.0. O histórico interno fica no repositório de desenvolvimento |
| `CITATION.cff` | `CITATION.cff` | `repository-code` → repositório público; `version`/`date-released` da versão publicada; abstract sem "engineering candidate" e com "beta, research use" |
| `SECURITY.md` | `SECURITY.md` | Tirar Linux e `genein --version`; pedir a versão mostrada no aplicativo e o diagnóstico salvo |
| `THIRD_PARTY_NOTICES.md` | `THIRD_PARTY_NOTICES.md` | Links para `dashboard/vendor/...` e `third_party/...` passam a apontar para o arquivo de código do release; o texto "este ZIP" vira "o pacote de código-fonte do release" |
| `docs/instalacao.md` | `docs/desktop/LEIA-ME.md` | Manter instalação, local dos dados, espaço, `.wslconfig`, atualização, backup, liberar espaço, desinstalação. Tirar "Desenvolvimento e pacote", "Alcance da candidata", caminhos internos (`/home/genein/...`) e o link para `RESULTADOS.md`. Acrescentar a seção **Remoção completa** (o README aponta para ela): como apagar a distribuição `GeneIn-Desktop-*` com `wsl --unregister`, com aviso de que apaga bancos e resultados |
| `docs/bancos.md` | `docs/uso-e-bancos.md` + `docs/hospedeiro.md` | Só a parte de bancos e hospedeiro pelo painel. Tirar CLI, variáveis de ambiente e caminhos `results/evidence/...` |
| `docs/decoy-e-remapeamento.md` | igual | Revisar só links |
| `docs/montador-builder.md` | `docs/desktop/MONTADOR-BUILDER.md` | **Corrigir a versão: o texto diz Builder 1.0.1, o embutido é 1.0.2** |
| `docs/resultados.md` | `docs/uso-e-bancos.md#resultados-e-interpretação` | Partir do que o painel mostra; manter a tabela de arquivos e de estados; tirar as notas internas da 2.0.2 |
| `docs/validacao.md` | `docs/validacao.md` | Manter as camadas e os limites; tirar referências a snapshots locais e a commits que não estarão no repositório público |
| `docs/solucao-de-problemas.md` | `docs/solucao-de-problemas.md` + parte do LEIA-ME | Só linhas do Desktop (WSL, espaço, memória, banco, porta). As linhas de `pip`, `GENEIN_BUNDLE_DIR` e CLI ficam no repositório do motor |

Inconsistências encontradas no repositório de desenvolvimento, para corrigir lá também:

- `docs/desktop/MONTADOR-BUILDER.md` diz "Gene-In Builder 1.0.1"; o CHANGELOG e `THIRD_PARTY_NOTICES.md` dizem 1.0.2.
- `docs/README.md` ainda diz "Gene-In Desktop 0.1.8 sobre o motor Gene-In 2.0.2" e `scientific_review_20261005_v1`.
- A descrição do repositório no GitHub diz "desenvolvimento sobre Gene-In 2.0.2".
- `docs/painel-e-opcoes.md` termina com "Não há integração do Builder nesta entrega", o que deixou de ser verdade.
- `THIRD_PARTY_NOTICES.md` não cita o Electron (MIT, com Chromium e Node.js), que vai dentro do instalador. A versão pública já o inclui.
- O campo **Prefixo do índice Bowtie2** (filtro do hospedeiro) só aceita caminho no formato do WSL (`/mnt/d/...`): `validate_host_index`, em `scripts/dashboard/config.py`, não converte `D:\...`, ao contrário dos campos do painel competitivo e do remapeamento (`scripts/dashboard/evidence_options.py`). O guia público explica isso. Converter também esse campo seria uma melhoria de interface, sem efeito científico.

## 3. O que vai em cada release

Cada versão publicada é uma *tag* no repositório público (`v0.2.0`) com estes anexos:

| Anexo | Origem |
|---|---|
| `Gene-In-Desktop-0.2.0-Windows-x64.exe` | o mesmo instalador testado na VM, não um novo build |
| `SHA256SUMS.txt` | gerado pelo workflow junto do instalador |
| `Gene-In-Desktop-0.2.0-source.tar.gz` | `git archive` do commit exato do repositório de desenvolvimento que gerou o instalador (inclui `third_party/genein-builder/`, `dashboard/vendor/` e os avisos de licença) |
| `Gene-In-Desktop-0.2.0-source.tar.gz.sha256` | hash do arquivo acima |

Texto do release: o trecho da versão no `CHANGELOG.md`, o aviso de beta/uso em pesquisa, o hash do `.exe` e o commit de origem.

Marcar como **pre-release** enquanto não houver aceite em Windows limpo.

**Por que o código vai junto:** a GPL-3.0 exige que quem recebe o executável tenha acesso ao código-fonte correspondente. Com o repositório de desenvolvimento privado, o arquivo de código anexado a cada release cumpre essa obrigação. A outra opção é tornar o repositório de desenvolvimento público e linkar o commit; nesse caso o anexo é opcional.

## 4. Uma versão só para o público

Hoje convivem quatro números: Desktop **0.2.0**, motor `2.1.0+desktop.0.2.0`, `candidate_version` `2.0.0rc1` e contrato `VERSION` `2.0.0-alpha.2`. Na página pública aparece só **Gene-In Desktop 0.2.0 (beta)**. O motor aparece uma vez, na seção de citação. Os demais ficam no relatório de cada análise (`build_identity`), onde servem à reprodutibilidade.

## 5. Antes de publicar

Bloqueiam a publicação:

- [ ] Resolver o branch `fix/desktop-0.2.0-fechar-candidata` (dois commits de 04/12, fora da `main`; o job `windows` falhou no envio do artefato) e gerar o instalador final.
- [ ] Instalar esse instalador numa VM Windows 11 e seguir `docs/desenvolvimento/desktop/ROTEIRO_TESTE_WINDOWS.md`: preparar, uma análise positiva e uma negativa. Registrar em `RESULTADOS.md`.
- [ ] Na mesma VM, capturar `assets/tela-principal.png` (de preferência o painel com um resultado).
- [ ] Na mesma VM, conferir se `LICENSE.electron.txt` e `LICENSES.chromium.html` estão na pasta de instalação, como diz o `THIRD_PARTY_NOTICES.md` público.
- [ ] Preencher os campos marcados: `PREENCHER` em `CHANGELOG.md` e `docs/validacao.md`, e `date-released: 2026-12-XX` em `CITATION.cff` (o GitHub não lê o arquivo com a data incompleta).
- [x] Escrever os `docs/` da seção 2 e o `README.en.md` (07/12/2026).
- [ ] Gerar o arquivo de código do commit testado e conferir que abre e contém `LICENSE` e `THIRD_PARTY_NOTICES.md`.

Podem vir depois da beta:

- [ ] Aceite em Windows sem WSL (habilitação + reinício).
- [ ] Rede com proxy institucional.
- [ ] Assinatura Authenticode do instalador (tira o aviso "editor desconhecido"; tem custo, exige decisão do autor).
- [ ] Workflow que publica o release no repositório público a partir de uma tag do repositório de desenvolvimento.

## 6. Como montar o repositório quando chegar a hora

1. Criar `AlexgrothViro/Gene-In-Desktop` **privado**, sem README automático.
2. Copiar os arquivos da seção 1, a partir desta pasta e dos documentos ajustados.
3. Abrir o repositório no GitHub ainda privado e conferir a página nos temas claro e escuro, os links e os badges. O badge de versão só funciona depois do primeiro release.
4. Criar a tag e o release com os anexos da seção 3, como pre-release.
5. Tornar público.
