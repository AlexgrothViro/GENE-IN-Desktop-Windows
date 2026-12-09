// SPDX-License-Identifier: GPL-3.0-or-later
// Abre o painel real de um repositório no Chromium (Playwright) e visita execuções.
// Uso: node painel_navegador.js PYTHON RAIZ_LEITOR ROTULO SAIDA RUN_ID...
// ROTULO começando com "desktop" usa o servidor do aplicativo (desktop/linux/server.py);
// os demais usam scripts/ux_dashboard.py. Grava uma captura por execução em SAIDA.
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs');
const [python, root, label, outDir, ...runs] = process.argv.slice(2);
(async () => {
  const ready = `${outDir}/${label}.ready`;
  fs.rmSync(ready, { force: true });
  // O Desktop usa o servidor do aplicativo (desktop/linux/server.py), com o cabeçalho de sessão
  // que o aplicativo Windows envia; o Motor usa o painel próprio (scripts/ux_dashboard.py).
  const desktopApp = label.startsWith('desktop');
  const token = 'a'.repeat(64);
  const workRoot = `${outDir}/work-${label}`;
  fs.rmSync(workRoot, { recursive: true, force: true }); fs.mkdirSync(`${workRoot}/desktop`, { recursive: true });
  const server = desktopApp
    ? spawn(python, [`${root}/desktop/linux/server.py`, '--ready-file', ready], { cwd: root, stdio: ['ignore', 'pipe', 'pipe'],
        env: { ...process.env, GENEIN_DESKTOP_TOKEN: token, GENEIN_WORK_ROOT: workRoot } })
    : spawn(python, [`${root}/scripts/ux_dashboard.py`, '--port', '8741', '--ready-file', ready], { cwd: root, stdio: ['ignore', 'pipe', 'pipe'] });
  let log = '';
  server.stdout.on('data', d => log += d); server.stderr.on('data', d => log += d);
  for (let i = 0; i < 100 && !fs.existsSync(ready); i++) await new Promise(r => setTimeout(r, 200));
  if (!fs.existsSync(ready)) { console.log(JSON.stringify({ label, error: 'servidor não abriu', log })); server.kill(); process.exit(1); }
  const url = fs.readFileSync(ready, 'utf8').trim();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 }, deviceScaleFactor: 1 });
  if (desktopApp) await page.setExtraHTTPHeaders({ 'X-GeneIn-Session': token });
  const problems = [];
  page.on('console', m => { if (m.type() === 'error') problems.push('console: ' + m.text()); });
  page.on('pageerror', e => problems.push('pageerror: ' + e.message));
  page.on('response', r => { if (r.status() >= 400) problems.push(`HTTP ${r.status()} ${r.url().replace(/token=[^&]+/, 'token=…')}`); });
  await page.goto(url, { waitUntil: 'networkidle' });
  const result = { label, runs: [] };
  for (const run of runs) {
    const before = problems.length;
    await page.goto(url.split('#')[0] + `#/results?run=${run}`, { waitUntil: 'networkidle' });
    for (let i = 0; i < 40; i++) {
      await page.waitForTimeout(500);
      const body = await page.locator('main').innerText().catch(() => '');
      if (!/Validando resultados/.test(body)) break;
      await page.getByRole('button', { name: 'Atualizar resultados' }).click().catch(() => {});
      await page.waitForLoadState('networkidle');
    }
    await page.waitForTimeout(800);
    const text = (await page.locator('main').innerText().catch(() => page.locator('body').innerText())).replace(/\s+/g, ' ');
    const pick = (re) => (text.match(re) || [null])[0];
    await page.screenshot({ path: `${outDir}/${label}-${run}.png`, fullPage: true });
    // Download da tabela de fragmentos pela rota do painel (.tsv ou .tsv.gz, conforme o produtor).
    const fragmentDownload = await page.evaluate(async (id) => {
      const r = await fetch(`/api/evidence/artifact?run=${encodeURIComponent(id)}&type=fragment_evidence`);
      return { status: r.status, contentType: r.headers.get('content-type'), disposition: r.headers.get('content-disposition') };
    }, run);
    result.runs.push({
      run,
      fragmentDownload,
      analysisNotFinished: /A análise não concluiu/.test(text),
      unvalidatedFiles: /Arquivos não validados/.test(text),
      invalid: /incompat|inválid|NOT_EVALUABLE|não avaliável/i.test(text),
      excerpt: text.slice(text.indexOf('Atualizar resultados') >= 0 ? text.indexOf('Atualizar resultados') : 0, 2600),
      outcome: pick(/Candidatos para revis[^.]{0,80}|Nenhum candidato[^.]{0,80}|Sem sinal[^.]{0,40}/),
      problems: problems.slice(before),
    });
  }
  console.log(JSON.stringify(result, null, 1));
  await browser.close(); server.kill();
})();
