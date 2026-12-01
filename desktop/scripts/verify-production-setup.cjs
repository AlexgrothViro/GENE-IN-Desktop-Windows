// SPDX-License-Identifier: GPL-3.0-or-later
'use strict';
// Launch the delivered executable with its unchanged production entry point.
const fs=require('node:fs/promises');
const path=require('node:path');
const assert=require('node:assert/strict');
const http=require('node:http');
const {spawn}=require('node:child_process');
const root=path.resolve(__dirname,'..');
const executable=path.resolve(process.argv[2]||path.join(root,'dist/win-unpacked/Gene-In Desktop.exe'));
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function until(callback,timeout=45000){
  const end=Date.now()+timeout;let last;
  while(Date.now()<end){try{const value=await callback();if(value)return value;}catch(error){last=error;}await pause(200);}
  throw new Error('Timeout aguardando setup de produção'+(last?': '+last.message:''));
}
async function main(){
  const directory=await fs.mkdtemp(path.join(root,'generated/production-setup-'));
  const results={executable,directory,entry:'main.cjs',checks:[]};
  let child,socket;const outputs=[];
  async function launch(args,label){
    const profile=path.join(directory,label);await fs.mkdir(profile,{recursive:true});
    const env={...process.env,LOCALAPPDATA:path.join(profile,'local'),APPDATA:path.join(profile,'roaming')};
    let output='';
    child=spawn(executable,args,{env,windowsHide:true,stdio:['ignore','pipe','pipe']});
    child.stdout.on('data',value=>output+=value);child.stderr.on('data',value=>output+=value);
    child.on('error',error=>{output+=error.stack;});
    outputs.push({label,read:()=>output});
    return {log:path.join(env.LOCALAPPDATA,'Gene-In Desktop/logs/main.log')};
  }
  async function events(file){return (await fs.readFile(file,'utf8')).trim().split('\n').filter(Boolean).map(JSON.parse);}
  async function stop(){
    socket?.close();socket=null;
    if(child&&child.exitCode===null){const ended=new Promise(resolve=>child.once('exit',resolve));child.kill();await Promise.race([ended,pause(5000)]);}
    child=null;
  }
  try{
    // First run without debugging, logging flags, environment mocks, or WSL setup.
    const normal=await launch([],'normal');
    const normalEvents=await until(async()=>{const value=await events(normal.log);return value.some(x=>x.event==='setup-loaded')&&value;});
    assert.ok(normalEvents.some(x=>x.event==='startup'&&x.packaged===true));
    assert.equal(normalEvents.some(x=>['protocol-failed','did-fail-load','bootstrap-failed','preload-error'].includes(x.event)),false);
    await fs.writeFile(path.join(directory,'normal-main.log'),await fs.readFile(normal.log));
    results.checks.push('normal packaged startup and persistent log');await stop();
    // CDP only in this separate test launch; no test main, dialogs, or IPC overrides.
    const server=http.createServer();await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
    const port=server.address().port;await new Promise(resolve=>server.close(resolve));
    const debug=await launch(['--remote-debugging-address=127.0.0.1','--remote-debugging-port='+port],'inspect');
    const target=await until(async()=>{
      const targets=await fetch(`http://127.0.0.1:${port}/json/list`,{signal:AbortSignal.timeout(1000)}).then(r=>r.json());
      return targets.find(x=>x.type==='page'&&x.url==='genein-ui://setup/setup.html');
    });
    socket=new WebSocket(target.webSocketDebuggerUrl);
    await new Promise((resolve,reject)=>{socket.addEventListener('open',resolve,{once:true});socket.addEventListener('error',reject,{once:true});});
    let serial=0;const pending=new Map();
    socket.addEventListener('message',event=>{const reply=JSON.parse(event.data);if(!reply.id)return;const item=pending.get(reply.id);if(!item)return;pending.delete(reply.id);clearTimeout(item.timer);reply.error?item.reject(new Error(reply.error.message)):item.resolve(reply.result);});
    function command(method,params){return new Promise((resolve,reject)=>{const id=++serial;const timer=setTimeout(()=>{pending.delete(id);reject(new Error('CDP timeout: '+method));},10000);pending.set(id,{resolve,reject,timer});socket.send(JSON.stringify({id,method,params}));});}
    async function evaluate(expression){const reply=await command('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(reply.exceptionDetails)throw new Error(JSON.stringify(reply.exceptionDetails));return reply.result.value;}
    const ui=await until(async()=>{
      const value=await evaluate(`(()=>{const b=document.getElementById('enable');return {url:location.href,title:document.title,ready:document.readyState,button:b?.textContent,preload:typeof window.genein?.status,version:document.getElementById('version')?.textContent,styles:document.styleSheets.length,handler:typeof b?.onclick,background:getComputedStyle(document.documentElement).backgroundColor};})()`);
      return value.ready==='complete'&&value.version&&value;
    });
    assert.equal(ui.url,'genein-ui://setup/setup.html');assert.match(ui.button,/Habilitar WSL no Windows/);
    assert.equal(ui.preload,'function');assert.equal(ui.handler,'function');assert.ok(ui.styles>0);
    assert.notEqual(ui.background,'rgba(0, 0, 0, 0)');
    const shot=await command('Page.captureScreenshot',{format:'png'});
    await fs.writeFile(path.join(directory,'setup.png'),Buffer.from(shot.data,'base64'));
    const inspected=await events(debug.log);
    for(const asset of ['setup.html','setup.js','setup.css'])assert.ok(inspected.some(x=>x.event==='protocol-response'&&x.url?.endsWith('/'+asset)&&x.bytes>0),asset);
    assert.equal(inspected.some(x=>['protocol-failed','did-fail-load','bootstrap-failed','preload-error'].includes(x.event)),false);
    await fs.writeFile(path.join(directory,'inspect-main.log'),await fs.readFile(debug.log));
    results.ui=ui;results.checks.push('production protocol HTML/CSS/JS, preload, status IPC and screenshot');results.status='PASS';
  }catch(error){results.status='FAIL';results.error=error.stack;throw error;}
  finally{await stop();for(const output of outputs)await fs.writeFile(path.join(directory,output.label+'-stderr.txt'),output.read());await fs.writeFile(path.join(directory,'result.json'),JSON.stringify(results,null,2)+'\n');await fs.writeFile(path.join(root,'generated/production-setup-latest.json'),JSON.stringify(results,null,2)+'\n');console.log(JSON.stringify(results,null,2));}
}
main().catch(error=>{console.error(error);process.exitCode=1;});
