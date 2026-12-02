# Gene-In Desktop — viral metagenomic analysis on Windows

[![Desktop Windows](https://github.com/AlexgrothViro/GENE-IN-Desktop-Windows/actions/workflows/desktop.yml/badge.svg)](https://github.com/AlexgrothViro/GENE-IN-Desktop-Windows/actions)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/License-GPL--3.0--or--later-blue.svg)](LICENSE)

[Português](README.md) · [Desktop guide (PT)](docs/desktop/LEIA-ME.md) · [Gene-In engine](https://github.com/AlexgrothViro/Gene-In) · [Citation](docs/citacao.md)

## What it is

Gene-In Desktop is the Windows installer for [Gene-In](https://github.com/AlexgrothViro/Gene-In). Gene-In recovers candidate viral sequences from sequencing reads and organizes them for human review. The app opens from the Start menu, in its own window. Underneath, the Gene-In engine runs in a WSL2 distribution that the app creates and manages itself. That engine is its own build, **2.1.0+desktop.0.2.0**: it follows the evidence rules of the public 2.1.0 engine and adds the features below, so it is not the same code as the engine repository. Ubuntu, Debian and any other WSL environments already on the computer are left untouched.

Pipeline in short: quality control (fastp) → optional host filtering (Bowtie2) → assembly (Velvet, SPAdes, metaSPAdes, MULTI or the optional Gene-In Builder) → 20–100 bp fragments and read rescue → BLAST against the chosen database → evidence report. Each step is explained in [How it works](https://github.com/AlexgrothViro/Gene-In#how-it-works). Recovering 20–100 bp fragments complements assembly; it does not replace it.

On top of the engine, the Desktop gives each candidate one of four **graded evidence** levels:

| Level | What was observed |
|---|---|
| `SINAL_POR_SIMILARIDADE` (similarity signal) | An alignment to a database reference. In short mode this also happens by chance: samples without the target produced hundreds of signals at this level |
| `ATRIBUIDO_A_REFERENCIA` (assigned to reference) | The target reference was preferred in the labelled competitive panel, with no tie |
| `SUPORTADO_POR_READS` (read-supported) | Remapping also found at least 2 templates and 2 distinct start positions at the locus (values from the active profile, `support`). This is an internal convention, not a presence threshold |
| `CONFIRMACAO_EXTERNA_REGISTRADA` (external confirmation recorded) | The user recorded an external assay (PCR or sequencing). Gene-In does not verify that assay |

Without a competitive panel and remapping, candidates stay at the first level. Similarity alone does not establish origin, species or a clinical diagnosis.

At sample level, a single analysis (no approved negative control in the batch) with candidates stays **for review** (`CANDIDATES_FOR_REVIEW`). A candidate is a locus of at least 20 bp whose best alignment is to the target. A best alignment to the host or a contaminant goes to a separate exploratory block, outside the result. Changes in 0.2.0 are in the [history](CHANGELOG.md).

## Installation

Requirements:

- Windows 11 x64 (build 22000 or later) and internet for the first setup.
- **Disk:** setup refuses under 4 GB free and warns under 12 GB; databases and analyses need more (keep about 45 GB free for a sample of 300,000 read pairs).
- **Memory:** WSL2 gets half of the Windows RAM by default, and assembly needs at least 2 GiB free inside it. We suggest 16 GB of RAM (8 GB works for small samples). To change the WSL limit, set `memory=` in `%UserProfile%\.wslconfig`; the app does not change that file.

**Where to get the installer.** No installer has been published yet. Until candidate 0.2.0 is accepted, it is built by this repository's **Desktop Windows** GitHub Actions workflow (artifact `Gene-In-Desktop-Windows-candidate`, kept for 3 days, with `SHA256SUMS.txt`). The installer is **not signed** (Authenticode), so Windows may warn about an unknown publisher. Before running it, check its hash in PowerShell against `SHA256SUMS.txt` from the same artifact or release:

```powershell
Get-FileHash -Algorithm SHA256 .\Gene-In-Desktop-0.2.0-Windows-x64.exe
```

1. Run `Gene-In-Desktop-<version>-Windows-x64.exe`.
2. Open **Gene-In Desktop** from the Start menu. The environment screen shows one action:
   - WSL available → **Preparar / reparar Gene-In Desktop** (set up or repair).
   - WSL missing → **Habilitar WSL no Windows** (enable WSL), then restart if Windows asks.
   - Error → **Verificar novamente** (check again) or **Salvar diagnóstico** (save diagnostic).
3. Click **Abrir Gene-In** (open Gene-In). The dashboard opens inside the app.

No database is bundled. Under **Nova análise → Banco viral** (New analysis → Viral database), pick a profile and click **Preparar banco selecionado** (prepare selected database) to download references from NCBI.

## Status

This is **engineering candidate 0.2.0**. The installer is built and checked in CI (on every commit; the artifact comes from *Actions → Desktop Windows → Run workflow*). Installation and positive, negative and batch runs were tested on a Windows VM with WSL2 for **candidate 0.1.7** (commit `09ae582`); **this code has not been installed on Windows yet** (test script in [docs/desenvolvimento/desktop/ROTEIRO_TESTE_WINDOWS.md](docs/desenvolvimento/desktop/ROTEIRO_TESTE_WINDOWS.md)). On Linux, the engine and the app server were checked end to end on 01/12/2026. **Still pending:** testing this installer and acceptance on a truly clean Windows (no WSL), institutional proxy networks and a full pass through every optional feature. The scientific limits are those of the engine: so far there are only tests on synthetic data, and sensitivity and specificity on real samples have not been measured yet ([validation](docs/validacao.md)).

## License

Cite Gene-In Desktop with the **Desktop version and the commit of this repository** (the report records both in `build_identity`), the databases and the parameters; see [CITATION.cff](CITATION.cff).

Copyright © 2026 Alexsander Groth. Released under the [GNU General Public License v3.0 or later](LICENSE). Third-party components, including Gene-In Builder (MIT), keep their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
