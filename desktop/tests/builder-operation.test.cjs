// SPDX-License-Identifier: GPL-3.0-or-later
// Installing or updating the optional Gene-In Builder is an active operation like the
// preparation: progress in the log, a working Cancel button and a specific warning on close.
// Achados #8, #14 e #22 do parecer de 10/12/2026.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const os=require('node:os');
const path=require('node:path');
const {WslRuntime,quitPrompt,wslFailure}=require('../wsl.cjs');

async function builderRuntime(t){
  const dir=await fs.mkdtemp(path.join(os.tmpdir(),'genein-builder-op-'));
  t.after(()=>fs.rm(dir,{recursive:true,force:true}));
  const logs=[];
  const runtime=new WslRuntime(dir,'archive',path.join(__dirname,'../linux'),text=>logs.push(text));
  await runtime.load();
  Object.assign(runtime.state,{ready:true,source:'/home/genein/apps/'+'a'.repeat(64),bundle:'/home/genein/runtimes/'+'b'.repeat(64)});
  runtime.owned=async()=>{};
  runtime.status=async()=>({ready:true});
  return {runtime,logs};
}

test('the Builder installation runs as a cancellable operation and reports its progress',async t=>{
  const {runtime,logs}=await builderRuntime(t);
  const calls=[];let release,cancelled=false;
  runtime.exec=async(args,options={})=>{
    calls.push({args,options});
    if(args[0]==='setsid'){
      (options.onLog||runtime.log)('[INFO] Preparando o ambiente separado do Gene-In Builder.\n');
      await new Promise(resolve=>{release=resolve;});
      if(cancelled){const error=new Error('Instalação do Gene-In Builder cancelada.');error.code=130;throw error;}
      return '';
    }
    if(args[0]==='bash'&&args.includes(runtime.builderOperation)){cancelled=true;release();return '';}
    return '';
  };
  const install=runtime.installBuilder();
  for(let turn=0;!release&&turn<400;turn++)await new Promise(resolve=>setTimeout(resolve,5));
  assert.equal(runtime.activity,'builder');
  assert.ok(logs.some(text=>/Preparando o ambiente separado do Gene-In Builder/.test(text)),'progress reaches the log');
  const script=calls.find(call=>call.args[0]==='setsid');
  assert.deepEqual(script.args.slice(0,4),['setsid','--wait','bash','-s']);
  assert.deepEqual(script.args.slice(5),[runtime.state.source,runtime.state.bundle,runtime.builderOperation]);
  const operation=runtime.builderOperation;
  assert.match(operation,/^[a-f0-9-]{36}$/);

  const answer=await runtime.cancelPrepare();
  assert.match(answer.message,/instalação do Gene-In Builder/i);
  const cancel=calls.find(call=>call.args.includes(operation)&&call.args[0]==='bash');
  assert.equal(cancel.options.root,true);
  assert.deepEqual(cancel.args.slice(-2),[operation,runtime.state.bundle]);
  const result=await install;
  assert.equal(result.cancelled,true);
  assert.match(result.message,/cancelada/);
  assert.equal(runtime.activity,null);
  assert.equal(runtime.busy,false);
  assert.match((await runtime.cancelPrepare()).message,/Não há preparação/);
});

test('known installer refusals reach the screen as their single message',async t=>{
  const {runtime}=await builderRuntime(t);
  runtime.exec=async args=>{
    if(args[0]!=='setsid')return '';
    const error=new Error('[INFO] Preparando…\ncritical libmamba Could not resolve host\nNão foi possível baixar os pacotes do Gene-In Builder. Verifique a conexão com a internet e tente de novo; o ambiente principal do Gene-In não foi alterado.\n');
    error.code=5;throw error;
  };
  await assert.rejects(runtime.installBuilder(),error=>error.message.startsWith('Não foi possível baixar os pacotes do Gene-In Builder')&&!/libmamba/.test(error.message));
  assert.equal(runtime.busy,false);
});

test('an outdated Builder is a valid state of the check',async t=>{
  const {runtime}=await builderRuntime(t);
  runtime.exec=async()=>JSON.stringify({state:'outdated',version:'1.0.2',expected_version:'1.1.1',message:'Atualizar montador Gene-In Builder…'});
  assert.equal((await runtime.builderStatus()).state,'outdated');
});

test('closing the window names the operation in progress',()=>{
  const builder=quitPrompt('builder');
  assert.match(builder.message,/instalação do montador Gene-In Builder/);
  assert.deepEqual(builder.buttons,['Aguardar','Cancelar a instalação do Builder']);
  assert.equal(builder.cancellable,true);
  assert.deepEqual(quitPrompt('prepare').buttons,['Aguardar','Solicitar cancelamento da preparação']);
  const backup=quitPrompt('backup');
  assert.deepEqual(backup.buttons,['Aguardar']);
  assert.equal(backup.cancellable,false);
  assert.doesNotMatch(backup.message,/preparação/);
});

test('main asks the runtime which operation is running before quitting',async()=>{
  const main=await fs.readFile(path.join(__dirname,'../main.cjs'),'utf8');
  assert.match(main,/quitPrompt\(runtime\.activity\)/);
  assert.doesNotMatch(main,/Há uma preparação ou backup em andamento/);
});

test('a WSL timeout explains wsl --shutdown and its effect on other distributions',()=>{
  const failure=wslFailure('Wsl/Service/CreateInstance/HCS_E_CONNECTION_TIMEOUT',undefined,'timeout');
  assert.equal(failure.phase,'wsl-timeout');
  assert.match(failure.message,/Verificar novamente/);
  assert.match(failure.message,/wsl --shutdown/);
  assert.match(failure.message,/outras distribuições/);
});

test('setup screen: one Builder label, update state, active operation and one diagnostic button',async()=>{
  const html=await fs.readFile(path.join(__dirname,'../ui/setup.html'),'utf8');
  const script=await fs.readFile(path.join(__dirname,'../ui/setup.js'),'utf8');
  assert.match(html,/<button id="install-builder">Instalar montador Gene-In Builder…<\/button>/);
  assert.match(script,/Atualizar montador Gene-In Builder…/);
  assert.match(script,/Instalar montador Gene-In Builder…/);
  assert.doesNotMatch(html+script,/montador Builder/);
  assert.equal([...html.matchAll(/>Salvar diagnóstico</g)].length,1,'one Salvar diagnóstico button');
  // The installation uses the same active-operation path as the preparation: Cancel works, log feeds the status.
  const handler=script.slice(script.indexOf("$('install-builder').onclick"));
  assert.match(handler.slice(0,handler.indexOf('});')),/operation = 'builder'/);
  assert.match(script,/\$\('cancel-prepare'\)\.disabled = !operation;/);
  assert.match(script,/\$\('recheck'\)\.classList\.toggle\('primary', failed\)/);
  // Job states are shown in Portuguese.
  assert.doesNotMatch(script,/\$\{job\.status\}:/);
});
