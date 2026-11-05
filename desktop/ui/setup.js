const $=id=>document.getElementById(id);
let busy=false,currentImport=null,preparing=false,stateReady=false;
function buttons(){document.querySelectorAll('button').forEach(x=>x.disabled=busy);$('open').disabled=busy||!stateReady;$('cancel-import').disabled=!currentImport;$('cancel-prepare').disabled=!preparing;}
async function refresh(showMessage=true){const state=await window.genein.status();stateReady=state.ready;if(showMessage)$('status').textContent=state.message;$('enable').hidden=Boolean(state.wsl);$('version').textContent=`Gene-In Desktop ${state.version} · processamento local em WSL2`;$('log').textContent=state.log;buttons();}
async function action(id,fn){if(busy)return;busy=true;buttons();try{const result=await fn();if(result?.message)$('status').textContent=result.message;}catch(error){$('status').textContent=error.message;}finally{busy=false;await refresh(false).catch(()=>{});buttons();}}
$('enable').onclick=()=>action('enable',async()=>{const result=await window.genein.installWsl();await refresh();return result;});
$('prepare').onclick=()=>action('prepare',async()=>{preparing=true;buttons();try{const state=await window.genein.prepare();$('status').textContent=state.message;stateReady=state.ready;}finally{preparing=false;buttons();}});
$('cancel-prepare').onclick=()=>window.genein.cancelPrepare().then(result=>{$('status').textContent=result.message;}).catch(error=>{$('status').textContent=error.message;});
$('open').onclick=()=>action('open',()=>window.genein.open());
$('stop-panel').onclick=()=>action('stop-panel',()=>window.genein.stopPanel());
$('backup').onclick=()=>action('backup',()=>window.genein.backup());
async function follow(id,target){for(;;){const job=await window.genein.job(id);$(target).textContent=`${job.status}: ${(job.output||'').slice(-1200)}`;if(!['queued','starting','running','cancelling'].includes(job.status))return job;await new Promise(r=>setTimeout(r,1500));}}
$('import').onclick=()=>action('import',async()=>{const result=await window.genein.importPair($('sample').value.trim(),$('single').checked);if(result.cancelled){$('import-status').textContent='Seleção cancelada.';return;}currentImport=result.job_id;$('cancel-import').disabled=false;try{await follow(result.job_id,'import-status');}finally{currentImport=null;$('cancel-import').disabled=true;}});
$('cancel-import').onclick=()=>{if(currentImport)window.genein.cancel(currentImport).catch(error=>{$('import-status').textContent=error.message;});};
$('save').onclick=()=>window.genein.saveLog();
$('graph').onclick=()=>action('graph',async()=>{const result=await window.genein.graph();if(result.cancelled){$('graph-status').textContent='Seleção cancelada.';return;}await follow(result.job_id,'graph-status');});
$('data').onclick=()=>action('data',()=>window.genein.openData());
window.genein.onLog(text=>{$('log').textContent=($('log').textContent+text).slice(-120000);$('log').scrollTop=$('log').scrollHeight;});
refresh().catch(error=>{$('status').textContent=error.message;});
