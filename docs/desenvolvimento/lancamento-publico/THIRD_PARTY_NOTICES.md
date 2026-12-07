# Licenças e componentes de terceiros

O código próprio do Gene-In Desktop é distribuído sob a [GNU General Public License v3.0 ou posterior](LICENSE). Componentes de terceiros mantêm as próprias licenças, todas compatíveis com a GPL-3.0. Os textos integrais dessas licenças estão no pacote de código-fonte anexado a cada versão, na [página de versões](https://github.com/AlexgrothViro/Gene-In-Desktop/releases), nos caminhos indicados abaixo.

## Incluídos no aplicativo

| Componente | Versão | Licença | Caminho no código-fonte | Fonte oficial |
|---|---|---|---|---|
| D3 | 7.9.0 | ISC | `dashboard/vendor/LICENSE-d3.txt` | [D3](https://github.com/d3/d3/tree/v7.9.0) |
| Observable Plot | 0.6.17 | ISC | `dashboard/vendor/LICENSE-observable-plot.txt` | [Plot](https://github.com/observablehq/plot/tree/v0.6.17) |
| Archivo | fonte WOFF2 | SIL OFL 1.1 | `dashboard/vendor/fonts/LICENSE-archivo.txt` | [Archivo](https://github.com/google/fonts/tree/main/ofl/archivo) |
| IBM Plex Sans | fonte WOFF2 | SIL OFL 1.1 | `dashboard/vendor/fonts/LICENSE-ibmplexsans.txt` | [IBM Plex Sans](https://github.com/google/fonts/tree/main/ofl/ibmplexsans) |
| IBM Plex Mono | fonte WOFF2 | SIL OFL 1.1 | `dashboard/vendor/fonts/LICENSE-ibmplexmono.txt` | [IBM Plex Mono](https://github.com/google/fonts/tree/main/ofl/ibmplexmono) |
| Gene-In Builder | 1.0.2 (`fd3436f`) | MIT | `third_party/genein-builder/LICENSE` | [genein-builder](https://github.com/AlexgrothViro/genein-builder) |
| Electron (com Chromium e Node.js) | 45.2.3 | MIT; Chromium e Node.js com as próprias licenças | `LICENSE.electron.txt` e `LICENSES.chromium.html`, na pasta de instalação | [Electron](https://github.com/electron/electron) |

## Baixados durante a preparação

As ferramentas científicas não estão dentro do instalador. Durante a preparação do ambiente, o aplicativo as baixa dos canais Conda e do PyPI e as executa como programas separados: fastp, SPAdes/metaSPAdes, Velvet, BLAST+, Bowtie2, SAMtools e UMI-tools, além de MAFFT, FastTree e IQ-TREE para os fluxos adicionais. Cada uma mantém a própria licença. As versões exatas estão nos arquivos de lock do código-fonte (`environment.linux-64.explicit.txt` e `requirements.lock.txt`), e o inventário de licenças está em `docs/dependency-licenses.tsv`.

O ambiente Ubuntu mínimo também é baixado de sua fonte oficial, com checksum conferido.

O montador opcional Gene-In Builder, quando instalado, baixa MEGAHIT 1.2.9 (GPL-3.0-or-later) e minimap2 2.28 (MIT) do Bioconda, num ambiente separado.

## Dados

Bancos e sequências de referência não acompanham o aplicativo. Ao preparar um banco, registre a fonte, a versão (accession), a data e os termos de uso dos dados. A licença do programa não concede direitos sobre amostras nem sobre bancos de terceiros.
