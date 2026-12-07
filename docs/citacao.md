# Citação e atribuição

O autor e titular dos direitos do Gene-In e do Gene-In Desktop é **Alexsander Groth** (ORCID 0009-0000-3766-6293). Quando houver trabalho acadêmico associado, cite-o junto com o software.

**Gene-In Desktop:** cite a versão do Desktop (por exemplo 0.2.0) e o commit deste repositório, que o laudo registra em `build_identity.desktop`. O motor embutido tem versão própria, `2.1.0+desktop.0.2.0`: não é o mesmo código do motor público 2.1.0, então o commit do motor público não identifica uma análise feita no Desktop.

## Referência do software

Para esta candidata, use:

> Groth, Alexsander. *Gene-In Desktop: Windows application for Gene-In*. Versão 0.2.0 (candidata ainda não publicada). Commit: informe o SHA da cópia efetivamente usada.

Use `build_identity.desktop` no laudo para identificar o aplicativo. O motor embutido é `2.1.0+desktop.0.2.0` e tem identidade própria em `build_identity.engine`. Em um checkout, `git rev-parse HEAD` identifica a revisão da fonte. `VERSION` (`2.0.0-alpha.2`) identifica o contrato Evidence. A candidata histórica `2.0.0rc1` em `RELEASE.json` pertence à história do Motor.

Os metadados estão no [CITATION.cff da fonte Git](../CITATION.cff). Acrescente a data de acesso quando for relevante. A candidata ainda está sem data de publicação confirmada e sem DOI. Cite separadamente trabalhos associados e ferramentas de terceiros com referências verificadas.

## O que registrar no método

| Item | Registro necessário |
|---|---|
| Software | Gene-In Desktop `0.2.0` (motor embutido `2.1.0+desktop.0.2.0`), commit exato e origem do instalador/pacote |
| Contrato de resultado | Evidence `2.0.0-alpha.2` |
| Políticas | `fragment_recovery_20_100_v1` e a revisão científica gravada no documento (`scientific_review_20261202_v1` na 0.2.0; `scientific_review_20261005_v1` antes) |
| Ambiente | Plataforma, locks e versões das ferramentas efetivamente usadas |
| Entradas | Identificadores, tipo da biblioteca, comprimento dos reads e hashes dos arquivos |
| Pré-processamento | QC, adaptadores, filtro do hospedeiro, referência/accession e índice |
| Montagem e busca | Montador ou MULTI, parâmetros e perfis resolvidos, threads e controles |
| Bancos | Fonte, consulta, accessions/versões, data, composição, hashes, manifestos e labels de competição |
| Resultados | Identificador da execução, estado técnico, artefatos e critérios de revisão humana |

Cite separadamente as ferramentas e os dados de terceiros conforme suas próprias recomendações. O inventário de [componentes e licenças](../THIRD_PARTY_NOTICES.md) ajuda a identificar o ambiente, mas não substitui as referências bibliográficas originais de cada ferramenta.

## Texto de método a adaptar

> As sequências candidatas foram recuperadas e organizadas para triagem humana com Gene-In Desktop 0.2.0 (motor embutido 2.1.0+desktop.0.2.0; Groth, 2026), usando a identidade de build e os parâmetros registrados na proveniência da execução. `provenance.json` e `execution.json` mantêm `software_version` e `source_commit` por compatibilidade; `build_identity.engine` identifica a versão e o commit exato da fonte executada, e `build_identity.desktop` identifica a versão e o commit do Gene-In Desktop. `build_identity.engine.upstream_base_commit` registra separadamente a revisão histórica de base. O campo `pipeline_version` continua sendo o contrato Evidence `2.0.0-alpha.2`, não a versão do programa. O fluxo empregou o contrato Evidence 2.0.0-alpha.2, a política fragment_recovery_20_100_v1 e a revisão scientific_review_20261202_v1. Bancos, controles, pré-processamento e montadores foram documentados por execução. Similaridade, disponibilidade de candidatos e bases alinhadas foram interpretadas separadamente de confirmação de origem viral e atribuição definitiva de espécie.

Complete esse texto com os dados reais do experimento. Não declare etapas que não foram executadas, como filtro de hospedeiro, suporte por reads ou competição. A [validação científica](validacao.md) explica os limites das afirmações sustentadas pela entrega.

## Licença

O Gene-In é distribuído sob a **GNU General Public License v3.0 ou posterior** (GPL-3.0-or-later). Ela permite usar, estudar, modificar e redistribuir o programa, inclusive versões modificadas, desde que estas continuem sob a mesma licença e com o código-fonte disponível. Veja [LICENSE](../LICENSE). Versões anteriores à mudança de licença foram distribuídas sob a Gene-In Limited Public Use License v1.0, registrada no histórico do Git.
