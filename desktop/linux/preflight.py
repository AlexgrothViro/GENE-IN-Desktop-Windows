# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only desktop dependency contract, not validation of a sample or database."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

# Keep the mandatory system contract of scripts/ops/check_env.sh intact.
SYSTEM_TOOLS = ('bash', 'gcc', 'make', 'dos2unix', 'python3', 'git')
PREFIX_TOOLS = ('python', 'blastn', 'makeblastdb', 'blastdbcmd', 'bowtie2',
                'bowtie2-build', 'samtools', 'fastp', 'velveth', 'velvetg',
                'spades.py', 'metaspades.py', 'mafft')


def check(source, bundle):
    source, bundle = Path(source), Path(bundle)
    binary = bundle / 'env/bin'
    env = dict(os.environ, PATH=str(binary) + os.pathsep + os.environ.get('PATH', ''))
    errors, tools = [], {}
    for name in SYSTEM_TOOLS + PREFIX_TOOLS:
        found = shutil.which(name, path=env['PATH']) if name in SYSTEM_TOOLS else str(binary / name)
        if not found or not os.path.isfile(found) or not os.access(found, os.X_OK):
            errors.append('Ferramenta obrigatória ausente: ' + name)
        else:
            tools[name] = found
    if not any(os.access(binary / name, os.X_OK) and (binary / name).is_file()
               for name in ('iqtree', 'iqtree2', 'iqtree3')):
        errors.append('IQ-TREE ausente.')
    for relative in ('scripts/ops/check_env.sh', 'scripts/pipeline/run.sh', 'desktop/linux/server.py'):
        if not (source / relative).is_file():
            errors.append('Arquivo obrigatório ausente: ' + relative)
    # Version commands must really start, catching broken executables/shared libraries.
    # Never substitute fake binaries to get past the upstream environment guard.
    for name in ('gcc', 'git'):
        if name not in tools:
            continue
        try:
            result = subprocess.run([tools[name], '--version'], env=env, capture_output=True,
                                    text=True, timeout=10, check=True)
            if not result.stdout.strip():
                errors.append('Versão indisponível: ' + name)
        except (OSError, subprocess.SubprocessError, UnicodeError) as error:
            errors.append('Falha ao executar ' + name + ': ' + str(error))
    return {'schema': 1, 'scope': 'desktop-dependencies', 'ready': not errors,
            'errors': errors, 'tools': tools,
            'message': ('Dependências verificadas. Entradas, banco e análise serão validados por execução.'
                        if not errors else 'Prepare/Repare o ambiente: ' + '; '.join(errors))}


def dashboard_status(status, report):
    """Preserve upstream fields while including the desktop mandatory contract."""
    result = dict(status)
    tools = {tool['name']: dict(tool) for tool in status.get('tools', [])}
    for name in SYSTEM_TOOLS + PREFIX_TOOLS:
        found = report['tools'].get(name)
        tools[name] = {**tools.get(name, {}), 'name': name, 'group': 'desktop',
                       'required': True, 'present': bool(found), 'path': found}
    result['tools'] = list(tools.values())
    result['required_missing'] = sorted(set(status.get('required_missing', [])) |
                                       {name for name, tool in tools.items()
                                        if tool.get('required') and not tool.get('present')})
    result['ok'] = bool(status.get('ok')) and report['ready']
    result['desktop_dependencies'] = report
    result['summary'] = report['message'] if not report['ready'] else status.get('summary', report['message'])
    result['readiness_scope'] = 'dependencies-only; sample/database validated per run'
    return result


if __name__ == '__main__':
    result = check(*sys.argv[1:])
    print(json.dumps(result, ensure_ascii=False))
    sys.exit(0 if result['ready'] else 2)
