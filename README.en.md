# Gene-In Desktop

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/produto-desktop-dark.svg">
  <img alt="Desktop Windows · v0.2.1" src="docs/assets/produto-desktop-light.svg" width="236" height="24">
</picture>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/status-candidate-dark.svg">
  <img alt="Candidate · not yet published" src="docs/assets/status-candidate-light.svg" width="240" height="24">
</picture>

Windows application that runs the embedded Gene-In engine (`2.1.1+desktop.0.2.1`) in its own WSL2 environment. It organizes candidate sequences for human review and includes a 20–100 bp search path that complements assembly.

## Version status

**Candidate · not yet published** (`0.2.1`). A verifiable final installer is unavailable. Clean installation and upgrade with data preservation still require acceptance testing on Windows VMs with the final installer.

## Get started

**[Get started on Windows (Portuguese)](docs/COMECAR.md)**. The guide describes the intended path from the installer through the Start menu and environment setup to opening the dashboard.

[Português](README.md) · [Documentation](docs/README.md) · [Interpreting results](docs/leitura-dos-resultados.md) · [Scientific limitations](docs/validacao.md)

## Requirements

- **System.** Windows 11 x64 (build `22000` or later), virtualization enabled and internet access for initial setup.
- **Disk.** At least **4 GB free** to start setup, with a warning below **12 GB**. Allow about **45 GB** for larger samples and reference databases.
- **Memory.** **16 GB RAM** on Windows is recommended. Assembly requires at least **2 GiB free** in WSL2.

## Limitations

**Pending review.** Genome coverage, specificity across regions and controls with zero support remain under review. Treat `DETECTED` as a candidate for human review.

**In development.** Remapping and competitive comparison (decoy) remain optional and experimental. See the [reporting guide in Portuguese](docs/leitura-dos-resultados.md) and the [known limitations in Portuguese](docs/validacao.md#pendências-de-interpretação).

- Packaging, receipts and the setup interface with dummy data were covered by software checks. The historical Windows VM test with WSL2 used `0.1.7`. See the [validation record](docs/validacao.md).
- Synthetic tests cover specific scenarios. Recovery of 20–100 bp fragments, sensitivity and specificity in real samples remain unmeasured for this candidate. Outputs support research screening and human review. Similarity alone cannot establish origin, species or diagnosis.
- Reference databases are prepared separately. The [optional bundled Builder](docs/desktop/MONTADOR-BUILDER.md) is `1.1.2`.

## License and citation

[GNU General Public License v3.0 or later](LICENSE). See the [third-party notices](THIRD_PARTY_NOTICES.md), including the optional Builder's MIT license.

Cite Desktop `0.2.1` and the commit recorded in `build_identity.desktop`. See the [citation guide](docs/citacao.md) and [CITATION.cff in the Git source](CITATION.cff).
