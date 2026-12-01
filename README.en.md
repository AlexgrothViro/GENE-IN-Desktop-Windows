# Gene-In Desktop — viral metagenomic analysis on Windows

[![Desktop Windows](https://github.com/AlexgrothViro/GENE-IN-Desktop-Windows/actions/workflows/desktop.yml/badge.svg)](https://github.com/AlexgrothViro/GENE-IN-Desktop-Windows/actions)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)

[Português](README.md) · [Desktop guide (PT)](docs/desktop/LEIA-ME.md) · [Gene-In engine](https://github.com/AlexgrothViro/GENE-IN-2.0.0) · [Citation](docs/citacao.md)

## What it is

Gene-In Desktop is the Windows installer for [Gene-In](https://github.com/AlexgrothViro/GENE-IN-2.0.0). Gene-In recovers candidate viral sequences from sequencing reads and organizes them for human review. The app opens from the Start menu, in its own window. Underneath, the Gene-In 2.0.2 engine runs in a WSL2 distribution that the app creates and manages itself. Ubuntu, Debian and any other WSL environments already on the computer are left untouched.

Pipeline in short: quality control (fastp) → optional host filtering (Bowtie2) → assembly (Velvet, SPAdes, metaSPAdes, MULTI or the optional Gene-In Builder) → 20–100 bp fragments and read rescue → BLAST against the chosen database → evidence report. Each step is explained in [How it works](https://github.com/AlexgrothViro/GENE-IN-2.0.0#how-it-works). Recovering 20–100 bp fragments complements assembly; it does not replace it.

On top of the engine, the Desktop gives each candidate one of four **graded evidence** levels:

| Level | What was observed |
|---|---|
| `SINAL_POR_SIMILARIDADE` (similarity signal) | An alignment to a database reference. In short mode this also happens by chance: samples without the target produced hundreds of signals at this level |
| `ATRIBUIDO_A_REFERENCIA` (assigned to reference) | The target reference was preferred in the labelled competitive panel, with no tie |
| `SUPORTADO_POR_READS` (read-supported) | Remapping also found at least 2 templates and 2 distinct start positions at the locus. This is an internal convention, not a presence threshold |
| `CONFIRMACAO_EXTERNA_REGISTRADA` (external confirmation recorded) | The user recorded an external assay (PCR or sequencing). Gene-In does not verify that assay |

Without a competitive panel and remapping, candidates stay at the first level. Similarity alone does not establish origin, species or a clinical diagnosis.

## Installation

Requirements: Windows 11 x64 (build 22000 or later), internet for the first setup, and free space on a local disk.

1. Run `Gene-In-Desktop-<version>-Windows-x64.exe`.
2. Open **Gene-In Desktop** from the Start menu. The environment screen shows one action:
   - WSL available → **Preparar / reparar Gene-In Desktop** (set up or repair).
   - WSL missing → **Habilitar WSL no Windows** (enable WSL), then restart if Windows asks.
   - Error → **Verificar novamente** (check again) or **Salvar diagnóstico** (save diagnostic).
3. Click **Abrir Gene-In** (open Gene-In). The dashboard opens inside the app.

No database is bundled. Under **Nova análise → Banco viral** (New analysis → Viral database), pick a profile and click **Preparar banco selecionado** (prepare selected database) to download references from NCBI.

## Status

This is **engineering candidate 0.1.8**. The installer is built and tested in CI. Installation and positive, negative and batch runs were tested on a Windows VM with WSL2. **Still pending:** acceptance on a truly clean Windows (no WSL), institutional proxy networks and a full pass through every optional feature. The scientific limits are those of the engine: so far there are only tests on synthetic data, and sensitivity and specificity on real samples have not been measured yet ([validation](docs/validacao.md)).

## License

Copyright © 2026 Alexsander Groth. Released under the [GNU General Public License v3.0 or later](LICENSE). Third-party components, including Gene-In Builder (MIT), keep their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
