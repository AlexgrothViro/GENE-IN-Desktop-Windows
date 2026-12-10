# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only readiness check shared by Windows setup and the local dashboard."""
import json
import os
from pathlib import Path
import subprocess
import sys


# Same labels as the setup screen (desktop/ui/setup.html and setup.js).
INSTALL_LABEL = 'Instalar montador Gene-In Builder…'
UPDATE_LABEL = 'Atualizar montador Gene-In Builder…'
# States in which an analysis with the Builder can start.
USABLE_STATES = ('ready', 'outdated')


def builder_usable(status):
    return status.get('state') in USABLE_STATES


def builder_status(bundle):
    from scripts.pipeline.assemblers.builder_adapter import (
        EXPECTED_VERSION, SUPPORTED_VERSIONS, VERSION_RE, builder_environment,
    )

    prefix = Path(bundle) / 'builder-env'
    binary = prefix / 'bin/genein-builder'
    result = {'expected_version': EXPECTED_VERSION, 'version': None}
    if not prefix.exists():
        return {**result, 'state': 'missing',
                'message': f'O Gene-In Builder é opcional. Clique em {INSTALL_LABEL} para usar a versão incluída no Desktop.'}
    if not binary.is_file() or not os.access(binary, os.X_OK):
        return {**result, 'state': 'incomplete',
                'message': f'A instalação do Gene-In Builder está incompleta. Clique em {INSTALL_LABEL} para repará-la.'}

    command = [str(binary)]
    try:
        check = subprocess.run([*command, '--version'], capture_output=True, text=True,
                               errors='replace', env=builder_environment(command), timeout=8)
        match = (VERSION_RE.search(check.stdout) or VERSION_RE.search(check.stderr)) if check.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        match = None
    if match is None:
        return {**result, 'state': 'unverified',
                'message': f'Não foi possível verificar a versão do Gene-In Builder. Clique em {INSTALL_LABEL} para reparar a instalação.'}

    version = match.group(1)
    result['version'] = version
    if version not in SUPPORTED_VERSIONS:
        return {**result, 'state': 'incompatible',
                'message': (f'Gene-In Builder {version} incompatível com este Desktop. '
                            f'Clique em {INSTALL_LABEL} para usar a versão incluída ({EXPECTED_VERSION}).')}
    if not (prefix / '.builder-ready').is_file() or not all(
        (prefix / 'bin' / name).is_file() and os.access(prefix / 'bin' / name, os.X_OK)
        for name in ('minimap2', 'megahit')
    ):
        return {**result, 'state': 'incomplete',
                'message': f'A instalação do Gene-In Builder está incompleta. Clique em {INSTALL_LABEL} para repará-la.'}
    if version != EXPECTED_VERSION:
        # Still accepted by the adapter, so analyses keep working; the update is offered, not forced.
        return {**result, 'state': 'outdated',
                'message': (f'Gene-In Builder {version} instalado; este Desktop inclui a versão {EXPECTED_VERSION}. '
                            f'Clique em {UPDATE_LABEL} para atualizar. Até lá, a versão instalada continua disponível.')}
    return {**result, 'state': 'ready',
            'message': f'Gene-In Builder {version} instalado. Escolha-o em Nova análise.'}


if __name__ == '__main__':
    source, bundle = sys.argv[1:]
    sys.path.insert(0, source)
    print(json.dumps(builder_status(bundle)))
