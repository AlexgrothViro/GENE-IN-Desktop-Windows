# SPDX-License-Identifier: GPL-3.0-or-later
"""Repeatable native importer volume check using only artificial FASTQ records."""
import argparse
import contextlib
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile

repo = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(repo/'desktop/linux'))
from import_job import import_sample

parser = argparse.ArgumentParser()
parser.add_argument('--bytes', type=int, default=544320000)
args = parser.parse_args()
with tempfile.TemporaryDirectory(prefix='genein-volume-') as directory:
    root = Path(directory)
    (root/'scripts/lib').mkdir(parents=True)
    (root/'scripts/lib/input_validation.py').symlink_to(repo/'scripts/lib/input_validation.py')
    source = root/'artificial.fastq'
    record = b'@artificial\n'+b'A'*1000+b'\n+\n'+b'I'*1000+b'\n'
    with source.open('wb') as writer:
        for _ in range(max(1, args.bytes//len(record))):
            writer.write(record)
    with contextlib.redirect_stdout(io.StringIO()):
        import_sample(root,'volume',[source])
    output = root/'data/raw/volume.fastq.gz'
    def sha(stream):
        value = hashlib.sha256()
        for block in iter(lambda: stream.read(4*1024**2), b''):
            value.update(block)
        return value.hexdigest()
    with source.open('rb') as reader, gzip.open(output,'rb') as copied:
        assert sha(reader) == sha(copied)
    assert not list((root/'data/raw').glob('.desktop-import-*'))
    print(json.dumps({'status':'PASS','artificial_fastq_bytes':source.stat().st_size,'output_bytes':output.stat().st_size,'integrity':'verified','remaining_staging':False}))
