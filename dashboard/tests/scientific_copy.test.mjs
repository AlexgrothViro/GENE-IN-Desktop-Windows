// SPDX-License-Identifier: GPL-3.0-or-later
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

const read = file => readFileSync(new URL("../../" + file, import.meta.url), "utf8");
const version = JSON.parse(read("RELEASE.json")).software_version;

test("Os três relatórios identificam o programa e explicitam os limites de interpretação", () => {
  for (const file of ["scripts/evidence/export_evidence.py", "scripts/evidence/summarize_batch.py", "scripts/pipeline/report_minimal.sh"]) {
    const source = read(file);
    assert.ok(source.includes("Aplicativo 0.2.1 · Motor incorporado " + version), file);
    assert.doesNotMatch(source, /# Gene-In 2\.0 — relatório|# Summary –/);
    for (const phrase of ["Em espera", "Em desenvolvimento", "revisão humana", "não exclui a presença do alvo"]) {
      assert.ok(source.includes(phrase), file + " / " + phrase);
    }
  }
});

test("Terminologia e estados de medida permanecem explícitos no guia e na interface", () => {
  const guide = read("docs/leitura-dos-resultados.md");
  for (const term of ["denominador", "NOT_EVALUATED", "DETECTED", "contagem nula", "revisão humana"]) {
    assert.ok(guide.includes(term), term);
  }
  for (const file of ["README.md", "docs/README.md", "docs/COMECAR.md"]) {
    assert.ok(read(file).includes("leitura-dos-resultados.md"), file);
  }
  const form = read("dashboard/js/operational.js");
  for (const field of ["Identificador da amostra", "Arquivo de leituras R1 (FASTQ)", "Arquivo de leituras R2 (FASTQ)", "Função da amostra no experimento"]) {
    assert.ok(form.includes(field), field);
  }
});
