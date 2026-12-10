# SPDX-License-Identifier: GPL-3.0-or-later
"""Log da análise com o Gene-In Builder mostra o nome legível (paridade com o Motor).

O log aparece em Acompanhar; o valor gravado (ASSEMBLER=builder) continua cru no
metadado. Opt-in: precisa de um Gene-In Builder instalado em GENEIN_BUILDER_REAL_BIN
e das ferramentas do pipeline. Leituras sintéticas de semente fixa; não mede sensibilidade.
"""
from __future__ import annotations

import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ("bash", "flock", "fastp", "megahit", "minimap2", "blastn", "makeblastdb", "blastdbcmd", "blastdb_aliastool")
SEED = 20261210


@unittest.skipUnless(os.environ.get("GENEIN_BUILDER_REAL_BIN") and all(shutil.which(tool) for tool in TOOLS),
                     "Gene-In Builder real ou ferramentas do pipeline ausentes")
class BuilderPipelineLogTest(unittest.TestCase):
    def test_log_names_the_gene_in_builder(self):
        sys.path.insert(0, str(ROOT / "scripts/evidence"))
        from promote_blast_database import promote
        work = Path(tempfile.mkdtemp(prefix="genein-builder-log-"))
        self.addCleanup(shutil.rmtree, work, True)
        rng = random.Random(SEED)
        reference = "".join(rng.choices("ACGT", k=2000))
        fasta = work / "reference.fa"
        fasta.write_text(f">fixture_ref\n{reference}\n", encoding="ascii")
        complement = str.maketrans("ACGT", "TGCA")
        r1, r2 = work / "R1.fastq", work / "R2.fastq"
        with r1.open("w") as left, r2.open("w") as right:
            for index, start in enumerate(range(0, 1650, 10)):
                first = reference[start:start + 150]
                second = reference[start + 150:start + 300].translate(complement)[::-1]
                left.write(f"@pair{index}/1\n{first}\n+\n{'I' * len(first)}\n")
                right.write(f"@pair{index}/2\n{second}\n+\n{'I' * len(second)}\n")
        bank = work / "bank" / "reference"
        bank.parent.mkdir()
        with tempfile.TemporaryDirectory(prefix="build-", dir=work) as temporary:
            subprocess.run(["makeblastdb", "-in", str(fasta), "-dbtype", "nucl", "-parse_seqids", "-title", "log",
                            "-out", str(Path(temporary) / "database")], check=True, stdout=subprocess.DEVNULL)
            staging = Path(tempfile.mkdtemp(prefix=".staging-", dir=bank.parent))
            for path in Path(temporary).iterdir():
                shutil.copy2(path, staging / path.name)
        promote(staging, bank, fasta, "blastdbcmd", "blastdb_aliastool",
                Path(str(bank) + ".db-manifest.json"), build_name="database")
        empty = work / "empty.env"
        empty.touch()
        (work / "run").mkdir()
        env = {**os.environ, "GENEIN_WORK_ROOT": str(work / "run"), "GENEIN_CONFIG_FILE": str(empty),
               "BLAST_DB": str(bank), "HOST_FILTER_ENABLED": "false", "SAMPLE_R1": str(r1), "SAMPLE_R2": str(r2),
               "GENEIN_BUILDER_BIN": os.environ["GENEIN_BUILDER_REAL_BIN"], "PYTHONDONTWRITEBYTECODE": "1"}
        result = subprocess.run(["bash", str(ROOT / "scripts/pipeline/run.sh"), "--sample", "rotulo",
                                 "--analysis-profile", "default", "--assembler", "builder", "--threads", "1"],
                                cwd=ROOT, env=env, capture_output=True, text=True, timeout=900)
        text = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, text[-3000:])
        self.assertIn("Montador: Gene-In Builder", text)
        self.assertNotIn("Montador: builder", text)
        metadata = (work / "run/data/assemblies/rotulo_assembly/assembly_metadata.env").read_text()
        self.assertIn('ASSEMBLER_REQUESTED="builder"', metadata)


if __name__ == "__main__":
    unittest.main()
