const $=id=>document.getElementById(id);
let busy=false;
async function refresh(){const state=await window.genein.status();$('status').textContent=state.message;$('open').disabled=!state.ready;$('enable').hidden=Boolean(state.wsl);$('version').textContent=`Gene-In Desktop ${state.version} · processamento local em WSL2`;$('log').textContent=state.log;}
async function action(id,fn){if(busy)return;busy=true;document.querySelectorAll('button').forEach(x=>x.disabled=true);try{const result=await fn();if(result?.message)$('status').textContent=result.message;}catch(error){$('status').textContent=error.message;}finally{busy=false;document.querySelectorAll('button').forEach(x=>x.disabled=false);}}
$('enable').onclick=()=>action('enable',()=>window.genein.installWsl());
$('prepare').onclick=()=>action('prepare',async()=>{const state=await window.genein.prepare();$('status').textContent=state.message;$('open').disabled=!state.ready;});
$('open').onclick=()=>action('open',()=>window.genein.open());
async function follow(id,target){for(;;){const job=await window.genein.job(id);$(target).textContent=`${job.status}: ${(job.output||'').slice(-1200)}`;if(!['queued','starting','running','cancelling'].includes(job.status))return job;await new Promise(r=>setTimeout(r,1500));}}
$('import').onclick=()=>action('import',async()=>{const result=await window.genein.importPair($('sample').value.trim());if(result.cancelled){$('import-status').textContent='Seleção cancelada.';return;}await follow(result.job_id,'import-status');});
$('save').onclick=()=>window.genein.saveLog();
$('graph').onclick=()=>action('graph',async()=>{const result=await window.genein.graph();if(result.cancelled){$('graph-status').textContent='Seleção cancelada.';return;}await follow(result.job_id,'graph-status');});
$('data').onclick=()=>action('data',()=>window.genein.openData());
window.genein.onLog(text=>{$('log').textContent=($('log').textContent+text).slice(-120000);$('log').scrollTop=$('log').scrollHeight;});
refresh().catch(error=>{$('status').textContent=error.message;});
