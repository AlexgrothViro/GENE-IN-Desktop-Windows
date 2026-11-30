# Gene-In Desktop for Windows — candidate 0.1.8

**Gene-In Desktop is installed on Windows and opens from the Start menu**, in its own window. WSL2 runs the Gene-In 2.0.2 engine underneath. The application creates and manages its own WSL distribution; Ubuntu, Debian and any other WSL environments already on the computer are preserved.

## Installation

Requirements: Windows 11 x64 (build 22000 or later), internet access for the first preparation and free space on a local disk.

1. Run the `Gene-In-Desktop-<version>-Windows-x64.exe` installer and choose the folder.
2. Open **Gene-In Desktop** from the Start menu.
3. Follow the action shown on the environment screen:

| Detected state | Action on screen |
|---|---|
| WSL available, with or without distributions | **Preparar / reparar Gene-In Desktop** creates or repairs the application's own environment. |
| WSL missing | **Habilitar WSL no Windows**. If Windows asks, restart and open Gene-In Desktop again from the Start menu. |
| Access, service or virtualization failure | The screen shows the original error and offers **Verificar novamente** (check again) and **Salvar diagnóstico** (save diagnostic). |
| Environment already prepared | **Abrir Gene-In**. Repair remains available on the environment screen. |

4. Click **Abrir Gene-In**. The dashboard opens inside the application.

The [Gene-In Desktop guide](docs/desktop/LEIA-ME.md) (Portuguese) covers data, updates, repair, backup and troubleshooting. This repository holds only the Windows application, the installer, tests, documentation and the engine components the Desktop uses. The manual edition (`.bat` launchers, installation into a user-created Ubuntu distribution, Linux installation and command line) remains in the [original repository](https://github.com/AlexgrothViro/GENE-IN-2.0.0).

# Gene-In — candidate sequence recovery and review

[Português](README.md) · [Documentation](docs/README.md) · [Installation](docs/desktop/LEIA-ME.md) · [Citation](docs/citacao.md)

Gene-In recovers and organizes candidate sequences from fragmented sequencing data for human review. The program is general: the host and the reference database are choices of the person running the analysis. Swine and picornavirus are only the model case used in validation, not a limit of the program. It combines quality control, optional host filtering, assembly, similarity search, provenance and export. Candidate sequences of **20–100 bases and longer** are retained. A sequence alignment does not establish origin, species, infection or diagnosis.

**2.0.2 — memory processing update on distribution 2.0.1, on main since PR #2 (`572a827`); the installer fix (PR #3) is also on main.** The Evidence contract remains `2.0.0-alpha.2`, with recovery policy `fragment_recovery_20_100_v1` and scientific revision `scientific_review_20261005_v1`. The [integration note](docs/integracao-memoria-22out.md) explains disk processing, preserved outputs and verification scope. Scientific parameters, profiles and locks remain unchanged.

**Engineering update, 3 November 2026:** main also includes the dashboard and paths-with-spaces work from [PR #9](https://github.com/AlexgrothViro/GENE-IN-2.0.0/pull/9), plus configuration, testing and installation improvements from [PR #10](https://github.com/AlexgrothViro/GENE-IN-2.0.0/pull/10). The software version remains **2.0.2**; record the commit to distinguish revisions sharing that version. Software tests and installation have their own evidence; scientific evaluation remains separate.

The engine comes from the [original repository](https://github.com/AlexgrothViro/GENE-IN-2.0.0), whose packages are published in [Releases](https://github.com/AlexgrothViro/GENE-IN-2.0.0/releases). Previous names and the distribution choice are listed in the [history index](docs/repositorios-e-historico.md).

## Using the dashboard

The installer does not include a BLAST database or sample FASTQ; prepare a database in the dashboard and supply your reads (see [usage and databases](docs/uso-e-bancos.md)).

In the dashboard, select the input reads, prepare/select a database, choose MULTI or one assembler and start with a small library and known controls. MULTI combines Velvet, SPAdes and metaSPAdes outputs and keeps sequences produced by a single assembler. Supply actual library adapters when needed and enable host filtering explicitly with a matching index and host identity.

Read rescue uses SQLite to deduplicate BLAST rows on disk, and export and summary validation process rows incrementally. Filtering retains the two-pass processing and streaming hashes already present in 2.0.1, with improved failure handling and the same input contract: a missing raw file is an error; an existing empty file produces headers only. The full table, one best hit per candidate, descriptions, taxon and provenance remain available. This does not establish a universal RAM limit or solve every disk-space constraint. Gene-In Builder remains separate.

For data of about 300,000 read pairs and 30 million HSPs, the environment check warns below **45 GB free**. This is working space, not a universal capacity requirement. RAM, disk and time depend on the input, database and assembler; see [resources and limits](docs/uso-e-bancos.md#recursos-e-limites).

## Results and interpretation

Results include `candidate_sequences.fa`, `candidate_sequences.tsv`, `candidate_summary.tsv`, `candidate_queries.json` and Evidence reports. The summary has one row per candidate. The best hit is the highest bitscore; ties break on the lower e-value, then the higher identity. `min_evalue` also records the smallest e-value, which may belong to another subject. Taxon and the reference description come from the subject label or, when the label is absent, from the reference title. The query manifest may include queries without aligned candidates. Preserve the complete output directory, logs, resolved configuration and database manifests. `execution.json` is a technical execution receipt.

Read length, emitted sequence length and HSP length are separate measurements. Repeated sequence observations do not establish independent molecules. Reference coverage is the union of aligned positions per reference/segment; do not add different references as coverage of one genome.

The label shown in the report and the panel is `CANDIDATOS_PARA_REVISAO` when candidate sequences are present, and `SEM_CANDIDATOS_PARA_REVISAO` when they are not. JSON files keep the contract codes `EVIDENCE_RECOVERED` and `DETECTED` (or `NO_EVIDENCE_RECOVERED` and `NO_SIGNAL`). Scientific qualification remains `NOT_EVALUATED`. Taxonomic preference is limited to labeled hits reported in the panel; ambiguity, missing competition and unmeasured support must remain visible.

Functional synthetic checks do not establish biological accuracy, clinical sensitivity, superiority or recovery of every fragment. The historical 27-library campaign belongs to an earlier configuration and retains its failed G0.8 gate. See [validation scope](docs/validacao.md).

The [Gene-In Limited Public Use License v1.0](LICENSE) permits academic evaluation, education and non-commercial research. Redistribution, modification and other restricted uses require prior written permission from the copyright holder. [Third-party terms](THIRD_PARTY_NOTICES.md) apply separately. Cite **Alexsander Groth, Gene-In, version 2.0.2, 2026**, the source commit, databases and parameters; see [CITATION.cff](CITATION.cff) and the [citation guide](docs/citacao.md).

