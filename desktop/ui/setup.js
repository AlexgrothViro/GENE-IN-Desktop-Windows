// SPDX-License-Identifier: GPL-3.0-or-later
const $ = id => document.getElementById(id);
const ACTIVE = ['queued', 'starting', 'running', 'cancelling'];
let busy = false, currentImport = null, preparing = false, stateReady = false, canChooseLocation = false, canPrepare = false, builderInstalled = false;

function buttons() {
  document.querySelectorAll('button').forEach(button => { button.disabled = busy; });
  $('prepare').disabled = busy || !canPrepare;
  $('open').disabled = busy || !stateReady;
  $('import').disabled = busy || Boolean(currentImport);
  $('cancel-import').disabled = !currentImport;
  $('cancel-prepare').disabled = !preparing;
  $('location').disabled = busy || !canChooseLocation;
  $('install-builder').disabled = busy || !stateReady || builderInstalled;
}

async function refresh(showMessage = true) {
  const state = await window.genein.status();
  stateReady = state.ready;
  canPrepare = Boolean(state.wsl && !state.restartPending);
  canChooseLocation = Boolean(state.canChooseLocation);
  if (showMessage) $('status').textContent = state.message;
  // One main action per state: enable WSL, prepare the environment, or open the panel.
  const failed = ['wsl-error', 'runtime-error', 'windows-restart-required'].includes(state.phase);
  $('enable').hidden = !state.canEnableWsl || Boolean(state.restartPending);
  $('enable').classList.toggle('primary', state.phase === 'wsl-unavailable');
  $('prepare').classList.toggle('primary', canPrepare && !state.ready);
  $('open').classList.toggle('primary', Boolean(state.ready));
  $('recheck').hidden = !failed;
  $('save-diagnostic').hidden = !failed;
  $('version').textContent = `Gene-In Desktop ${state.version} · processamento local em WSL2`;
  $('location-status').textContent = state.dataLocation ? 'Local do ambiente e dados: ' + state.dataLocation : '';
  builderInstalled = Boolean(state.builderInstalled);
  $('builder-status').textContent = !state.ready ? ''
    : builderInstalled ? 'Montador Gene-In Builder instalado: escolha-o em Nova análise.'
    : 'Montador Gene-In Builder: opcional, não instalado. Os montadores Velvet, SPAdes e metaSPAdes já estão prontos.';
  $('log').textContent = state.log;
  buttons();
  // A window reopened during an import resumes following and cancelling it.
  if (state.importJob && !currentImport) followImport(state.importJob).catch(error => { $('import-status').textContent = error.message; });
}

async function action(fn) {
  if (busy) return;
  busy = true;
  buttons();
  try {
    const result = await fn();
    if (result?.message) $('status').textContent = result.message;
  } catch (error) {
    $('status').textContent = error.message;
  } finally {
    busy = false;
    await refresh(false).catch(() => {});
    buttons();
  }
}

async function follow(id, target) {
  for (;;) {
    const job = await window.genein.job(id);
    $(target).textContent = `${job.status}: ${(job.output || '').slice(-1200)}`;
    if (!ACTIVE.includes(job.status)) return job;
    await new Promise(resolve => setTimeout(resolve, 1500));
  }
}

async function followImport(id) {
  currentImport = id;
  buttons();
  try {
    await follow(id, 'import-status');
  } finally {
    currentImport = null;
    buttons();
  }
}

$('enable').onclick = () => action(async () => {
  $('status').textContent = 'Habilitando o WSL no Windows… aguarde e confirme os pedidos do Windows.';
  const result = await window.genein.installWsl();
  await refresh();
  return result;
});
$('prepare').onclick = () => action(async () => {
  preparing = true;
  buttons();
  // The first preparation takes many minutes: show that it is working and where to follow it.
  $('status').textContent = 'Preparando o ambiente… a primeira vez pode levar vários minutos. Acompanhe o andamento no diagnóstico abaixo.';
  $('diagnostic').open = true;
  try {
    const state = await window.genein.prepare();
    $('status').textContent = state.message;
    stateReady = state.ready;
  } finally {
    preparing = false;
    buttons();
  }
});
$('recheck').onclick = () => action(async () => {
  $('status').textContent = 'Verificando o WSL e o ambiente…';
  await refresh();
});
$('save-diagnostic').onclick = () => window.genein.saveLog();
$('cancel-prepare').onclick = () => window.genein.cancelPrepare()
  .then(result => { $('status').textContent = result.message; })
  .catch(error => { $('status').textContent = error.message; });
$('open').onclick = () => action(() => window.genein.open());
$('stop-panel').onclick = () => action(() => window.genein.stopPanel());
$('backup').onclick = () => action(() => window.genein.backup());
$('location').onclick = () => action(() => window.genein.chooseLocation());
$('cleanup').onclick = () => action(() => window.genein.cleanup());
$('install-builder').onclick = () => action(async () => {
  $('status').textContent = 'Instalando o montador Builder… o download pode levar alguns minutos. Acompanhe no diagnóstico.';
  $('diagnostic').open = true;
  const result = await window.genein.installBuilder();
  return result.cancelled ? { message: 'Instalação do Builder cancelada.' } : result;
});
$('import').onclick = () => action(async () => {
  const result = await window.genein.importPair($('sample').value.trim(), $('single').checked);
  if (result.cancelled) { $('import-status').textContent = 'Seleção cancelada.'; return; }
  await followImport(result.job_id);
});
$('cancel-import').onclick = () => {
  if (currentImport) window.genein.cancel(currentImport).catch(error => { $('import-status').textContent = error.message; });
};
$('save').onclick = () => window.genein.saveLog();
$('graph').onclick = () => action(async () => {
  const result = await window.genein.graph();
  if (result.cancelled) { $('graph-status').textContent = 'Seleção cancelada.'; return; }
  await follow(result.job_id, 'graph-status');
});
$('data').onclick = () => action(() => window.genein.openData());
window.genein.onLog(text => {
  $('log').textContent = ($('log').textContent + text).slice(-120000);
  $('log').scrollTop = $('log').scrollHeight;
  if (!preparing) return;
  // Keep the latest step visible while the long preparation runs.
  const line = text.split(/\r?\n/).map(part => part.trim()).filter(Boolean).pop();
  if (line) $('status').textContent = 'Preparando o ambiente… ' + line.slice(0, 160);
});
refresh().catch(error => { $('status').textContent = error.message; });
