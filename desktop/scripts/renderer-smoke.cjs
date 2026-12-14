// SPDX-License-Identifier: GPL-3.0-or-later
// Test-only entry, included exclusively in the separate smoke package.
const {app,BrowserWindow,dialog}=require('electron');
const fs=require('node:fs/promises');
const path=require('node:path');
const assert=require('node:assert/strict');
const settings=JSON.parse(require('node:fs').readFileSync(process.env.GENEIN_SMOKE_SETTINGS,'utf8'));
const errors=[],messages=[];
let completed=false;
const timer=setTimeout(()=>finish(new Error('Timeout no ensaio Electron.')),120000);
async function finish(error){
  if(completed)return;completed=true;clearTimeout(timer);
  const result={status:error?'FAIL':'PASS',electron:process.versions.electron,packaged:app.isPackaged,backend:settings.withRuntime,renderer_errors:errors,messages,error:error?.stack};
  try{await fs.writeFile(settings.report,JSON.stringify(result,null,2));}finally{app.exit(error?1:0);}
}
async function until(callback,timeout=60000){
  const deadline=Date.now()+timeout;
  while(Date.now()<deadline){if(await callback())return;await new Promise(resolve=>setTimeout(resolve,150));}
  throw new Error('Condição do renderer não ocorreu a tempo.');
}
dialog.showOpenDialog=async()=>({canceled:false,filePaths:[settings.fixture]});
dialog.showSaveDialog=async()=>({canceled:false,filePath:settings.diagnostic});
dialog.showMessageBox=async(...args)=>{const value=args.at(-1);messages.push({message:value.message,detail:value.detail});return {response:0};};
dialog.showErrorBox=(title,content)=>{finish(new Error(title+': '+content));};
app.on('browser-window-created',(_event,window)=>{
  window.hide();
  window.webContents.on('preload-error',(_event,_file,error)=>errors.push(error.message));
  window.webContents.on('console-message',(event)=>{if(event.level==='error')errors.push(event.message);});
  window.webContents.once('did-finish-load',async()=>{
    if(window.webContents.getURL()!=='genein-ui://setup/setup.html')return;
    try{
      await until(()=>window.webContents.executeJavaScript("Boolean(document.getElementById('version').textContent)"));
      const ui=await window.webContents.executeJavaScript(`({
        preload:typeof window.genein?.status==='function',
        handler:typeof document.getElementById('save-diagnostic').onclick==='function',
        background:getComputedStyle(document.documentElement).backgroundColor,
        styles:document.styleSheets.length,
        status:document.getElementById('status').textContent,
        openDisabled:document.getElementById('open').disabled
      })`);
      assert.equal(ui.preload,true);assert.equal(ui.handler,true);assert.ok(ui.styles>0);
      assert.notEqual(ui.background,'rgba(0, 0, 0, 0)');
      messages.push({ui});
      await window.webContents.executeJavaScript("document.getElementById('save-diagnostic').click()");
      await until(()=>fs.stat(settings.diagnostic).then(()=>true,()=>false));
      assert.match(await fs.readFile(settings.diagnostic,'utf8'),/Dados do ambiente:/);
      if(settings.withRuntime){
        assert.equal(ui.openDisabled,false,ui.status);
        await window.webContents.executeJavaScript("document.getElementById('open').click()");
        await until(()=>Promise.resolve(BrowserWindow.getAllWindows().some(win=>win.webContents.getURL().startsWith('http://127.0.0.1:'))));
        const panel=BrowserWindow.getAllWindows().find(win=>win.webContents.getURL().startsWith('http://127.0.0.1:'));
        await until(()=>panel.webContents.executeJavaScript('document.readyState').then(value=>value==='complete'));
        const health=await panel.webContents.executeJavaScript("fetch('/api/desktop/health').then(response=>{if(!response.ok)throw Error('HTTP '+response.status);return response.json();})");
        assert.equal(health.protocol,1);
        if(settings.expectRecovery)assert.ok(messages.some(value=>value.message?.includes('registros de recuperação')),'O cenário legado precisa incluir o aviso de interrupção.');
        if(settings.recoveryTag){
          await window.webContents.executeJavaScript('window.genein.saveLog()');
          const diagnostic=await fs.readFile(settings.diagnostic,'utf8');
          const lines=diagnostic.split(/\r?\n/).filter(line=>line.includes('Revisão de arquivos:')&&line.includes(settings.recoveryTag));
          messages.push({ack_warning_lines:lines});
          assert.ok(lines.some(line=>line.includes('import-review')),'A falha real de movimentação deve estar registrada no diagnóstico.');
        }
        await until(()=>window.webContents.executeJavaScript("!document.getElementById('import').disabled"));
        await window.webContents.executeJavaScript(`document.getElementById('sample').value=${JSON.stringify(settings.sample)};document.getElementById('single').checked=true;document.getElementById('import').click()`);
        await until(async()=>{
          const text=await window.webContents.executeJavaScript("document.getElementById('import-status').textContent");
          if(/^(failed|cancelled):/.test(text))throw new Error(text);
          return text.startsWith('done:');
        });
        await window.webContents.executeJavaScript('window.genein.stopPanel()');
        messages.push({panel:'PASS',native_import:'PASS',sample:settings.sample});
      }else assert.equal(ui.openDisabled,true);
      try{await fs.writeFile(settings.screenshot,(await window.capturePage(undefined,{stayHidden:true,stayAwake:true})).toPNG());}
      catch(error){messages.push({screenshot_unavailable:error.message});}
      assert.deepEqual(errors,[]);
      await finish();
    }catch(error){await finish(error);}
  });
});
require('../main.cjs');
