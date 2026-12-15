# Gene-In Desktop

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/produto-desktop-dark.svg">
  <img alt="Desktop Windows · v0.2.1" src="docs/assets/produto-desktop-light.svg" width="236" height="24">
</picture>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/status-candidata-dark.svg">
  <img alt="Candidata · ainda não publicada" src="docs/assets/status-candidata-light.svg" width="240" height="24">
</picture>

Aplicativo Windows para triagem metagenômica viral que executa o motor embutido do Gene-In (`2.1.1+desktop.0.2.1`) em um ambiente WSL2 próprio. Organiza sequências candidatas para revisão humana e inclui uma rota de busca de fragmentos de 20–100 pb complementar à montagem.

## Status da versão

**Candidata · ainda não publicada** (`0.2.1`). O instalador final verificável ainda está indisponível. O aceite com o instalador final está pendente em VM Windows, tanto para instalação limpa quanto para atualização com preservação de dados.

## Começar

**[Começar no Windows](docs/COMECAR.md)**. Veja o percurso previsto, do instalador ao menu Iniciar, à preparação do ambiente e à abertura do painel.

[Instalação](docs/COMECAR.md) · [Manual](docs/README.md) · [Resultados](docs/leitura-dos-resultados.md) · [Validação](docs/validacao.md) · [Citação](docs/citacao.md) · [English](README.en.md)

## Requisitos

- **Sistema.** Windows 11 x64 (build `22000` ou posterior), virtualização habilitada e internet para a primeira preparação do ambiente próprio.
- **Disco.** Pelo menos **4 GB livres** para iniciar a preparação, com aviso abaixo de **12 GB**. Reserve cerca de **45 GB** para amostras maiores e bancos de referência.
- **Memória.** Recomenda-se **16 GB de RAM** no Windows. A montagem exige pelo menos **2 GiB livres** no ambiente WSL2.

## Limitações

**Em espera.** A revisão abrange a cobertura local e genômica, a especificidade em múltiplas regiões e os controles com suporte zero. O código `DETECTED` designa um candidato para revisão humana.

**Em desenvolvimento.** O remapeamento e a comparação competitiva (*decoy*) são opcionais e experimentais. Consulte o [guia de leitura dos resultados](docs/leitura-dos-resultados.md) e as [limitações científicas](docs/validacao.md).

- **Software e VM.** As verificações de empacotamento, recibos e interface com dados fictícios cobrem cenários de software. O teste histórico de VM Windows com WSL2 foi da `0.1.7`. Consulte o [estado da validação](docs/validacao.md).
- **Ciência.** Os testes sintéticos exercitam cenários definidos. A recuperação de 20–100 pb, a sensibilidade e a especificidade em amostras reais permanecem sem estimativa para esta candidata. A saída apoia triagem humana em pesquisa. Similaridade por si só não estabelece origem, espécie ou diagnóstico.
- **Bancos e integração.** O instalador não acompanha bancos prontos. O [Builder opcional](docs/desktop/MONTADOR-BUILDER.md) embutido é o `1.1.2`.

## Licença e citação

Licença [GNU General Public License v3.0 ou posterior](LICENSE). Consulte os [avisos de terceiros](THIRD_PARTY_NOTICES.md), incluindo a licença MIT do montador opcional.

Cite o Desktop `0.2.1` e o commit registrado no laudo em `build_identity.desktop`. Veja [como citar](docs/citacao.md) e o [CITATION.cff na fonte Git](CITATION.cff).

## Contribuir

As orientações para colaboradores estão em `CONTRIBUTING.md` na raiz do repositório.
