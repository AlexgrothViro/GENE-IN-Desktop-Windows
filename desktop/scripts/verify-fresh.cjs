// SPDX-License-Identifier: GPL-3.0-or-later
// Explicit developer verification: creates a separate, owned WSL distribution.
const path=require('node:path');
const fs=require('node:fs/promises');
const assert=require('node:assert/strict');
const {WslRuntime,run}=require('../wsl.cjs');
const {userDataDir}=require('../locations.cjs');
const here=path.resolve(__dirname,'..');
function closed(child){return new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(new Error('O backend não encerrou após EOF e expiração do heartbeat.')),60000);child.once('close',code=>{clearTimeout(timer);code===0?resolve():reject(new Error('Backend encerrou com código '+code));});});}
(async()=>{
  const reuse=process.argv.includes('--reuse');
  const record=path.join(here,'generated/fresh-state.json');
  const directory=reuse?JSON.parse(await fs.readFile(record,'utf8')).directory:path.join(userDataDir(),'verification-'+Date.now());
  const runtime=new WslRuntime(directory,path.join(here,'generated/source.tar'),path.join(here,'linux'),text=>process.stdout.write(text));
  await runtime.load();
  if(!reuse&&runtime.state.ready)throw new Error('A distribuição escolhida já foi preparada.');
  const previousBundle=runtime.state.bundle;
  const build=JSON.parse(await fs.readFile(path.join(here,'generated/build.json'),'utf8'));
  await runtime.prepare();
  assert.equal(runtime.state.bundle,'/home/genein/runtimes/'+build.environment_id);
  if(process.argv.includes('--require-reuse'))assert.equal(runtime.state.bundle,previousBundle,'Uma mudança só de código/documentação não deve trocar as dependências.');
  assert.equal(await runtime.exec(['stat','-c','%U','/home/genein'],{onLog:()=>{}}),'genein');
  let backend=await runtime.launch();
  let response=await fetch(backend.url+'api/desktop/health',{headers:{'X-GeneIn-Session':backend.token}});
  assert.equal(response.status,200);assert.equal((await response.json()).home,'/home/genein');
  const firstClose=closed(backend.child);
  await fetch(backend.url+'api/desktop/shutdown',{method:'POST',headers:{'X-GeneIn-Session':backend.token}});
  await firstClose;
  await runtime.owned();
  await run('wsl.exe',['--terminate',runtime.state.distro]);
  backend=await runtime.launch();
  response=await fetch(backend.url+'api/desktop/health',{headers:{'X-GeneIn-Session':backend.token}});
  assert.equal(response.status,200);
  const eofClose=closed(backend.child);backend.child.stdin.end();await eofClose;
  const result={directory,distro:runtime.state.distro,bundle:runtime.state.bundle,reuse,dependencies_reused:previousBundle===runtime.state.bundle,home_owner:'genein',launch:'PASS',restart_and_remount:'PASS',stdin_eof_shutdown:'PASS'};
  await fs.writeFile(record,JSON.stringify(result,null,2));
  console.log('FRESH_VERIFICATION',JSON.stringify(result));
})().catch(error=>{console.error(error);process.exitCode=1;});
