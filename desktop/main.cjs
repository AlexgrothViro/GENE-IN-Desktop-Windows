'use strict';
const {app,BrowserWindow,ipcMain,dialog,Menu,shell} = require('electron');
const path=require('node:path');
const fs=require('node:fs/promises');
const {WslRuntime,run}=require('./wsl.cjs');
const {sameOrigin,linuxPath}=require('./policy.cjs');
let main,setup,runtime,backend,quitting=false,logBuffer='';
let heartbeat;
const uiFile=path.join(__dirname,'ui','setup.html');
app.setName('Gene-In Desktop');
function log(text) {
  logBuffer=(logBuffer+text).slice(-120000);
  if(setup&&!setup.isDestroyed())setup.webContents.send('setup-log',text);
}
function secureWindow(options={}) {
  const win=new BrowserWindow({width:1280,height:900,minWidth:880,minHeight:650,title:'Gene-In Desktop',
    icon:path.join(__dirname,'../genein.ico'),...options,
    webPreferences:{contextIsolation:true,nodeIntegration:false,sandbox:true,...options.webPreferences}});
  win.webContents.setWindowOpenHandler(()=>({action:'deny'}));
  win.webContents.session.setPermissionRequestHandler((_wc,_permission,callback)=>callback(false));
  win.webContents.on('will-attach-webview',event=>event.preventDefault());
  return win;
}
function checkSender(event) {
  if(!setup||event.sender!==setup.webContents||event.senderFrame!==setup.webContents.mainFrame||!event.senderFrame.url.startsWith('file:'))throw new Error('Solicitação de janela não autorizada.');
}
async function showSetup() {
  if(setup&&!setup.isDestroyed()){setup.show();setup.focus();return;}
  setup=secureWindow({width:960,height:780,webPreferences:{preload:path.join(__dirname,'preload.cjs')}});
  setup.webContents.on('will-navigate',event=>event.preventDefault());
  setup.on('closed',()=>{setup=null;});
  await setup.loadFile(uiFile);
}
async function api(route,body) {
  if(!backend)throw new Error('Abra o Gene-In primeiro.');
  const response=await fetch(backend.url+route,{method:body?'POST':'GET',headers:{'X-GeneIn-Session':backend.token,'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined,signal:AbortSignal.timeout(body?600000:10000)});
  const result=await response.json();if(!response.ok)throw new Error(result.error||'Falha na operação.');return result;
}
async function openPanel() {
  if(main&&!main.isDestroyed()){main.show();return;}
  if(!backend)backend=await runtime.launch();
  clearInterval(heartbeat);
  heartbeat=setInterval(()=>api('api/desktop/health').catch(error=>log(error.message+'\n')),10000);
  main=secureWindow({webPreferences:{partition:'genein-desktop'}});
  const origin=new URL(backend.url).origin;
  const session=main.webContents.session;
  session.webRequest.onBeforeSendHeaders((details,callback)=>{
    if(!sameOrigin(details.url,origin))return callback({cancel:true});
    callback({requestHeaders:{...details.requestHeaders,'X-GeneIn-Session':backend.token}});
  });
  main.webContents.on('will-navigate',(event,url)=>{if(!sameOrigin(url,origin))event.preventDefault();});
  session.on('will-download',(_event,item)=>{
    item.setSaveDialogOptions({title:'Salvar resultado Gene-In',defaultPath:path.join(app.getPath('downloads'),path.basename(item.getFilename()))});
  });
  main.on('close',event=>{if(!quitting){event.preventDefault();requestQuit();}});
  backend.child.once('close',()=>{
    clearInterval(heartbeat);
    backend=null;
    if(!quitting){log('O ambiente de processamento encerrou. Os arquivos foram preservados.\n');if(main&&!main.isDestroyed())main.destroy();main=null;showSetup();}
  });
  await main.loadURL(backend.url);
}
async function requestQuit() {
  if(quitting)return;
  if(runtime?.busy){await dialog.showMessageBox({message:'A preparação está em andamento. Aguarde sua conclusão antes de fechar.',type:'info'});return;}
  try {
    if(backend){
      const health=await api('api/desktop/health');
      if(health.active.length){
        const {response}=await dialog.showMessageBox({type:'question',message:'Há trabalhos em andamento.',detail:'Você pode continuar usando o Gene-In ou ocultar a janela e manter o processamento. Para encerrar, cancele os trabalhos no painel e aguarde.',buttons:['Continuar no Gene-In','Ocultar e continuar processando'],cancelId:0});
        if(response===1){main?.hide();setup?.hide();}return;
      }
      await api('api/desktop/shutdown',{});
    }
    quitting=true;app.quit();
  } catch(error) {await dialog.showMessageBox({type:'error',message:'Não foi possível confirmar o encerramento.',detail:error.message+'\nOs processos não serão encerrados à força.'});}
}
if(!app.requestSingleInstanceLock())app.quit();
else {
  app.on('second-instance',()=>{if(main&&!main.isDestroyed()){main.show();main.focus();}else showSetup();});
  app.on('before-quit',event=>{if(!quitting){event.preventDefault();requestQuit();}});
  app.on('window-all-closed',()=>{if(!backend&&!runtime?.busy){quitting=true;app.quit();}});
  app.whenReady().then(async()=>{
    const archive=app.isPackaged?path.join(process.resourcesPath,'source.tar'):path.join(__dirname,'generated/source.tar');
    runtime=new WslRuntime(path.join(app.getPath('userData'),'runtime'),archive,path.join(__dirname,'linux'),log);
    await runtime.load();
    for(const [channel,handler] of Object.entries({
      status:async()=>({...await runtime.status(),log:logBuffer,version:app.getVersion()}),
      prepare:async()=>{if(backend)throw new Error('Feche o painel antes de reparar o ambiente.');return runtime.prepare();},
      open:async()=>{await openPanel();return {ok:true};},
      'install-wsl':async()=>{
        // Elevate only the official Windows WSL feature installation.
        await run('powershell.exe',['-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',path.join(__dirname,'windows','enable-wsl.ps1')],{onLog:log});
        return {message:'Se o Windows solicitar reinicialização, reinicie e abra o Gene-In novamente. A preparação será retomada ao clicar em Preparar.'};
      },
      import:async(_event,sample)=>{
        if(typeof sample!=='string'||!/^[-A-Za-z0-9_]{1,80}$/.test(sample))throw new Error('Use um identificador com letras, números, _ ou hífen.');
        if(!backend)await openPanel();
        const pick=async(title)=>dialog.showOpenDialog(setup,{title,properties:['openFile'],filters:[{name:'FASTQ',extensions:['fastq','fq','gz']}]});
        const r1=await pick('Selecione o FASTQ R1');if(r1.canceled)return {cancelled:true};
        const r2=await pick('Selecione o FASTQ R2');if(r2.canceled)return {cancelled:true};
        return api('api/desktop/import',{sample,r1:linuxPath(r1.filePaths[0]),r2:linuxPath(r2.filePaths[0])});
      },
      graph:async()=>{
        if(!backend)await openPanel();
        const root='\\\\wsl.localhost\\'+runtime.state.distro+'\\home\\genein\\work\\results';
        const picked=await dialog.showOpenDialog(setup,{title:'Selecione uma execução Evidence concluída',defaultPath:root,properties:['openDirectory']});
        if(picked.canceled)return {cancelled:true};
        const prefix='\\\\wsl.localhost\\'+runtime.state.distro+'\\';
        const selected=picked.filePaths[0];
        if(!selected.toLowerCase().startsWith(prefix.toLowerCase()))throw new Error('Selecione uma execução no ambiente Gene-In.');
        return api('api/desktop/graph',{run_dir:'/'+selected.slice(prefix.length).replaceAll('\\','/')});
      },
      job:async(_event,id)=>{
        if(!/^[a-f0-9]{32}$/.test(id))throw new Error('Trabalho inválido.');
        return api('api/job/'+id);
      },
      'open-data':async()=>{
        await runtime.owned();
        const error=await shell.openPath('\\\\wsl.localhost\\'+runtime.state.distro+'\\home\\genein\\work');
        if(error)throw new Error(error);return {ok:true};
      },
      'save-log':async()=>{
        const pick=await dialog.showSaveDialog(setup,{defaultPath:'genein-diagnostico.txt'});
        if(!pick.canceled)await fs.writeFile(pick.filePath,logBuffer,'utf8');return {ok:!pick.canceled};
      }
    }))ipcMain.handle(channel,(event,...args)=>{checkSender(event);return handler(event,...args);});
    Menu.setApplicationMenu(Menu.buildFromTemplate([
      {label:'Gene-In',submenu:[{label:'Abrir painel',click:()=>openPanel().catch(e=>dialog.showErrorBox('Gene-In',e.message))},{label:'Ambiente e importação de arquivos',click:showSetup},{type:'separator'},{label:'Encerrar',click:requestQuit}]},
      {label:'Editar',submenu:[{role:'undo'},{role:'redo'},{type:'separator'},{role:'cut'},{role:'copy'},{role:'paste'},{role:'selectAll'}]},
      {label:'Visualizar',submenu:[{role:'resetZoom'},{role:'zoomIn'},{role:'zoomOut'},{role:'togglefullscreen'}]}
    ]));
    await showSetup();
  }).catch(error=>{dialog.showErrorBox('Não foi possível iniciar o Gene-In',error.message);quitting=true;app.quit();});
}
