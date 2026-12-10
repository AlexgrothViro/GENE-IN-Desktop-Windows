// SPDX-License-Identifier: GPL-3.0-or-later
// Opening the panel through a slow WSL, and a new version that does not come up.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const os=require('node:os');
const path=require('node:path');
const {WslRuntime,waitForBackend}=require('../wsl.cjs');
const distro='GeneIn-Desktop-12345678';

function slowRead(){const error=new Error('wsl.exe não respondeu em 5 s. ');error.timedOut=true;return error;}
function clock(){let time=0;return {now:()=>time,pause:async ms=>{time+=ms;}};}

test('one slow read of the ready file is retried and the panel opens',async()=>{
  const reads=[slowRead(),slowRead(),'http://127.0.0.1:8765/'];
  const result=await waitForBackend({...clock(),stderr:()=>'',failure:()=>null,
    read:async()=>{const next=reads.shift();if(next instanceof Error)throw next;return next;},
    check:async url=>({url})});
  assert.deepEqual(result,{url:'http://127.0.0.1:8765/'});
});

test('several reads in a row without answer stop with the WSL diagnosis',async()=>{
  let reads=0;
  await assert.rejects(waitForBackend({...clock(),stderr:()=>'',failure:()=>null,
    read:async()=>{reads++;throw slowRead();},check:async()=>null}),/não respondeu em 5 s/);
  assert.equal(reads,3);
});

test('an answer between slow reads resets the count',async()=>{
  const reads=[slowRead(),slowRead(),new Error('cat: arquivo ausente'),slowRead(),slowRead(),'http://127.0.0.1:8765/'];
  const result=await waitForBackend({...clock(),stderr:()=>'',failure:()=>null,
    read:async()=>{const next=reads.shift();if(next instanceof Error)throw next;return next;},check:async url=>url});
  assert.equal(result,'http://127.0.0.1:8765/');
});

test('the service timeout code stops at once',async()=>{
  await assert.rejects(waitForBackend({...clock(),stderr:()=>'Wsl/Service/CreateInstance/HCS_E_CONNECTION_TIMEOUT',failure:()=>null,
    read:async()=>{throw new Error('não deveria ler');},check:async()=>null}),/HCS_E_CONNECTION_TIMEOUT/);
  let reads=0;
  await assert.rejects(waitForBackend({...clock(),stderr:()=>'',failure:()=>null,
    read:async()=>{reads++;throw new Error('Erro HCS_E_CONNECTION_TIMEOUT');},check:async()=>null}),/HCS_E_CONNECTION_TIMEOUT/);
  assert.equal(reads,1);
});

test('the wait ends after its deadline when the panel never answers',async()=>{
  await assert.rejects(waitForBackend({...clock(),timeoutMs:120000,stderr:()=>'',failure:()=>null,
    read:async()=>{throw new Error('cat: arquivo ausente');},check:async()=>null}),/O painel não respondeu/);
});

function upgrade({newVersionReady=false}={}){
  const logs=[];
  const runtime=new WslRuntime(os.tmpdir(),path.join(os.tmpdir(),'source.tar'),path.join(__dirname,'../linux'),text=>logs.push(text));
  const oldSource='/home/genein/apps/'+'a'.repeat(64),oldBundle='/home/genein/runtimes/'+'d'.repeat(64);
  runtime.state={schema:1,owner:'00000000-0000-4000-8000-000000000000',distro,ready:true,phase:'ready',
    source:oldSource,bundle:oldBundle,sourceHash:'a'.repeat(64),sessionProtocol:2,dataSchema:1,
    pendingSource:'/home/genein/apps/'+'b'.repeat(64)};
  runtime.save=async()=>{};
  runtime.status=async()=>runtime.state.source===oldSource||newVersionReady?{ready:true}:{ready:false,message:'preflight da versão nova falhou'};
  return {runtime,logs,oldSource,oldBundle};
}
const build=schema=>({environment_id:'c'.repeat(64),data_schema:schema,session_protocol:2});

test('a new version that does not come up gives way to the previous one',async()=>{
  const {runtime,logs,oldSource,oldBundle}=upgrade();
  await assert.rejects(runtime.activate('b'.repeat(64),build(1)),/versão anterior foi reativada.*preflight da versão nova falhou/s);
  assert.equal(runtime.state.source,oldSource);assert.equal(runtime.state.bundle,oldBundle);
  assert.equal(runtime.state.sourceHash,'a'.repeat(64));assert.equal(runtime.state.ready,true);
  assert.ok(logs.some(text=>/versão anterior foi reativada/.test(text)));
});

test('a changed data schema is not rolled back automatically',async()=>{
  const {runtime}=upgrade();
  await assert.rejects(runtime.activate('b'.repeat(64),build(2)),/^Error: preflight da versão nova falhou$/);
  assert.equal(runtime.state.source,'/home/genein/apps/'+'b'.repeat(64));
});

test('a new version that comes up stays active and records the previous one',async()=>{
  const {runtime,oldSource}=upgrade({newVersionReady:true});
  const status=await runtime.activate('b'.repeat(64),build(1));
  assert.equal(status.ready,true);
  assert.equal(runtime.state.source,'/home/genein/apps/'+'b'.repeat(64));
  assert.equal(runtime.state.previous.source,oldSource);
});

test('a rolled back activation keeps the record of the version before it, not the restored one',async()=>{
  const {runtime,oldSource}=upgrade();
  const older={source:'/home/genein/apps/'+'9'.repeat(64),bundle:'/home/genein/runtimes/'+'8'.repeat(64),sourceHash:'9'.repeat(64),sessionProtocol:2,dataSchema:1};
  runtime.state.previous=older;
  await assert.rejects(runtime.activate('b'.repeat(64),build(1)),/versão anterior foi reativada/);
  assert.equal(runtime.state.source,oldSource);
  assert.deepEqual(runtime.state.previous,older,'previous must not point at the version that is active again');
  assert.equal(runtime.state.pendingSource,undefined);
  assert.equal(runtime.state.failedSource,'/home/genein/apps/'+'b'.repeat(64));
});

test('a WSL timeout during the preparation reaches the screen with the timeout guidance',async t=>{
  const fs=require('node:fs/promises');
  const dir=await fs.mkdtemp(path.join(os.tmpdir(),'genein-prepare-timeout-'));
  t.after(()=>fs.rm(dir,{recursive:true,force:true}));
  await fs.writeFile(path.join(dir,'build.json'),JSON.stringify(build(1)));
  const runtime=new WslRuntime(dir,path.join(dir,'source.tar'),path.join(__dirname,'../linux'),()=>{});
  runtime.state={schema:1,owner:'00000000-0000-4000-8000-000000000000',distro,ready:false};
  runtime.save=async()=>{};
  runtime.windowsRestartStatus=async()=>null;
  runtime.probe=async()=>({wsl:true,names:[distro]});
  runtime.checkPrepareSpace=async()=>{};
  runtime.sourceIdentity=async()=>'b'.repeat(64);
  // The ownership check is the first wsl.exe call after the distribution exists (15 s timeout).
  runtime.owned=async()=>{const error=new Error('wsl.exe não respondeu em 15 s. ');error.timedOut=true;throw error;};
  await assert.rejects(runtime.prepare(),error=>/Verificar novamente/.test(error.message)&&/wsl --shutdown/.test(error.message)&&/não respondeu em 15 s/.test(error.message));
  assert.equal(runtime.busy,false);
  assert.equal(runtime.activity,null);
});
