# Contributing to Gene-In Desktop

Thank you for helping. Gene-In is research software: changes must keep results traceable and must not claim more than was measured.

## Development documentation

[Contributor guide](docs/desenvolvimento/README.md) · [Architecture](docs/desenvolvimento/arquitetura.md) · [Tests](docs/desenvolvimento/guia-de-desenvolvimento.md) · [Editorial and visual conventions](docs/desenvolvimento/ESTILO.md)

## Reporting problems

- **Bugs and questions:** open a [GitHub issue](https://github.com/AlexgrothViro/GENE-IN-Desktop-Windows/issues). Include the Desktop version, the diagnostic saved with **Salvar diagnóstico**, what you clicked and the run's `execution.json`. Do not attach patient or unpublished data.
- **Security problems:** do not open a public issue; see [SECURITY.md](SECURITY.md).

## Proposing changes

1. Fork the repository and create a branch from `main`.
2. Install the development environment and run the tests:

   ```bash
   python -m pip install --no-build-isolation -e '.[dev]'
   make test
   cd desktop && npm ci && npm test
   ```

   Tests that need BLAST+, Bowtie2, fastp or Velvet are skipped when the tools are missing; the CI runs them.
3. Keep each pull request to one topic. Explain what changed, why, and how you checked it.
4. Changes to `desktop/linux/prepare.sh`, the bundle installers or `bundle/verify_environment.py` must update the hashes in `desktop/environment-recipe.json` (and its `version` when the installed dependencies change).
5. New code carries the header `SPDX-License-Identifier: GPL-3.0-or-later`. By contributing you agree that your contribution is licensed under the [GPL-3.0-or-later](LICENSE).

## Scientific rules

- Do not change thresholds, profiles or the files listed in `scripts/tests/fixtures/b1_reference/scientific_configuration_sha256.json` without a documented scientific decision; the tests guard them on purpose.
- Report rates as `x/y (z%)`, separate what was measured from what is inferred, and never present a candidate as a diagnosis.
- Synthetic tests show that code paths work; do not describe them as sensitivity or specificity.

Everyone taking part follows the [Code of Conduct](CODE_OF_CONDUCT.md).

---

**Português:** relate problemas nas [issues](https://github.com/AlexgrothViro/GENE-IN-Desktop-Windows/issues) com a versão, a saída de `test-env` e o `execution.json`; problemas de segurança vão por [SECURITY.md](SECURITY.md). Para propor mudanças, faça um fork, rode `make test` e abra um pull request com um tema só. Não mude limiares nem perfis científicos sem decisão documentada.
