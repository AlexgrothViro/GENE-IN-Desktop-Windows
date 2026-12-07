# Gene-In Desktop — viral metagenomic analysis on Windows

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/produto-desktop-dark.svg">
  <img alt="Desktop Windows · v0.2.0" src="docs/assets/produto-desktop-light.svg">
</picture>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/status-candidata-dark.svg">
  <img alt="Candidata · ainda não publicada" src="docs/assets/status-candidata-light.svg">
</picture>

Windows application that installs and runs the embedded [Gene-In](https://github.com/AlexgrothViro/Gene-In) engine (`2.1.0+desktop.0.2.0`) inside an isolated WSL2 distribution to recover candidate viral sequences and organize them for human review, where 20–100 bp fragment recovery complements assembly.

[Português](README.md) · [Começar (PT)](docs/COMECAR.md) · [Documentation (PT)](docs/README.md) · [Visual style](docs/ESTILO.md)

## Version status

**Candidate · not yet published** (`Gene-In Desktop 0.2.0`, embedded engine `2.1.0+desktop.0.2.0`).

- **Installer availability:** a verifiable `.exe` installer download for this final commit is **not yet available** (no published release and no Authenticode signature).
- **Software vs. VM/scientific checks:** automated packaging, receipt verification, and setup UI checks with dummy data (engine disabled) pass in software tests; clean Windows VM installation and upgrade acceptance with dummy-data preservation for this installer remain **pending**, and sensitivity/specificity on real biological samples remain unmeasured.

## Get started

**[Começar (Portuguese): install, prepare the environment, and verify startup →](docs/COMECAR.md)**

This guide covers the single Windows application path (installer → Start menu → environment setup → open UI).

## Requirements

- **OS:** Windows 11 x64 (build `22000` or later) with virtualization enabled and internet access for the first setup (existing Ubuntu/Debian WSL distributions are left untouched).
- **Disk:** at least **4 GB free** to start initial setup (warns under **12 GB**; ~**45 GB free** recommended for larger samples and reference databases).
- **Memory:** WSL2 receives half of Windows RAM by default and assembly requires at least **2 GiB free**; **16 GB RAM** on Windows is recommended (`8 GB` for small inputs only).

## Limitations

- Not for clinical diagnosis: similarity alone does not establish biological origin, species, or diagnosis.
- Evaluated on synthetic datasets and dummy UI fixtures only; biological accuracy on real samples has not been measured ([validation scope](docs/validacao.md)).
- No reference databases are bundled; the unsigned installer requires SHA-256 verification and still awaits Windows VM acceptance.

## License and citation

Released under **GNU GPL v3.0 or later** ([LICENSE](LICENSE); third-party notices in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)). Cite the Desktop version (`0.2.0`) and exact Desktop commit recorded in `build_identity.desktop` ([CITATION.cff](CITATION.cff), [docs/citacao.md](docs/citacao.md); no DOI or publication date has been minted yet).
