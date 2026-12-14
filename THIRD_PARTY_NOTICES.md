# Licenças e componentes de terceiros

O código próprio do Gene-In e do Gene-In Desktop é distribuído sob a [GNU General Public License v3.0 ou posterior](LICENSE). Componentes de terceiros mantêm suas respectivas licenças. Os componentes incluídos abaixo (ISC, MIT e SIL OFL 1.1) são compatíveis com a GPL-3.0. As ferramentas científicas (BLAST+, Bowtie2, fastp, SPAdes, Velvet, samtools e outras) não são embutidas: são instaladas pelo Conda e executadas como programas separados.

## Incluídos neste pacote

| Componente | Versão/família | Licença e aviso incluído | Fonte oficial |
|---|---|---|---|
| D3 | 7.9.0 | [ISC](dashboard/vendor/LICENSE-d3.txt) | [D3](https://github.com/d3/d3/tree/v7.9.0) |
| Observable Plot | 0.6.17 | [ISC](dashboard/vendor/LICENSE-observable-plot.txt) | [Plot](https://github.com/observablehq/plot/tree/v0.6.17) |
| Archivo | fonte WOFF2 local | [SIL OFL 1.1](dashboard/vendor/fonts/LICENSE-archivo.txt) | [Archivo](https://github.com/google/fonts/tree/main/ofl/archivo) |
| IBM Plex Sans | fonte WOFF2 local | [SIL OFL 1.1](dashboard/vendor/fonts/LICENSE-ibmplexsans.txt) | [IBM Plex Sans](https://github.com/google/fonts/tree/main/ofl/ibmplexsans) |
| IBM Plex Mono | fonte WOFF2 local | [SIL OFL 1.1](dashboard/vendor/fonts/LICENSE-ibmplexmono.txt) | [IBM Plex Mono](https://github.com/google/fonts/tree/main/ofl/ibmplexmono) |
| Gene-In Builder | 1.1.2, commit `80c226c` | [MIT](third_party/genein-builder/LICENSE) | [Gene-In-Builder](https://github.com/AlexgrothViro/Gene-In-Builder) |

Os arquivos de fonte já estavam presentes na versão anterior. Os avisos oficiais OFL foram incluídos em 08/10/2026; os binários não foram modificados. Os hashes do pacote identificam os arquivos distribuídos.

O montador opcional Gene-In Builder entra como código-fonte em `third_party/genein-builder/`, sem modificação. O commit empacotado fica em `third_party/genein-builder/COMMIT`. Ele só é instalado quando a pessoa pede, num ambiente separado dentro do aplicativo, e não altera o ambiente científico principal.

## Instalados separadamente

Os executáveis científicos e suas bibliotecas são obtidos pelos instaladores Conda/PyPI; não estão embutidos no ZIP da fonte. As versões exatas estão em `environment.linux-64.explicit.txt` e `requirements.lock.txt`. O inventário [dependency-licenses.tsv](docs/dependency-licenses.tsv) registra nome, versão, build, licença declarada e origem dos pacotes do ambiente verificado. Trata-se dos metadados dos distribuidores, não de uma nova licença nem de parecer jurídico.

O ambiente separado do Builder, criado só sob demanda, acrescenta MEGAHIT 1.2.9 (GPL-3.0-or-later) e minimap2 2.28 (MIT), obtidos do Bioconda e usados apenas como executáveis externos; eles não são redistribuídos neste pacote. As versões exatas estão em `third_party/builder-env.linux-64.explicit.txt`.

Os principais executáveis são fastp, SPAdes/metaSPAdes, Velvet, BLAST+, Bowtie2, SAMtools e UMI-tools; MAFFT, FastTree e IQ-TREE atendem aos fluxos adicionais. Licenças integrais dos pacotes permanecem nos seus projetos e no ambiente/cache de instalação. Redistribuir ambientes, contêineres ou binários exige conferir também os termos desses componentes e seus códigos-fonte correspondentes; este ZIP distribui apenas a árvore Gene-In e os assets listados acima.

Bancos e sequências de referência não acompanham a beta. Registre fonte, accession/versão, data e termos dos dados ao preparar o painel. A licença do programa não concede direitos sobre amostras ou bancos de terceiros.
