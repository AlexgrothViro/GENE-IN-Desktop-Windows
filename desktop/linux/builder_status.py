# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only readiness check shared by Windows setup and the local dashboard."""
import json
import os
from pathlib import Path
import subprocess
import sys


def builder_status(bundle):
    from scripts.pipeline.assemblers.builder_adapter import (
        EXPECTED_VERSION, SUPPORTED_VERSIONS, VERSION_RE, builder_environment,
    )

    prefix = Path(bundle) / 'builder-env'
    binary = prefix / 'bin/genein-builder'
    result = {'expected_version': EXPECTED_VERSION, 'version': None}
    if not prefix.exists():
        return {**result, 'state': 'missing',
                'message': 'O Gene-In Builder é opcional. Clique em Instalar Builder para usar a versão incluída no Desktop.'}
    if not binary.is_file() or not os.access(binary, os.X_OK):
        return {**result, 'state': 'incomplete',
                'message': 'A instalação do Builder está incompleta. Clique em Instalar Builder para repará-la.'}

    command = [str(binary)]
    try:
        check = subprocess.run([*command, '--version'], capture_output=True, text=True,
                               errors='replace', env=builder_environment(command), timeout=8)
        match = (VERSION_RE.search(check.stdout) or VERSION_RE.search(check.stderr)) if check.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        match = None
    if match is None:
        return {**result, 'state': 'unverified',
                'message': 'Não foi possível verificar a versão do Builder. Clique em Instalar Builder para reparar a instalação.'}

    version = match.group(1)
    result['version'] = version
    if version not in SUPPORTED_VERSIONS:
        return {**result, 'state': 'incompatible',
                'message': (f'Builder {version} incompatível com este Desktop. '
                            f'Clique em Instalar Builder para usar a versão incluída ({EXPECTED_VERSION}).')}
    if not (prefix / '.builder-ready').is_file() or not all(
        (prefix / 'bin' / name).is_file() and os.access(prefix / 'bin' / name, os.X_OK)
        for name in ('minimap2', 'megahit')
    ):
        return {**result, 'state': 'incomplete',
                'message': 'A instalação do Builder está incompleta. Clique em Instalar Builder para repará-la.'}
    return {**result, 'state': 'ready',
            'message': f'Gene-In Builder {version} instalado. Escolha-o em Nova análise.'}


if __name__ == '__main__':
    source, bundle = sys.argv[1:]
    sys.path.insert(0, source)
    print(json.dumps(builder_status(bundle)))
