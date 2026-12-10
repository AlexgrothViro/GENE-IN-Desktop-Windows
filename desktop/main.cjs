// SPDX-License-Identifier: GPL-3.0-or-later
'use strict';
const {app,BrowserWindow,ipcMain,dialog,Menu,shell,Tray,powerMonitor,powerSaveBlocker,protocol} = require('electron');
const path=require('node:path');
const fs=require('node:fs/promises');
const {createMainLog}=require('./main-log.cjs');
const mainLog=createMainLog(path.join(process.env.LOCALAPPDATA||app.getPath('userData'),'Gene-In Desktop','logs'));
mainLog.write('startup',{version:app.getVersion(),packaged:app.isPackaged,execPath:process.execPath,resourcesPath:process.resourcesPath,dirname:__dirname,electron:process.versions.electron,node:process.versions.node,noAsar:Boolean(process.noAsar),responseType:typeof Response});
process.on('uncaughtExceptionMonitor',error=>mainLog.write('uncaught-exception',{error:error.stack||String(error)}));
process.on('unhandledRejection',error=>mainLog.write('unhandled-rejection',{error:error?.stack||String(error)}));
const {WslRuntime,run,quitPrompt}=require('./wsl.cjs');
const {sameOrigin,linuxPath,selectedFile}=require('./policy.cjs');
const {userDataDir,runtimeDir,windowsScript}=require('./locations.cjs');
const sessionApi=require('./session-api.cjs');
const {createSleepGuard}=require('./sleep-guard.cjs');
let main,setup,runtime,backend,quitting=false,logBuffer='';
let heartbeat,tray,opening,activeImport=null;
// Windows must not suspend during analyses, preparation or backup.
const sleepGuard=createSleepGuard(powerSaveBlocker,held=>mainLog.write('sleep-guard',{held}));
async function whileAwake(task){sleepGuard.update(true);try{return await task();}finally{sleepGuard.release();}}
const setupUrl='genein-ui://setup/setup.html';
protocol.registerSchemesAsPrivileged([{scheme:'genein-ui',privileges:{standard:true,secure:true}}]);
app.setName('Gene-In Desktop');
app.setPath('userData',userDataDir());
const appIcon=()=>app.isPackaged?path.join(process.resourcesPath,'genein.ico'):path.join(__dirname,'genein.ico');
function log(text) {
  mainLog.write('diagnostic',{message:String(text)});
  logBuffer=(logBuffer+text).slice(-120000);
  if(setup&&!setup.isDestroyed())setup.webContents.send('setup-log',text);
}
function secureWindow(options={}) {
  const win=new BrowserWindow({width:1280,height:900,minWidth:880,minHeight:650,title:'Gene-In Desktop',
    icon:appIcon(),...options,
    webPreferences:{contextIsolation:true,nodeIntegration:false,sandbox:true,...options.webPreferences}});
  win.webContents.setWindowOpenHandler(()=>({action:'deny'}));
  win.webContents.session.setPermissionRequestHandler((_wc,_permission,callback)=>callback(false));
  win.webContents.on('will-attach-webview',event=>event.preventDefault());
  win.webContents.on('did-fail-load',(_event,errorCode,errorDescription,url,isMainFrame)=>mainLog.write('did-fail-load',{errorCode,errorDescription,url,isMainFrame}));
  win.webContents.on('did-finish-load',()=>mainLog.write('did-finish-load',{url:win.webContents.getURL()}));
  win.webContents.on('preload-error',(_event,file,error)=>mainLog.write('preload-error',{file,error:error.stack||String(error)}));
  return win;
}
function checkSender(event) {
  if(!setup||event.sender!==setup.webContents||event.senderFrame!==setup.webContents.mainFrame||event.senderFrame.url!==setupUrl)throw new Error('Solicitação de janela não autorizada.');
}
async function showSetup() {
  if(setup&&!setup.isDestroyed()){setup.show();setup.focus();return;}
  setup=secureWindow({width:960,height:780,webPreferences:{preload:path.join(__dirname,'preload.cjs')}});
  setup.webContents.on('will-navigate',event=>event.preventDefault());
  setup.on('closed',()=>{setup=null;});
  await setup.loadURL(setupUrl);
  mainLog.write('setup-loaded',{url:setupUrl});
}
async function api(route,body) {
  if(!backend)throw new Error('Abra o Gene-In primeiro.');
  return sessionApi.request(backend,route,body);
}
async function openPanel() {
  if(main&&!main.isDestroyed()){main.show();return;}
  await ensureBackend();
  if(!backend)throw new Error('O ambiente encerrou durante a abertura. Tente abrir novamente.');
  main=secureWindow({webPreferences:{partition:'genein-desktop',preload:path.join(__dirname,'dashboard-preload.cjs')}});
  const origin=new URL(backend.url).origin;
  const session=main.webContents.session;
  session.webRequest.onBeforeSendHeaders((details,callback)=>{
    if(!sameOrigin(details.url,origin))return callback({cancel:true});
    callback({requestHeaders:{...details.requestHeaders,'X-GeneIn-Session':backend.token}});
  });
  main.webContents.on('will-navigate',(event,url)=>{if(!sameOrigin(url,origin))event.preventDefault();});
  session.removeAllListeners('will-download');
  session.on('will-download',(_event,item)=>{
    item.setSaveDialogOptions({title:'Salvar resultado Gene-In',defaultPath:path.join(app.getPath('downloads'),path.basename(item.getFilename()))});
  });
  main.on('close',event=>{if(!quitting){event.preventDefault();requestQuit();}});
  await main.loadURL(backend.url);
}
async function ensureBackend(){
  if(backend)return;
  if(opening)return opening;
  opening=(async()=>{
  const started=await runtime.launch();backend=started;
  started.child.once('close',()=>{
    if(backend!==started)return;
    clearInterval(heartbeat);sleepGuard.release();activeImport=null;
    backend=null;
    if(!quitting){log('O ambiente de processamento encerrou. Os arquivos foram preservados.\n');if(main&&!main.isDestroyed())main.destroy();main=null;showSetup();}
  });
  try{
    const health=await api('api/desktop/health');
    if(health.interrupted?.length){
      const warnings=health.interrupted.filter(record=>record.warning).map(record=>record.warning).join('\n');
      await dialog.showMessageBox({type:'warning',message:`Foram identificados ${health.interrupted.length} registros de recuperação.`,detail:'Os dados parciais foram preservados. Quando possível, importações ambíguas serão movidas para data/import-review para revisão manual. Se isso falhar, permanecerão no local original e haverá um aviso no diagnóstico. Inicie uma execução nova para repetir processamento interrompido.'+(warnings?'\n'+warnings:'')});
      await sessionApi.acknowledge(started,log);
    }
    if(backend!==started||started.child.exitCode!==null)throw new Error('O ambiente encerrou durante a abertura.');
    clearInterval(heartbeat);
    heartbeat=setInterval(()=>api('api/desktop/health').then(state=>sleepGuard.update(state.active?.length>0)).catch(error=>log(error.message+'\n')),10000);
  }catch(error){
    await sessionApi.closeFailedSession(started,log);if(backend===started)backend=null;
    throw error;
  }
  })();
  try{await opening;}finally{opening=null;}
}
async function requestQuit() {
  if(quitting)return;
  if(runtime?.busy){
    // Names the running operation; only the preparation and the Builder installation can be cancelled here.
    const prompt=quitPrompt(runtime.activity);
    const choice=await dialog.showMessageBox({message:prompt.message,detail:prompt.detail,buttons:prompt.buttons,cancelId:0});
    if(prompt.cancellable&&choice.response===1){
      const answer=await runtime.cancelPrepare().catch(error=>({message:error.message}));
      log(answer.message+'\n');
    }
    return;
  }
  try {
    if(backend){
      const health=await api('api/desktop/health');
      if(health.active.length){
        const {response}=await dialog.showMessageBox({type:'question',message:'Há trabalhos em andamento.',detail:'Você pode continuar usando o Gene-In ou ocultar a janela e manter o processamento. Para encerrar, cancele os trabalhos no painel e aguarde.',buttons:['Continuar no Gene-In','Ocultar e continuar processando'],cancelId:0});
        if(response===1){main?.hide();setup?.hide();}return;
      }
      await api('api/desktop/shutdown',{});
    }
    sleepGuard.release();quitting=true;app.quit();
  } catch(error) {
    // The default keeps the application open; leaving without confirmation is an explicit choice.
    const {response}=await dialog.showMessageBox({type:'error',message:'Não foi possível confirmar o encerramento.',detail:error.message+'\n\nVocê pode voltar e tentar de novo. “Encerrar mesmo assim” fecha o aplicativo sem a confirmação do ambiente: trabalhos em andamento devem ser cancelados pelo próprio ambiente cerca de 30 segundos depois de perder o contato, e os arquivos já gravados são preservados. Nenhum processo é encerrado à força pelo aplicativo; confira o diagnóstico na próxima abertura.',buttons:['Voltar','Encerrar mesmo assim'],defaultId:0,cancelId:0});
    if(response!==1)return;
    log('Encerramento sem confirmação do ambiente, a pedido do usuário.\n');
    sessionApi.abandon(backend,log);clearInterval(heartbeat);sleepGuard.release();
    quitting=true;app.quit();
  }
}
async function stopBackend(){
  if(!backend)return;
  await sessionApi.stop(backend);
}
if(!app.requestSingleInstanceLock())app.quit();
else {
  app.on('second-instance',()=>{if(main&&!main.isDestroyed()){main.show();main.focus();}else showSetup();});
  app.on('before-quit',event=>{if(!quitting){event.preventDefault();requestQuit();}});
  app.on('window-all-closed',()=>{if(!backend&&!runtime?.busy){quitting=true;app.quit();}});
  app.whenReady().then(async()=>{
    const uiTypes={'/setup.html':'text/html; charset=utf-8','/setup.css':'text/css; charset=utf-8','/setup.js':'text/javascript; charset=utf-8'};
    // getAppPath points into resources/app.asar in production, and to desktop in development.
    const uiRoot=path.join(app.getAppPath(),'ui');
    for(const name of Object.keys(uiTypes)){
      const file=path.join(uiRoot,name.slice(1));
      try{
        const stat=await fs.stat(file);
        if(!stat.isFile()||!stat.size)throw new Error('Asset vazio ou inválido.');
        mainLog.write('ui-asset',{file,bytes:stat.size});
      }catch(error){
        mainLog.write('ui-asset-failed',{file,error:error.stack||String(error)});
        throw new Error('Não foi possível ler um arquivo da tela de preparação: '+file,{cause:error});
      }
    }
    protocol.handle('genein-ui',async request=>{
      const url=new URL(request.url),type=uiTypes[url.pathname];
      if(request.method!=='GET'||url.hostname!=='setup'||!type)return new Response('Não encontrado',{status:404});
      const file=path.join(uiRoot,url.pathname.slice(1));
      try{
        mainLog.write('protocol-request',{url:request.url,file});
        const body=await fs.readFile(file);
        const response=new Response(body,{headers:{'Content-Type':type,'Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'none'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"}});
        mainLog.write('protocol-response',{url:request.url,file,bytes:body.length});
        return response;
      }catch(error){mainLog.write('protocol-failed',{url:request.url,file,error:error.stack||String(error)});throw error;}
    });
    const archive=app.isPackaged?path.join(process.resourcesPath,'source.tar'):path.join(__dirname,'generated/source.tar');
    runtime=new WslRuntime(runtimeDir(),archive,path.join(__dirname,'linux'),log);
    await runtime.load();
    if(!runtime.state.windowsSetup&&process.argv.includes('--resume-setup')&&runtime.state.phase==='windows-prepared'){
      runtime.state.phase='windows-resumed';await runtime.save();
      log('Preparação do Windows retomada após o logon. Continue em Preparar / reparar Gene-In Desktop.\n');
    }
    log('Dados do ambiente: '+runtime.dir+'\n');
    tray=new Tray(appIcon());tray.setToolTip('Gene-In Desktop');
    tray.setContextMenu(Menu.buildFromTemplate([{label:'Mostrar Gene-In',click:()=>openPanel().catch(e=>dialog.showErrorBox('Gene-In',e.message))},{label:'Ambiente e importação',click:showSetup},{label:'Encerrar',click:requestQuit}]));
    tray.on('double-click',()=>{if(main&&!main.isDestroyed())main.show();else showSetup();});
    powerMonitor.on('resume',()=>{if(backend)api('api/desktop/health',{}).catch(e=>log(e.message+'\n'));});
    ipcMain.handle('dashboard-show-setup',event=>{
      if(!backend||!main||event.sender!==main.webContents||event.senderFrame!==main.webContents.mainFrame||
        !sameOrigin(event.senderFrame.url,new URL(backend.url).origin))throw new Error('Solicitação de janela não autorizada.');
      return showSetup();
    });
    ipcMain.handle('pick-evidence-file',async(event,kind)=>{
      if(!backend||!main||event.sender!==main.webContents||event.senderFrame!==main.webContents.mainFrame||
        !sameOrigin(event.senderFrame.url,new URL(backend.url).origin))throw new Error('Solicitação de janela não autorizada.');
      const options=new Map([
        ['competitionDb',{title:'Selecione o manifesto do banco competitivo',extensions:['json'],suffix:/\.db-manifest\.json$/i}],
        ['competitionLabels',{title:'Selecione a tabela de rótulos',extensions:['tsv'],suffix:/\.tsv$/i}],
        ['remappingReference',{title:'Selecione a referência FASTA',extensions:['fa','fasta','fna','fas','fsa'],suffix:/\.(fa|fasta|fna|fas|fsa)$/i}],
        ['remappingIndex',{title:'Selecione um componente do índice Bowtie2',extensions:['bt2','bt2l'],suffix:/\.(?:rev\.[12]|[1-4])\.bt2l?$/i}],
      ]);
      const option=options.get(kind);
      if(!option)throw new Error('Tipo de arquivo opcional inválido.');
      const picked=await dialog.showOpenDialog(main,{title:option.title,properties:['openFile'],filters:[{name:option.title,extensions:option.extensions}]});
      if(picked.canceled)return null;
      const local=await selectedFile(picked.filePaths[0]);
      if(!option.suffix.test(local))throw new Error('O arquivo selecionado não corresponde ao tipo solicitado.');
      await runtime.ensureDrive(local);
      const file=linuxPath(local);
      return kind==='competitionDb'||kind==='remappingIndex'?file.replace(option.suffix,''):file;
    });
    for(const [channel,handler] of Object.entries({
      status:async()=>{
        const state=await runtime.status();
        return {...state,log:logBuffer,version:app.getVersion(),dataLocation:runtime.dataLocation(),
          canChooseLocation:!runtime.busy&&!runtime.state.ready&&(state.installed===false||state.wsl===false&&!runtime.state.installLocation),
          builder:state.ready?await runtime.builderStatus():null,
          importJob:backend?activeImport:null};
      },
      prepare:async()=>{
        if(backend)throw new Error('Feche o painel antes de reparar o ambiente.');
        const status=await whileAwake(()=>runtime.prepare());
        await run('reg.exe',['delete','HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\RunOnce','/v','GeneInDesktopResume','/f'],{allowedCodes:[0,1]}).catch(error=>log('Retomada Windows: '+error.message+'\n'));
        return status;
      },
      'cancel-prepare':async()=>runtime.cancelPrepare(),
      'stop-panel':async()=>{await stopBackend();return {message:'Painel encerrado. Os dados foram preservados.'};},
      backup:async()=>{
        const pick=await dialog.showSaveDialog(setup,{title:'Exportar backup dos dados',defaultPath:'Gene-In-backup-'+new Date().toISOString().slice(0,10)+'.tar',filters:[{name:'Backup TAR',extensions:['tar']}]});
        if(pick.canceled)return {cancelled:true};
        const choice=await dialog.showMessageBox(setup,{type:'question',message:'O que incluir no backup?',detail:'Projetos e resultados incluem data, results, config e logs. Se os bancos tiverem referências próprias sem outra cópia, inclua-os também.',buttons:['Projetos e resultados','Incluir bancos também','Cancelar'],cancelId:2});
        if(choice.response===2)return {cancelled:true};
        const includeBanks=choice.response===1;
        await runtime.validateBackupDestination(pick.filePath,includeBanks);
        await stopBackend();return whileAwake(()=>runtime.backup(pick.filePath,includeBanks));
      },
      open:async()=>{await openPanel();return {ok:true};},
      'install-wsl':async()=>{
        // Elevate only the official Windows WSL feature installation.
        return whileAwake(()=>runtime.prepareWindows(windowsScript(process.resourcesPath,__dirname,app.isPackaged),app.isPackaged?process.execPath:undefined));
      },
      import:async(_event,sample,single=false)=>{
        if(typeof sample!=='string'||!/^[-A-Za-z0-9_]{1,80}$/.test(sample))throw new Error('Use um identificador com letras, números, _ ou hífen.');
        await ensureBackend();
        const pick=async(title)=>dialog.showOpenDialog(setup,{title,properties:['openFile'],filters:[{name:'FASTQ',extensions:['fastq','fq','gz']}]});
        const r1=await pick('Selecione o FASTQ R1');if(r1.canceled)return {cancelled:true};
        const r2=single?null:await pick('Selecione o FASTQ R2');if(r2?.canceled)return {cancelled:true};
        const files=[await fs.realpath(r1.filePaths[0])];if(r2)files.push(await fs.realpath(r2.filePaths[0]));
        if(files.length===2&&files[0].toLowerCase()===files[1].toLowerCase())throw new Error('R1 e R2 precisam ser arquivos diferentes.');
        if(files.some(file=>! /\.(fastq|fq)(\.gz)?$/i.test(file)))throw new Error('Selecione arquivos .fastq, .fq, .fastq.gz ou .fq.gz.');
        for(const file of files){
          try{const input=await fs.open(file,'r');try{await input.read(Buffer.alloc(1),0,1,0);}finally{await input.close();}}
          catch{throw new Error('Não foi possível ler o arquivo no Windows. Se estiver na nuvem, marque-o como disponível neste dispositivo.');}
          await runtime.ensureDrive(file);
        }
        const total=(await Promise.all(files.map(file=>fs.stat(file)))).reduce((sum,item)=>sum+item.size,0);
        const volume=await fs.statfs(runtime.state.installLocation||runtime.dir);const hostFree=volume.bavail*volume.bsize;
        if(hostFree<total*2.1+2*1024**3)throw new Error('Espaço insuficiente no disco Windows que armazena o ambiente.');
        const started=await api('api/desktop/import',{sample,r1:linuxPath(files[0]),r2:r2?linuxPath(files[1]):null,single:Boolean(single),host_free_bytes:hostFree});
        // Remembered here so a reopened window can resume following and cancelling it.
        if(started.job_id){activeImport=started.job_id;sleepGuard.update(true);}
        return started;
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
        const job=await api('api/job/'+id);
        if(id===activeImport&&!['queued','starting','running','cancelling'].includes(job.status))activeImport=null;
        return job;
      },
      'choose-location':async()=>{
        const current=runtime.dataLocation();
        const choice=await dialog.showMessageBox(setup,{type:'question',message:'Onde guardar o ambiente e os dados?',detail:'Local atual: '+current+'\n\nO disco virtual do ambiente guarda ferramentas, amostras, bancos e resultados, e pode ocupar dezenas de GB. Escolha uma pasta em um disco local com espaço. Depois que o ambiente for criado, o local não pode ser alterado por aqui.',buttons:['Cancelar','Escolher pasta…','Usar o local padrão'],defaultId:0,cancelId:0});
        if(choice.response===0)return {cancelled:true};
        if(choice.response===2)return {message:'Local do ambiente e dados: '+await runtime.chooseDataRoot(null)};
        const picked=await dialog.showOpenDialog(setup,{title:'Pasta para o ambiente e os dados do Gene-In',properties:['openDirectory','createDirectory']});
        if(picked.canceled)return {cancelled:true};
        return {message:'Local do ambiente e dados: '+await runtime.chooseDataRoot(picked.filePaths[0])};
      },
      'install-builder':async()=>{
        const current=await runtime.builderStatus().catch(()=>null);
        const update=current?.state==='outdated';
        const choice=await dialog.showMessageBox(setup,{type:'question',
          message:update?'Atualizar o montador Gene-In Builder?':'Instalar o montador Gene-In Builder?',
          detail:(update?`O Gene-In Builder ${current.version} instalado será trocado pela versão incluída neste Desktop (${current.expected_version}); se a atualização não terminar, a versão anterior continua instalada. `:'O Gene-In Builder é opcional e usa um ambiente separado. ')+
            'São cerca de 220 MB de download e 2 GB livres no disco do ambiente. O andamento aparece no diagnóstico e pode ser cancelado. Se o painel estiver aberto, a instalação só poderá começar após a conclusão dos trabalhos ativos. Depois, abra o painel e selecione Gene-In Builder em Nova análise.',
          buttons:['Cancelar',update?'Atualizar':'Instalar'],defaultId:0,cancelId:0});
        if(choice.response!==1)return {cancelled:true};
        await stopBackend();
        return whileAwake(()=>runtime.installBuilder());
      },
      cleanup:async()=>{
        if(backend)throw new Error('Encerre o painel antes de liberar espaço.');
        return runtime.cleanup(async({bytes,count})=>{
          const choice=await dialog.showMessageBox(setup,{type:'question',message:'Remover instalações interrompidas?',detail:`Foram encontradas ${count} instalação(ões) de dependências que não chegaram ao fim, com até cerca de ${(bytes/1024**3).toFixed(1).replace('.',',')} GB; parte desse espaço pode continuar ocupada pelo cache de pacotes, que é mantido. Elas não contêm amostras, bancos nem resultados e não são usadas pelo ambiente atual. A remoção não pode ser desfeita.`,buttons:['Cancelar','Remover'],defaultId:0,cancelId:0});
          return choice.response===1;
        });
      },
      cancel:async(_event,id)=>{if(!/^[a-f0-9]{32}$/.test(id))throw new Error('Trabalho inválido.');return api('api/job/'+id+'/cancel',{});},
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
      {label:'Navegação',submenu:[
        {label:'Voltar',accelerator:'Alt+Left',click:()=>{const history=main?.webContents.navigationHistory;if(history?.canGoBack())history.goBack();}},
        {label:'Avançar',accelerator:'Alt+Right',click:()=>{const history=main?.webContents.navigationHistory;if(history?.canGoForward())history.goForward();}},
        {label:'Página inicial',accelerator:'Alt+Home',click:()=>{if(main&&backend)main.loadURL(backend.url+'#/home');}}
      ]},
      {label:'Visualizar',submenu:[{role:'resetZoom'},{role:'zoomIn'},{role:'zoomOut'},{role:'togglefullscreen'}]}
    ]));
    await showSetup();
  }).catch(error=>{mainLog.write('bootstrap-failed',{error:error.stack||String(error)});dialog.showErrorBox('Não foi possível iniciar o Gene-In',error.message+'\nDiagnóstico: '+mainLog.file);quitting=true;app.quit();});
}
