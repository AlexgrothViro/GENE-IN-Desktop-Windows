<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/gene-in-logo-light.png">
    <img src="assets/gene-in-logo-dark.png" alt="Gene-In" width="420">
  </picture>
</p>

<h3 align="center">Gene-In Desktop</h3>

<p align="center">
  Recovery of candidate viral sequences from sequencing reads, on Windows, with no command line.
</p>

<p align="center">
  <a href="https://github.com/AlexgrothViro/Gene-In-Desktop/releases/latest"><img src="https://img.shields.io/badge/Download-Windows%2011%20x64-2ea44f?style=for-the-badge&logo=windows" alt="Download for Windows"></a>
</p>

<p align="center">
  <a href="https://github.com/AlexgrothViro/Gene-In-Desktop/releases"><img src="https://img.shields.io/github/v/release/AlexgrothViro/Gene-In-Desktop?include_prereleases&label=version" alt="Version"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--or--later-blue" alt="License GPL-3.0-or-later"></a>
  <img src="https://img.shields.io/badge/use-research-orange" alt="Research use">
</p>

<p align="center">
  <a href="README.md">Português</a> ·
  <a href="docs/instalacao.md">Installation</a> ·
  <a href="docs/resultados.md">Reading the results</a> ·
  <a href="docs/solucao-de-problemas.md">Troubleshooting</a> ·
  <a href="#how-to-cite">Citation</a>
</p>

---

> [!IMPORTANT]
> **Beta, for research use.** Gene-In Desktop organizes candidate sequences for **review by a specialist**. It is not a clinical diagnostic tool and does not establish origin or species. So far it has been evaluated on synthetic data only: sensitivity and specificity on real samples have not been measured. See [what has been validated](docs/validacao.md).

> [!NOTE]
> The application interface and the detailed guides are in **Portuguese**. Button names below are given in Portuguese, as they appear on screen, with an English translation.

<!-- SCREENSHOT: replace with a screen of the installed 0.2.0 (environment screen or panel with a result). Suggested width: 900 px. -->
<p align="center">
  <img src="assets/tela-principal.png" alt="Gene-In Desktop screen" width="820">
</p>

## What it does

You choose the FASTQ files of a sample and a database of viral references. Gene-In Desktop:

1. runs **quality control** on the reads (fastp);
2. optionally removes **host** reads (Bowtie2);
3. **assembles** the reads (Velvet, SPAdes, metaSPAdes, the MULTI combination, or the optional Gene-In Builder assembler);
4. **recovers short fragments of 20 to 100 bp** that assembly tends to miss;
5. compares everything against the chosen database (**BLAST**);
6. delivers an **evidence report** per candidate, with sequences ready to export.

Everything runs on your computer. Samples never leave the machine. The internet is used only to set up the environment and to download references from NCBI.

## Installation

### Requirements

| Requirement | Detail |
|---|---|
| **System** | Windows 11 x64 (build 22000 or later) |
| **Memory** | 16 GB of RAM recommended (8 GB is enough for small samples) |
| **Disk** | At least 12 GB free for the environment. Databases and analyses need more: for a sample of 300 thousand read pairs, keep about 45 GB free |
| **Internet** | For the first setup and to download databases |

You do **not** need to install Linux, Python or Conda, or create a WSL account. The application creates and manages its own environment. Other WSL distributions you may have (Ubuntu, Debian…) are left untouched.

### Step by step

