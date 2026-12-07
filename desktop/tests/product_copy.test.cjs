// SPDX-License-Identifier: GPL-3.0-or-later
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');

const ROOT=path.resolve(__dirname,'../..');
const read=(relative)=>fs.readFileSync(path.join(ROOT,relative),'utf8');

test('product copy presents metagenomic analysis as the product and short fragments as complementary',()=>{
  const setup=read('desktop/ui/setup.html');
  const dashboard=read('dashboard/js/operational.js');
  const readme=read('README.md');
  const guide=read('docs/desktop/LEIA-ME.md');

  assert.match(setup,/Análise metagenômica viral/);
  assert.match(setup,/Evidência graduada/);
  assert.match(setup,/Recuperação de fragmentos curtos é complementar/);
  assert.match(setup,/não são diagnóstico clínico/);
  assert.match(setup,/precisa de internet/);
  assert.match(setup,/espaço livre para o ambiente e arquivos temporários/);
  assert.match(setup,/Corrija a pendência indicada e clique novamente/);

  assert.match(dashboard,/Análise metagenômica viral com evidência graduada/);
  assert.match(dashboard,/A recuperação de fragmentos curtos é complementar/);
  assert.match(dashboard,/não têm finalidade clínica/);
  assert.match(dashboard,/Banco viral/);
  assert.match(dashboard,/Preparar banco selecionado/);
  assert.match(dashboard,/Bancos não acompanham o pacote/);
  assert.match(dashboard,/não importa arquivos FASTA locais/);
  assert.doesNotMatch(dashboard,/Recuperação de sequências candidatas para revisão/);

  assert.match(readme,/^# Gene-In Desktop$/m);
  assert.match(readme,/Aplicativo Windows para triagem metagenômica viral/);
  assert.match(readme,/fragmentos de 20–100 pb complementar à montagem/);
  assert.match(readme,/não estabelece origem, espécie ou diagnóstico/);

  assert.match(guide,/análise metagenômica viral/);
  assert.doesNotMatch(guide,/identificação viral/);
  assert.match(guide,/recuperação de fragmentos curtos é complementar/);
  assert.match(guide,/não constituem diagnóstico clínico/);
  assert.match(guide,/Nova análise → Banco viral/);
  assert.match(guide,/Preparar banco selecionado/);
  assert.match(guide,/não importa um arquivo FASTA local/);
  assert.match(guide,/candidata de engenharia 0\.2\.0/);
});

test('every element id on the setup screen is unique',()=>{
  // A merge once kept two button rows; getElementById then picks the stale one.
  const ids=[...read('desktop/ui/setup.html').matchAll(/\bid="([^"]+)"/g)].map(match=>match[1]);
  const repeated=ids.filter((id,index)=>ids.indexOf(id)!==index);
  assert.deepEqual(repeated,[]);
});
