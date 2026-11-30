'use strict';
const fs = require('node:fs/promises');
const path = require('node:path');
const os = require('node:os');
const {spawn} = require('node:child_process');
const {createHash,randomUUID,createHmac,timingSafeEqual} = require('node:crypto');
const {gunzipSync}=require('node:zlib');
const {append}=require('./tar-utils.cjs');
const {createReadStream,createWriteStream} = require('node:fs');
const {constants}=require('node:fs');
const {pipeline} = require('node:stream/promises');
const {Readable} = require('node:stream');
const {linuxPath,sessionToken,validBackend} = require('./policy.cjs');
const {assessPrepareSpace,freeBytes,validateDataRoot,GIB} = require('./space.cjs');
const rootfs = require('./rootfs.json');
const windowsReadyMessage='O WSL está disponível. Clique em “Preparar / reparar Gene-In” para instalar as ferramentas.';

function decode(buffer){return buffer.includes(0)?buffer.toString('utf16le').replaceAll('\0',''):buffer.toString('utf8');}
function run(file,args,{input,onLog=()=>{},timeout=0,env,allowedCodes=[0],signal}={}) {
  return new Promise((resolve,reject)=>{
    const child=spawn(file,args,{windowsHide:true,env:{...process.env,...env,WSL_UTF8:'1'},signal,stdio:['pipe','pipe','pipe']});
    let output='',error='';
    child.stdout.on('data',b=>{const s=decode(b);output+=s;onLog(s);});
    child.stderr.on('data',b=>{const s=decode(b);error+=s;onLog(s);});
    child.once('error',reject);
    const timer=timeout?setTimeout(()=>child.kill(),timeout):null;
    child.once('close',code=>{clearTimeout(timer);if(allowedCodes.includes(code))resolve(output.trim());else{const e=new Error((error||output||`Processo terminou com código ${code}`).slice(-5000));e.code=code;reject(e);}});
    child.stdin.on('error',()=>{});child.stdin.end(input||'');
  });
}
function validateState(value){
  if(value?.schema!==1||!/^GeneIn-Desktop-[a-f0-9]{8}$/.test(value.distro)||!/^[-a-f0-9]{36}$/.test(value.owner))throw new Error('Identidade do ambiente inválida.');
  return value;
}
function wslDiagnostic(error){
  const detail=String(error?.message||error);
  if(/HCS_E_SERVICE_NOT_AVAILABLE|HCS_E_HYPERV_NOT_INSTALLED|0x80370102|WSL_E_WSL_OPTIONAL_COMPONENT_REQUIRED/i.test(detail))return {phase:'windows-restart-required',message:'O Windows/WSL2 ainda não disponibilizou a virtualização necessária. Se acabou de habilitar os recursos, reinicie o Windows e abra o Gene-In novamente; depois repita Preparar/Reparar. Se persistir, verifique os requisitos do WSL2/virtualização. Nenhuma análise foi liberada. Diagnóstico: '+detail};
  return {phase:'runtime-error',message:detail};
}
async function probeWsl(execute=run){
  try{await execute('wsl.exe',['--version'],{timeout:15000});}
  catch(error){return {wsl:false,phase:'wsl-unavailable',message:'Prepare o Windows e reinicie se necessário. '+error.message};}
  try{
    // A valid WSL install may return 1 when it has no distributions yet.
    const list=await execute('wsl.exe',['--list','--quiet'],{timeout:15000,allowedCodes:[0,1]});
    return {wsl:true,names:list.split(/\r?\n/).map(x=>x.trim()).filter(x=>/^[\w .-]+$/.test(x))};
  }catch(error){return {wsl:true,names:[],listingUnknown:true,message:error.message};}
}
async function hash(file) { const h=createHash('sha256');for await(const b of createReadStream(file))h.update(b);return h.digest('hex'); }
async function authenticateBackend(url,token,request=fetch){
  const nonce=sessionToken();
  const response=await request(url+'api/desktop/challenge?nonce='+nonce,{signal:AbortSignal.timeout(2000)});
  const proof=await response.json();const expected=createHmac('sha256',token).update('genein-desktop-v1:'+nonce).digest();
  const actual=Buffer.from(proof.proof||'','hex');
  if(!response.ok||actual.length!==expected.length||!timingSafeEqual(actual,expected))throw new Error('O servidor local não comprovou a identidade.');
}
async function download(url,target,expected,onLog) {
  try { if(await hash(target)===expected)return; } catch {}
  const temp=target+'.partial';
  try {if(await hash(temp)===expected){await fs.rename(temp,target);return;}}catch{}
  let offset=0;try {offset=(await fs.stat(temp)).size;}catch{}
  const response=await fetch(url,{headers:offset?{Range:`bytes=${offset}-`}:{},signal:AbortSignal.timeout(600000)});
  if(!response.ok||!response.url.startsWith('https://'))throw new Error('Falha no download Ubuntu. Verifique a conexão.');
  const resume=offset>0&&response.status===206&&response.headers.get('content-range')?.startsWith(`bytes ${offset}-`);
  onLog('Baixando o ambiente Ubuntu…\n');
  await pipeline(Readable.fromWeb(response.body),createWriteStream(temp,{flags:resume?'a':'w'}));
  if(await hash(temp)!==expected){await fs.unlink(temp);throw new Error('Download incompleto ou hash Ubuntu divergente. Tente preparar novamente.');}
  await fs.rename(temp,target);
}
class WslRuntime {
  constructor(dataDir,sourceArchive,scriptsDir,onLog=()=>{}) {
    this.dir=dataDir;this.archive=sourceArchive;this.scripts=scriptsDir;this.log=onLog;this.busy=false;
  }
  async load() {
    await fs.mkdir(this.dir,{recursive:true});
    const file=path.join(this.dir,'runtime.json');let found=false;
    for(const suffix of ['', '.bak', '.tmp']){
      try{this.state=validateState(JSON.parse(await fs.readFile(file+suffix,'utf8')));if(suffix)this.log('Identidade recuperada de cópia local.\n');return;}
      catch(e){if(e.code!=='ENOENT')found=true;}
    }
    if(found)throw new Error('Os registros de identidade estão danificados. Os dados foram preservados; restaure runtime.json de um backup.');
    this.state={schema:1,owner:randomUUID(),distro:'GeneIn-Desktop-'+randomUUID().slice(0,8)};await this.save();
  }
  async save() {
    const file=path.join(this.dir,'runtime.json');
    try{validateState(JSON.parse(await fs.readFile(file,'utf8')));await fs.copyFile(file,file+'.bak');}catch{}
    await fs.writeFile(file+'.tmp',JSON.stringify(this.state,null,2));await fs.rename(file+'.tmp',file);
    await fs.copyFile(file,file+'.bak');
  }
  exec(args,options={}) {return run('wsl.exe',['--distribution',this.state.distro,'--user',options.root?'root':'genein','--exec',...args],{onLog:this.log,...options});}
  probe(){return probeWsl();}
  // The packaged archive never changes while the application runs.
  async sourceIdentity(){return this.archiveIdentity??=await hash(this.archive);}
  freeBytes(directory){return freeBytes(directory);}
  dataLocation(){return this.state.installLocation||this.state.dataRoot||this.dir;}
  async ownedImage(){
    const image=path.join(this.dir,'ubuntu-base.tar.gz');
    await download(rootfs.url,image,rootfs.sha256,this.log);
    const owned=path.join(this.dir,'owned-rootfs.tar');
    await fs.writeFile(owned,append(gunzipSync(await fs.readFile(image)),[['etc/genein-desktop-owner',this.state.owner]]));
    return owned;
  }
  importDistro(location,image){return run('wsl.exe',['--import',this.state.distro,location,image,'--version','2'],{onLog:this.log});}
  // Only before the environment exists: afterwards the virtual disk is already in place.
  async chooseDataRoot(selected){
    if(this.busy)throw new Error('Aguarde a preparação em andamento.');
    const probe=await this.probe();
    const listed=Boolean(probe.wsl)&&!probe.listingUnknown;
    if(this.state.ready||listed&&probe.names.includes(this.state.distro)||this.state.installLocation&&!listed)
      throw new Error('O ambiente já foi criado, ou sua existência não pôde ser conferida. O local dos dados não pode ser alterado por aqui; nada foi modificado.');
    const root=selected===null?null:await validateDataRoot(selected);
    if(root)this.state.dataRoot=root;else delete this.state.dataRoot;
    // A location recorded by an import that never completed no longer applies.
    delete this.state.installLocation;
    await this.save();
    return this.dataLocation();
  }
  async checkPrepareSpace(exists,build){
    const location=exists&&this.state.installLocation||this.state.dataRoot||this.dir;
    const needsEnvironment=!(exists&&this.state.ready&&this.state.bundle==='/home/genein/runtimes/'+build.environment_id);
    let free;
    try{free=await this.freeBytes(location);}
    catch(error){this.log('Espaço livre não medido ('+error.message+'); a preparação continuará.\n');return;}
    const result=assessPrepareSpace(free,{needsEnvironment});
    if(result.level==='block')throw new Error(result.message);
    this.log(result.message+'\n');
  }
  // Removes only incomplete dependency prefixes, after the caller confirms the measured size.
  async cleanup(confirm){
    if(this.busy)throw new Error('Aguarde a preparação em andamento.');
    this.busy=true;
    try{
      await this.owned();
      const script=await fs.readFile(path.join(this.scripts,'cleanup.sh'),'utf8');
      const [bytes,count]=(await this.exec(['bash','-s','--','measure','/home/genein'],{input:script,onLog:()=>{}})).split(/\s+/).map(Number);
      if(!Number.isSafeInteger(bytes)||!Number.isSafeInteger(count))throw new Error('Resposta inválida da medição de instalações interrompidas.');
      if(!count)return {message:'Não há instalações interrompidas para remover.',removed:0,bytes:0};
      if(!await confirm({bytes,count}))return {cancelled:true};
      const removed=Number(await this.exec(['bash','-s','--','remove','/home/genein'],{input:script}));
      if(!Number.isSafeInteger(removed))throw new Error('Resposta inválida da remoção de instalações interrompidas.');
      return {removed,bytes,message:`${removed} instalação(ões) interrompida(s) removida(s): até cerca de ${(bytes/GIB).toFixed(1).replace('.',',')} GB dentro do ambiente; parte pode continuar ocupada pelo cache de pacotes, que é mantido. O arquivo de disco no Windows não diminui automaticamente.`};
    }finally{this.busy=false;}
  }
  async owned() {const value=await this.exec(['cat','/etc/genein-desktop-owner'],{root:true,onLog:()=>{}});if(value!==this.state.owner)throw new Error('Esta distribuição não pertence a esta instalação. Nenhuma alteração foi feita.');}
  async preflight(source=this.state.source,bundle=this.state.bundle){
    if(!/^\/home\/genein\/apps\/[a-f0-9]{64}$/.test(source||'')||!/^\/home\/genein\/runtimes\/[a-f0-9]{64}$/.test(bundle||''))throw new Error('Caminhos do ambiente inválidos. Prepare/Repare o ambiente.');
    const input=await fs.readFile(path.join(this.scripts,'preflight.py'),'utf8');
    const raw=await this.exec([bundle+'/env/bin/python','-',source,bundle],{input,timeout:30000,allowedCodes:[0,2],onLog:()=>{}});
    const result=JSON.parse(raw);
    if(result.schema!==1||result.scope!=='desktop-dependencies'||typeof result.ready!=='boolean'||!Array.isArray(result.errors)||typeof result.message!=='string'||result.ready&&result.errors.length)throw new Error('Resposta inválida da verificação de dependências.');
    return result;
  }
  windowsBootTime() {
    return this.bootTimePromise??=run('powershell.exe',['-NoProfile','-NonInteractive','-Command',
      '(Get-CimInstance Win32_OperatingSystem -Property LastBootUpTime -ErrorAction Stop).LastBootUpTime.ToUniversalTime().ToString("o")'],{timeout:10000})
      .then(value=>{
        const bootTime=Date.parse(value);
        if(!Number.isFinite(bootTime))throw new Error('Hora de inicialização do Windows ausente.');
        return bootTime;
      }).catch(()=>Date.now()-os.uptime()*1000);
  }
  async windowsRestartStatus() {
    const pending=this.state.windowsSetup;
    if(!pending?.restartRequired||Math.abs(await this.windowsBootTime()-pending.bootTime)>5000)return null;
    const reopening=pending.resumeRegistered?'O Gene-In está programado para reabrir no próximo logon.':'Depois do logon, abra o Gene-In pelo menu Iniciar.';
    return {ready:false,wsl:false,restartPending:true,phase:'windows-restart-required',message:'Reinicie o Windows para concluir a preparação do WSL. '+reopening};
  }
  async prepareWindows(script,resumeExe) {
    if(this.busy)throw new Error('Já existe uma preparação em andamento.');
    this.busy=true;
    try {
      const pending=await this.windowsRestartStatus();
      if(pending)throw new Error(pending.message);
      const bootTime=await this.windowsBootTime();
      const output=await run('powershell.exe',['-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',script,
        ...(resumeExe?['-ResumeExe',resumeExe]:[])]);
      const {exitCode,resumeRegistered,resumeError}=JSON.parse(output);
      if(![0,3010].includes(exitCode)||typeof resumeRegistered!=='boolean')throw new Error('Resposta inválida da preparação do Windows.');
      const restartRequired=exitCode===3010||!(await this.probe()).wsl;
      this.state.phase='windows-prepared';
      this.state.windowsSetup={bootTime,restartRequired,resumeRegistered};
      await this.save();
      if(resumeError)this.log('Reabertura automática: '+resumeError+'\n');
      return {message:(await this.windowsRestartStatus())?.message??windowsReadyMessage};
    } finally {this.busy=false;}
  }
  async status() {
    if(process.platform!=='win32'||process.arch!=='x64')return {ready:false,message:'Esta versão requer Windows x64 e WSL2.'};
    if(Number(os.release().split('.')[2])<22000)return {ready:false,wsl:false,phase:'unsupported-windows',message:'Esta candidata requer Windows 11 x64 (build 22000 ou posterior).'};
    try {
      const pending=await this.windowsRestartStatus();
      if(pending)return pending;
      const probe=await this.probe();
      if(!probe.wsl||probe.error)return {ready:false,...probe};
      if(this.state.windowsSetup&&this.state.phase==='windows-prepared'){
        this.state.phase='windows-resumed';await this.save();
        this.log(windowsReadyMessage+'\n');
      }
      const installed=probe.listingUnknown?await this.exec(['test','-f','/etc/genein-desktop-owner'],{root:true,onLog:()=>{}}).then(()=>true,()=>false):probe.names.includes(this.state.distro);
      if(!installed)return {ready:false,wsl:true,installed:false,message:this.state.windowsSetup?windowsReadyMessage:'Prepare o ambiente para começar. Os demais ambientes WSL serão preservados.'};
      await this.owned();
      const identity=await this.sourceIdentity();
      if(!this.state.ready)return {ready:false,wsl:true,message:'O ambiente precisa ser preparado.'};
      await this.exec(['test','-x',this.state.bundle+'/env/bin/python']);
      const preflight=await this.preflight();
      if(!preflight.ready)return {ready:false,wsl:true,phase:'dependencies-missing',preflight,message:preflight.message};
      const updateAvailable=this.state.sourceHash!==identity;
      return {ready:true,wsl:true,distro:this.state.distro,updateAvailable,preflight,message:updateAvailable?'Dependências da versão anterior verificadas. Há uma atualização disponível; prepare quando desejar. Entradas e banco serão validados por execução.':preflight.message};
    } catch(e) {return {ready:false,wsl:true,...wslDiagnostic(e)};}
  }
  async prepare() {
    if(this.busy)throw new Error('Já existe uma preparação em andamento.');this.busy=true;
    try {
      const pending=await this.windowsRestartStatus();
      if(pending)throw new Error(pending.message);
      const probe=await this.probe();if(!probe.wsl||probe.error)throw new Error(probe.message);
      const names=probe.names;
      if(probe.listingUnknown){try{await this.owned();names.push(this.state.distro);}catch{}}
      const build=JSON.parse(await fs.readFile(path.join(path.dirname(this.archive),'build.json'),'utf8'));
      if(!/^[a-f0-9]{64}$/.test(build.environment_id))throw new Error('Identidade de dependências ausente no pacote.');
      const exists=names.includes(this.state.distro);
      // Refuse before downloading or importing anything when the disk clearly cannot hold it.
      await this.checkPrepareSpace(exists,build);
      if(!exists) {
        const ownedImage=await this.ownedImage();
        const base=this.state.dataRoot||this.dir;
        await fs.mkdir(base,{recursive:true});
        this.state.phase='importing';this.state.installLocation=path.join(base,'linux-'+randomUUID().slice(0,8));await this.save();
        await this.importDistro(this.state.installLocation,ownedImage);
        // The distribution now holds its own copy; the compressed download stays for a repeat.
        await fs.unlink(ownedImage).catch(error=>this.log('Imagem temporária não removida: '+error.message+'\n'));
      }
      await this.owned();
      const identity=await this.sourceIdentity();
      if(this.state.ready&&(this.state.dataSchema||1)!==build.data_schema){
        const hasData=await this.exec(['bash','-c','find /home/genein/work/data /home/genein/work/results /home/genein/work/blastdb /home/genein/work/db -type f -print -quit'],{onLog:()=>{}});
        if(hasData){
          const backup=this.state.lastBackup;
          if(!backup||backup.sourceHash!==this.state.sourceHash||await hash(backup.path)!==backup.sha256)throw new Error('Há dados no ambiente. Exporte um backup verificado antes de atualizar. A versão anterior foi preservada.');
        }
      }
      this.state.phase='preparing';await this.save();
      this.state.pendingSource='/home/genein/apps/'+identity;
      this.state.prepareOperation=randomUUID();await this.save();
      const setup=await fs.readFile(path.join(this.scripts,'prepare.sh'),'utf8');
      await this.exec(['setsid','--wait','bash','-s','--',linuxPath(this.archive),identity,build.environment_id,this.state.prepareOperation],{root:true,input:setup});
      await this.exec(['test','-f',this.state.pendingSource+'/.runtime-ready'],{onLog:()=>{}});
      await this.exec(['test','-x','/home/genein/runtimes/'+build.environment_id+'/env/bin/python'],{onLog:()=>{}});
      const preflight=await this.preflight(this.state.pendingSource,'/home/genein/runtimes/'+build.environment_id);
      if(!preflight.ready)throw new Error(preflight.message);
      const prior=this.state.source;
      if(prior&&prior!==this.state.pendingSource)this.state.previous={source:prior,bundle:this.state.bundle,sourceHash:this.state.sourceHash,sessionProtocol:this.state.sessionProtocol||1,dataSchema:this.state.dataSchema||1};
      this.state.source=this.state.pendingSource;this.state.sourceHash=identity;
      this.state.bundle='/home/genein/runtimes/'+build.environment_id;
      this.state.sessionProtocol=build.session_protocol;this.state.dataSchema=build.data_schema;
      this.state.ready=true;this.state.phase='ready';await this.save();
      const status=await this.status();if(!status.ready)throw new Error(status.message);
      if(this.state.windowsSetup){delete this.state.windowsSetup;await this.save();}
      this.log('Preparação concluída.\n');return status;
    } catch(error){
      const diagnostic=wslDiagnostic(error);
      if(diagnostic.phase==='windows-restart-required')throw new Error(diagnostic.message,{cause:error});
      throw error;
    } finally {this.busy=false;}
  }
  async validateBackupDestination(destination,includeBanks=false){
      linuxPath(destination);
      try{await fs.stat(destination);throw new Error('Escolha um nome novo para preservar o backup anterior.');}catch(e){if(e.code!=='ENOENT')throw e;}
      await this.ensureDrive(destination);
      const dirs=['data','results','config','logs',...(includeBanks?['db','blastdb']:[])];
      const sizes=await this.exec(['bash','-s','--','measure','/home/genein/work',...dirs],{input:await fs.readFile(path.join(this.scripts,'backup.sh'),'utf8'),onLog:()=>{}});
      const bytes=sizes.split(/\r?\n/).reduce((sum,line)=>sum+Number(line.split(/\s+/)[0]||0),0);
      const volume=await fs.statfs(path.dirname(destination));
      if(volume.bavail*volume.bsize<bytes*2.1+1024**3)throw new Error('Espaço insuficiente no destino do backup.');
      return dirs;
  }
  async backup(destination,includeBanks=false){
    if(this.busy)throw new Error('Aguarde a preparação.');
    this.busy=true;
    let partialIdentity;
    let publishedIdentity, checksumVerified=false;
    try{
      await this.owned();
      const dirs=await this.validateBackupDestination(destination,includeBanks);
      const script=await fs.readFile(path.join(this.scripts,'backup.sh'),'utf8');
      await this.exec(['bash','-s','--','create','/home/genein/work',linuxPath(destination),...dirs],{input:script});
      partialIdentity=await fs.stat(destination+'.partial',{bigint:true});
      const stagedHash=await hash(destination+'.partial');
      try{await fs.link(destination+'.partial',destination);}
      catch(error){if(!['ENOTSUP','EOPNOTSUPP','EPERM','EISDIR','ENOSYS'].includes(error.code))throw error;await fs.copyFile(destination+'.partial',destination,constants.COPYFILE_EXCL);}
      publishedIdentity=await fs.lstat(destination,{bigint:true});
      const checksum=await hash(destination);
      if(checksum!==stagedHash)throw new Error('O backup não passou na verificação de integridade.');
      checksumVerified=true;
      await fs.unlink(destination+'.partial');
      this.state.lastBackup={path:destination,sha256:checksum,sourceHash:this.state.sourceHash,includesBanks:includeBanks,createdAt:new Date().toISOString()};await this.save();
      await fs.writeFile(destination+'.sha256',checksum+'  '+path.basename(destination)+'\n');
      return {message:'Backup exportado e verificado: '+destination};
    }finally{
      for(const [file,identity] of [[destination+'.partial',partialIdentity],[destination,checksumVerified?null:publishedIdentity]]){
        if(!identity)continue;
        try{const current=await fs.lstat(file,{bigint:true});if(current.dev===identity.dev&&current.ino===identity.ino&&!current.isSymbolicLink())await fs.unlink(file);}
        catch(error){if(error.code!=='ENOENT')this.log('Não foi possível limpar o arquivo incompleto do backup '+file+': '+error.message+'\n');}
      }
      this.busy=false;
    }
  }
  // Optional assembler: a separate prefix inside the distribution, never the scientific environment.
  async installBuilder(){
    if(this.busy)throw new Error('Aguarde a preparação em andamento.');
    const status=await this.status();
    if(!status.ready)throw new Error(status.message||'Prepare o ambiente do Gene-In antes de instalar o Builder.');
    this.busy=true;
    try{
      await this.owned();
      const script=await fs.readFile(path.join(this.scripts,'install-builder.sh'),'utf8');
      await this.exec(['bash','-s','--',this.state.source,this.state.bundle],{input:script});
      this.state.builder={installedAt:new Date().toISOString(),bundle:this.state.bundle};
      await this.save();
      return {message:'Gene-In Builder instalado. Ele aparece como opção de montador em Nova análise.'};
    }finally{this.busy=false;}
  }
  async builderInstalled(){
    if(!this.state.ready||this.state.builder?.bundle!==this.state.bundle)return false;
    return this.exec(['test','-f',this.state.bundle+'/builder-env/.builder-ready'],{onLog:()=>{}}).then(()=>true,()=>false);
  }
  async cancelPrepare(){
    if(!this.busy||!this.state.prepareOperation)return {message:'Não há preparação ativa.'};
    await this.owned();
    await this.exec(['bash','-s','--',this.state.prepareOperation],{root:true,input:await fs.readFile(path.join(this.scripts,'cancel-prepare.sh'),'utf8')});
    return {message:'Cancelamento solicitado. Aguarde o encerramento; depois você poderá repetir a preparação.'};
  }
  async ensureDrive(file){
    linuxPath(file);
    const drive=file[0].toLowerCase();
    await this.owned();
    const script='set -eu\n[ ! -L "/mnt/$1" ]\nmkdir -p "/mnt/$1"\nmountpoint -q "/mnt/$1" || mount -t drvfs "$1:" "/mnt/$1"\n';
    await this.exec(['bash','-s','--',drive],{root:true,input:script});
  }
  async launch() {
    const status=await this.status();
    if(!status.ready)throw new Error(status.message||'Prepare o ambiente antes de abrir o Gene-In.');
    await this.owned();
    const token=sessionToken();const ready='/home/genein/.desktop-ready-'+randomUUID();
    const modern=(this.state.sessionProtocol||1)>=2;
    const script=await fs.readFile(path.join(this.scripts,'mount-data.sh'),'utf8')+'\nexec runuser -u genein -- bash "$1/desktop/linux/launch.sh" "$1" "$2" "$3"'+(modern?' --session-stdin':'')+'\n';
    const args=['-d',this.state.distro,'-u','root','--exec','bash',...(modern?['-c',script,'genein-launch']:['-s','--']),this.state.source,this.state.bundle,ready];
    const child=spawn('wsl.exe',args,{windowsHide:true,env:{...process.env,WSL_UTF8:'1'},stdio:['pipe','pipe','pipe']});
    let launchError=null;child.once('error',e=>{launchError=e;});child.stdin.on('error',e=>{launchError=e;});
    // Modern sessions retain this pipe: EOF is independent of heartbeat/network.
    if(modern)child.stdin.write(token+'\n');
    else{
      const ticks=await run('powershell.exe',['-NoProfile','-NonInteractive','-Command',`(Get-Process -Id ${process.pid}).StartTime.ToUniversalTime().Ticks`]);
      if(!/^\d+$/.test(ticks))throw new Error('A versão anterior requer identificação Windows disponível.');
      child.stdin.end('export GENEIN_DESKTOP_TOKEN='+token+'\nexport GENEIN_DESKTOP_OWNER_PID='+process.pid+'\nexport GENEIN_DESKTOP_OWNER_TICKS='+ticks+'\n'+script);
    }
    child.stdout.on('data',b=>this.log(b.toString()));child.stderr.on('data',b=>this.log(b.toString()));
    for(let i=0;i<120;i++) {
      if(launchError||child.exitCode!==null)throw launchError||new Error('O ambiente encerrou antes de abrir o painel. Consulte o diagnóstico.');
      try {
        const url=await this.exec(['cat',ready],{onLog:()=>{}});
        if(!validBackend(url))throw new Error('Endereço de inicialização inválido.');
        await authenticateBackend(url,token);
        const response=await fetch(url+'api/desktop/health',{headers:{'X-GeneIn-Session':token},signal:AbortSignal.timeout(1500)});
        const health=await response.json();
        if(response.ok&&health.protocol===1){await this.exec(['rm','-f',ready],{onLog:()=>{}});return {url,token,child};}
      } catch {}
      await new Promise(r=>setTimeout(r,500));
    }
    child.kill();throw new Error('O painel não respondeu. Tente abrir novamente. Se persistir, confira no diagnóstico se o ambiente iniciou e se o WSL encaminha localhost ao Windows (localhostForwarding em .wslconfig).');
  }
}
module.exports={WslRuntime,run,hash,download,decode,probeWsl,validateState,authenticateBackend,wslDiagnostic};