1. Download `Gene-In-Desktop-<version>-Windows-x64.exe` from the [releases page](https://github.com/AlexgrothViro/Gene-In-Desktop/releases/latest).
2. Run the installer. The installer is **not digitally signed** yet, so Windows may warn about an "unknown publisher". To run it anyway, click **More info → Run anyway**.
3. Open **Gene-In Desktop** from the Start menu and click the button the screen shows:
   - **Habilitar WSL no Windows** (*Enable WSL on Windows*), if WSL is not active yet. Accept the administrator prompt, restart if Windows asks, and open the application again;
   - **Preparar / reparar Gene-In Desktop** (*Prepare / repair*), to create the environment. The first time, this downloads the tools and may take a while;
   - **Abrir Gene-In** (*Open Gene-In*), once the environment is ready.

<details>
<summary><b>Verify the installer (optional)</b></summary>

Each release publishes a `SHA256SUMS.txt` file. In PowerShell, in the download folder:

```powershell
Get-FileHash -Algorithm SHA256 .\Gene-In-Desktop-0.2.0-Windows-x64.exe
```

The value shown must match the one in `SHA256SUMS.txt` for the same release.
</details>

More details, including where data is stored and how to change the WSL memory limit, are in the [installation guide](docs/instalacao.md) (Portuguese).

## First analysis

1. **Database.** In **Nova análise → Banco viral** (*New analysis → Viral database*), choose a ready profile or **Outro vírus — query NCBI** (*Other virus — NCBI query*) and click **Preparar banco selecionado** (*Prepare selected database*). The installer ships no databases: references are downloaded from NCBI.
2. **Sample.** Select the sample's FASTQ files. For large files, use **Gene-In → Ambiente e importação** (*Environment and import*).
3. **Configuration.** Choose the assembler. If you have the required files, turn on the **competitive panel** and **remapping** under *Verificações adicionais* (*Additional checks*): they enable the higher evidence levels ([how to](docs/decoy-e-remapeamento.md)).
4. **Result.** Check the sample status, the warnings and each candidate's evidence level. Then export the sequences and the provenance.

## Reading the results

Each candidate gets an evidence level. The first three are cumulative: each requires the previous one. The fourth depends only on a record you make:

| Level | What it means |
|---|---|
| **Similarity signal** | The sequence resembles a reference in the database. On its own this is **not enough**: with short fragments it happens by chance, even in samples without the virus |
| **Assigned to reference** | In a panel with competing references (host, contaminants, related viruses), the target reference won, with no tie |
| **Supported by reads** | In addition, remapping found independent reads from the sample on the same stretch (at least 2 molecules and 2 distinct start positions) |
| **External confirmation recorded** | You recorded a laboratory assay (PCR, sequencing). Gene-In stores the record but does not verify the assay |

Without the competitive panel and remapping, all candidates stay at the first level. A sample analysed without an approved negative control is flagged **for review**. The absence of candidates does not prove the virus is absent.

Output files: `candidate_sequences.fa`, `candidate_summary.tsv`, `evidence_report.md` and others ([what each one is](docs/resultados.md)).

## Documentation (Portuguese)

| For | Read |
|---|---|
| Install, update, back up and uninstall | [Instalação](docs/instalacao.md) |
| Reference databases and host | [Bancos](docs/bancos.md) |
| Competitive panel and remapping | [Verificações adicionais](docs/decoy-e-remapeamento.md) |
| Optional Gene-In Builder assembler | [Montador Builder](docs/montador-builder.md) |
| Every file and status | [Resultados](docs/resultados.md) |
| What has and has not been validated | [Validação](docs/validacao.md) |
| Something went wrong | [Solução de problemas](docs/solucao-de-problemas.md) |

## Updating and uninstalling

To update, install the new version over the previous one. Your databases, samples and results are kept.

Uninstalling through Windows removes the application, but the environment and data are preserved. To delete them, see [Instalação → Remoção completa](docs/instalacao.md#remoção-completa).

## Issues and suggestions

- **Error or unexpected behaviour:** open an [issue](https://github.com/AlexgrothViro/Gene-In-Desktop/issues), in English or Portuguese. On the environment screen, use **Salvar diagnóstico** (*Save diagnostics*) and attach the file. Do not attach samples you are not allowed to share.
- **Security flaw:** do not open a public issue. Follow the [security policy](SECURITY.md).

## How to cite

If you use Gene-In Desktop in your work, cite **the application version**, the databases used (source, version and date) and the analysis parameters. Each analysis report includes them in the `build_identity` block. The citation format is in [CITATION.cff](CITATION.cff). GitHub's **Cite this repository** button generates APA or BibTeX.

Gene-In Desktop runs its own engine, derived from [Gene-In](https://github.com/AlexgrothViro/Gene-In) 2.1.0. Cite the Desktop, not the public engine.

## License

Free software under the [GNU GPL v3.0 or later](LICENSE). The source code of each release is attached to that release on the [releases page](https://github.com/AlexgrothViro/Gene-In-Desktop/releases). Third-party components keep their own licenses: see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Databases and reference sequences are subject to the terms of their sources.

<p align="center"><sub>Developed by Alexsander Groth · <a href="https://orcid.org/0009-0000-3766-6293">ORCID</a></sub></p>
