// SPDX-License-Identifier: GPL-3.0-or-later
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
// Full paths: CreateProcess searches the application folder before System32, so a short
// name could pick up a wsl.exe or powershell.exe dropped next to the app (64-bit build only).
const SYSTEM32=path.win32.join(process.env.SystemRoot||process.env.SYSTEMROOT||'C:\\Windows','System32');
const WSL_EXE=process.platform==='win32'?path.win32.join(SYSTEM32,'wsl.exe'):'wsl.exe';
const POWERSHELL_EXE=process.platform==='win32'?path.win32.join(SYSTEM32,'WindowsPowerShell','v1.0','powershell.exe'):'powershell.exe';
const prepareLabel='Preparar / reparar Gene-In Desktop';
const windowsReadyMessage=`O WSL está disponível. Clique em “${prepareLabel}” para criar o ambiente próprio do aplicativo e instalar as ferramentas.`;
const firstPrepareMessage=`O WSL está disponível. Clique em “${prepareLabel}” para criar o ambiente próprio do aplicativo. Ubuntu, Debian e outras distribuições existentes são preservadas.`;

function decode(buffer){return buffer.includes(0)?buffer.toString('utf16le').replaceAll('\0',''):buffer.toString('utf8');}
function run(file,args,{input,onLog=()=>{},timeout=0,env,allowedCodes=[0],signal}={}) {
  return new Promise((resolve,reject)=>{
    const child=spawn(file,args,{windowsHide:true,env:{...process.env,...env,WSL_UTF8:'1'},signal,stdio:['pipe','pipe','pipe']});
    let output='',error='';
    child.stdout.on('data',b=>{const s=decode(b);output+=s;onLog(s);});
    child.stderr.on('data',b=>{const s=decode(b);error+=s;onLog(s);});
    child.once('error',reject);
    let timedOut=false;
    const timer=timeout?setTimeout(()=>{timedOut=true;child.kill();},timeout):null;
    child.once('close',code=>{clearTimeout(timer);if(!timedOut&&allowedCodes.includes(code))resolve(output.trim());else{const e=new Error((timedOut?`${path.basename(file)} não respondeu em ${Math.round(timeout/1000)} s. `:'')+(error||output||`Processo terminou com código ${code}`).slice(-5000));e.code=code;e.timedOut=timedOut;reject(e);}});
    child.stdin.on('error',()=>{});child.stdin.end(input||'');
  });
}
function validateState(value){
  if(value?.schema!==1||!/^GeneIn-Desktop-[a-f0-9]{8}$/.test(value.distro)||!/^[-a-f0-9]{36}$/.test(value.owner))throw new Error('Identidade do ambiente inválida.');
  return value;
}
function wslDiagnostic(error){
  const detail=String(error?.message||error);
  if(error?.timedOut||WSL_TIMEOUT.test(detail))return wslFailure(detail,undefined,'timeout');
  if(/HCS_E_SERVICE_NOT_AVAILABLE|HCS_E_HYPERV_NOT_INSTALLED|0x80370102|WSL_E_WSL_OPTIONAL_COMPONENT_REQUIRED/i.test(detail))return {phase:'windows-restart-required',message:'O Windows/WSL2 ainda não disponibilizou a virtualização necessária. Se acabou de habilitar os recursos, reinicie o Windows e abra o Gene-In novamente; depois repita Preparar/Reparar. Se persistir, verifique os requisitos do WSL2/virtualização. Nenhuma análise foi liberada. Diagnóstico: '+detail};
  return {phase:'runtime-error',message:detail};
}
// Windows reports these conditions in the user's language; the error codes are stable across languages.
const NO_DISTRIBUTIONS=/WSL_E_DEFAULT_DISTRO_NOT_FOUND|has no installed distributions|não tem distribuições instaladas|no tiene distribuciones instaladas/i;
const WSL_ABSENT=/WSL_E_WSL_OPTIONAL_COMPONENT_REQUIRED|0x8007019e|optional component is not enabled|componente opcional|Windows Subsystem for Linux is not installed|Subsistema do Windows para Linux não está instalado|Subsistema de Windows para Linux no está instalado/i;
const WSL_SERVICE_TIMEOUT=/HCS_E_CONNECTION_TIMEOUT|0x80370109/i;
const WSL_TIMEOUT=/HCS_E_CONNECTION_TIMEOUT|0x80370109|wsl\.exe não respondeu em \d+ s/i;
const WSL_FAILURES=[
  ['timeout',WSL_TIMEOUT,'O WSL excedeu o tempo de resposta. Aguarde alguns segundos e clique em “Verificar novamente”. Se o erro voltar, feche o Gene-In Desktop, abra o PowerShell e execute wsl --shutdown (isso também encerra outras distribuições WSL abertas, como Ubuntu); depois abra o Gene-In Desktop de novo. Se ainda assim persistir, clique em “Salvar diagnóstico”.'],
  ['access',/E_ACCESSDENIED|0x80070005|access is denied|acesso negado|acceso denegado/i,
    'O Windows negou o acesso ao WSL nesta conta.'],
  ['virtualization',/HCS_E_HYPERV_NOT_INSTALLED|0x80370102|0x80370114|WSL_E_VM_MODE|virtuali[sz]a(tion|ção|ción)|Virtual Machine Platform|Plataforma de Máquina Virtual/i,
    'A virtualização necessária ao WSL2 não está disponível.'],
  ['service',/LxssManager|WslService|0x80070422|0x8007042c|0x800706ba|0x800706be|0x8007043c|service (cannot|could not|has not|did not)|serviço/i,
    'O serviço do WSL não respondeu.'],
];
const absentMessage='O WSL não está habilitado neste Windows. Clique em “Habilitar WSL no Windows” e aceite o pedido de administrador. Se o Windows pedir, reinicie e depois abra o Gene-In Desktop pelo menu Iniciar.';
function wslFailure(detail,fallback='Não foi possível consultar o WSL.',knownFailure){
  const [kind,,summary]=WSL_FAILURES.find(([name,pattern])=>knownFailure?name===knownFailure:pattern.test(detail))||['unknown',null,fallback];
  if(kind==='timeout')return {wsl:false,error:true,phase:'wsl-timeout',failure:kind,canEnableWsl:false,detail,message:summary+' Erro original: '+detail};
  return {wsl:false,error:true,phase:'wsl-error',failure:kind,canEnableWsl:kind==='virtualization',detail,
    message:summary+' Nada foi alterado. Use “Verificar novamente” depois de corrigir a causa ou salve o diagnóstico. Erro original: '+detail};
}
function unlistedFailure(detail){
  return {...wslFailure(detail,'O WSL respondeu, mas a lista de distribuições não pôde ser lida, então a preparação não é segura.'),failure:'listing',canEnableWsl:false};
}
function listedNames(output){return output.split(/\r?\n/).map(x=>x.trim()).filter(x=>/^[\w .-]+$/.test(x));}
// The distribution list decides first: old WSL installs may reject --version yet list (or have no) distributions.
async function probeWsl(execute=run){
  let listing;
  try{
    const output=await execute(WSL_EXE,['--list','--quiet'],{timeout:15000});
    return {wsl:true,names:NO_DISTRIBUTIONS.test(output)?[]:listedNames(output)};
  }catch(error){listing=error;}
  const detail=String(listing?.message||listing).trim();
  // Some WSL releases exit with 1 and print nothing when no distribution exists yet.
  if(listing?.code===1&&/^Processo terminou com código 1$/.test(detail))return {wsl:true,names:[]};
  if(listing?.code==='ENOENT')return {wsl:false,phase:'wsl-unavailable',canEnableWsl:true,message:absentMessage,detail};
  if(NO_DISTRIBUTIONS.test(detail))return {wsl:true,names:[]};
  if(WSL_ABSENT.test(detail))return {wsl:false,phase:'wsl-unavailable',canEnableWsl:true,message:absentMessage,detail};
  if(!listing?.timedOut&&!WSL_FAILURES.some(([,pattern])=>pattern.test(detail))){
    // An unrecognised listing failure: --version answering only allows checking a distribution that already exists.
    try{await execute(WSL_EXE,['--version'],{timeout:15000});return {wsl:true,names:[],listingUnknown:true,message:detail,detail};}
    catch(version){return wslFailure(detail+'\n'+String(version?.message||version).trim());}
  }
  return wslFailure(detail,undefined,listing?.timedOut?'timeout':undefined);
}
// Waits for the backend's ready file. One slow wsl.exe read is retried, as before
// the timeouts existed; the WSL service's own timeout code, or several reads in a
// row without an answer, stop the wait with the WSL diagnosis.
async function waitForBackend({read,check,failure,stderr,timeoutMs=120000,slowLimit=3,pause=ms=>new Promise(r=>setTimeout(r,ms)),now=Date.now}){
  const deadline=now()+timeoutMs;let slow=0;
  while(now()<deadline){
    if(WSL_SERVICE_TIMEOUT.test(stderr()))throw new Error(stderr().trim());
    const ended=failure();if(ended)throw ended;
    try{
      const url=await read();slow=0;
      const result=await check(url);
      if(result)return result;
    }catch(error){
      if(WSL_SERVICE_TIMEOUT.test(error.message))throw error;
      if(error.timedOut||WSL_TIMEOUT.test(error.message)){if(++slow>=slowLimit)throw error;}
      else slow=0;
    }
    await pause(500);
  }
  throw new Error('O painel não respondeu. Tente abrir novamente. Se persistir, confira no diagnóstico se o ambiente iniciou e se o WSL encaminha localhost ao Windows (localhostForwarding em .wslconfig).');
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
// What the window says when it is closed during an operation of the runtime (activity).
function quitPrompt(activity){
  if(activity==='builder')return {message:'A instalação do montador Gene-In Builder está em andamento.',
    detail:'Fechar agora interromperia o download. Aguarde o fim ou cancele a instalação; o ambiente principal do Gene-In não é alterado.',
    buttons:['Aguardar','Cancelar a instalação do Builder'],cancellable:true};
  if(activity==='prepare')return {message:'Há uma preparação do ambiente em andamento.',
    detail:'Aguarde o fim ou solicite o cancelamento; depois você poderá repetir a preparação.',
    buttons:['Aguardar','Solicitar cancelamento da preparação'],cancellable:true};
  const names={backup:'Há um backup em andamento.',cleanup:'Há uma limpeza de instalações interrompidas em andamento.',windows:'Há uma preparação do Windows em andamento.'};
  return {message:names[activity]||'Há uma operação do ambiente em andamento.',
    detail:'Esta operação não pode ser cancelada por aqui. Aguarde o fim para fechar o aplicativo.',buttons:['Aguardar'],cancellable:false};
}
// Messages the Builder installer prints as its last line for refusals the user can act on.
const BUILDER_REFUSALS=new Set([3,4,5]);

class WslRuntime {
  constructor(dataDir,sourceArchive,scriptsDir,onLog=()=>{}) {
    this.dir=dataDir;this.archive=sourceArchive;this.scripts=scriptsDir;this.log=onLog;this.busy=false;this.activity=null;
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
  exec(args,options={}) {return run(WSL_EXE,['--distribution',this.state.distro,'--user',options.root?'root':'genein','--exec',...args],{onLog:this.log,...options});}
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
  importDistro(location,image){return run(WSL_EXE,['--import',this.state.distro,location,image,'--version','2'],{onLog:this.log});}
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
    this.busy=true;this.activity='cleanup';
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
    }finally{this.busy=false;this.activity=null;}
  }
  async owned() {const value=await this.exec(['cat','/etc/genein-desktop-owner'],{root:true,onLog:()=>{},timeout:15000});if(value!==this.state.owner)throw new Error('Esta distribuição não pertence a esta instalação. Nenhuma alteração foi feita.');}
  async preflight(source=this.state.source,bundle=this.state.bundle){
    if(!/^\/home\/genein\/apps\/[a-f0-9]{64}$/.test(source||'')||!/^\/home\/genein\/runtimes\/[a-f0-9]{64}$/.test(bundle||''))throw new Error('Caminhos do ambiente inválidos. Prepare/Repare o ambiente.');
    const input=await fs.readFile(path.join(this.scripts,'preflight.py'),'utf8');
    const raw=await this.exec([bundle+'/env/bin/python','-',source,bundle],{input,timeout:30000,allowedCodes:[0,2],onLog:()=>{}});
    const result=JSON.parse(raw);
    if(result.schema!==1||result.scope!=='desktop-dependencies'||typeof result.ready!=='boolean'||!Array.isArray(result.errors)||typeof result.message!=='string'||result.ready&&result.errors.length)throw new Error('Resposta inválida da verificação de dependências.');
    return result;
  }
  windowsBootTime() {
    return this.bootTimePromise??=run(POWERSHELL_EXE,['-NoProfile','-NonInteractive','-Command',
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
    this.busy=true;this.activity='windows';
    try {
      const pending=await this.windowsRestartStatus();
      if(pending)throw new Error(pending.message);
      const bootTime=await this.windowsBootTime();
      const output=await run(POWERSHELL_EXE,['-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',script,
        ...(resumeExe?['-ResumeExe',resumeExe]:[])]);
      const {exitCode,resumeRegistered,resumeError}=JSON.parse(output);
      if(![0,3010].includes(exitCode)||typeof resumeRegistered!=='boolean')throw new Error('Resposta inválida da preparação do Windows.');
      const restartRequired=exitCode===3010||!(await this.probe()).wsl;
      this.state.phase='windows-prepared';
      this.state.windowsSetup={bootTime,restartRequired,resumeRegistered};
      await this.save();
      if(resumeError)this.log('Reabertura automática: '+resumeError+'\n');
      return {message:(await this.windowsRestartStatus())?.message??windowsReadyMessage};
    } finally {this.busy=false;this.activity=null;}
  }
  async status() {
    if(process.platform!=='win32'||process.arch!=='x64')return {ready:false,message:'Esta versão requer Windows x64 e WSL2.'};
    if(Number(os.release().split('.')[2])<22000)return {ready:false,wsl:false,phase:'unsupported-windows',message:'Esta candidata requer Windows 11 x64 (build 22000 ou posterior).'};
    try {
      const pending=await this.windowsRestartStatus();
      if(pending)return pending;
      const probe=await this.probe();
      // The original WSL answer goes to the diagnostic once, so a saved diagnostic carries it.
      if(probe.detail&&probe.detail!==this.lastProbeDetail)this.log('Consulta ao WSL: '+probe.detail+'\n');
      this.lastProbeDetail=probe.detail;
      if(!probe.wsl||probe.error)return {ready:false,...probe};
      if(this.state.windowsSetup&&this.state.phase==='windows-prepared'){
        this.state.phase='windows-resumed';await this.save();
        this.log(windowsReadyMessage+'\n');
      }
      const installed=probe.listingUnknown?await this.exec(['test','-f','/etc/genein-desktop-owner'],{root:true,onLog:()=>{},timeout:15000}).then(()=>true,error=>{if(error.timedOut||WSL_TIMEOUT.test(error.message))throw error;return false;}):probe.names.includes(this.state.distro);
      // Without the list the app cannot tell whether WSL can host a new distribution: no preparation until it can.
      if(probe.listingUnknown&&!installed)return {ready:false,...unlistedFailure(probe.detail)};
      if(!installed)return {ready:false,wsl:true,installed:false,message:this.state.windowsSetup?windowsReadyMessage:firstPrepareMessage};
      await this.owned();
      const identity=await this.sourceIdentity();
      if(!this.state.ready)return {ready:false,wsl:true,message:'O ambiente precisa ser preparado.'};
      await this.exec(['test','-x',this.state.bundle+'/env/bin/python'],{timeout:15000});
      const preflight=await this.preflight();
      if(!preflight.ready)return {ready:false,wsl:true,phase:'dependencies-missing',preflight,message:preflight.message};
      const updateAvailable=this.state.sourceHash!==identity;
      return {ready:true,wsl:true,distro:this.state.distro,updateAvailable,preflight,message:updateAvailable?'Dependências da versão anterior verificadas. Há uma atualização disponível; prepare quando desejar. Entradas e banco serão validados por execução.':preflight.message};
    } catch(e) {
      const diagnostic=wslDiagnostic(e);
      if(diagnostic.phase==='wsl-timeout'&&diagnostic.detail!==this.lastRuntimeTimeout)this.log(diagnostic.message+'\n');
      this.lastRuntimeTimeout=diagnostic.detail;
      return {ready:false,wsl:true,...diagnostic};
    }
  }
  async prepare() {
    if(this.busy)throw new Error('Já existe uma preparação em andamento.');this.busy=true;this.activity='prepare';
    try {
      const pending=await this.windowsRestartStatus();
      if(pending)throw new Error(pending.message);
      const probe=await this.probe();if(!probe.wsl||probe.error)throw new Error(probe.message);
      const names=probe.names;
      if(probe.listingUnknown){
        try{await this.owned();names.push(this.state.distro);}
        catch{throw new Error(unlistedFailure(probe.detail).message);}
      }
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
      const status=await this.activate(identity,build);
      if(this.state.windowsSetup){delete this.state.windowsSetup;await this.save();}
      this.log('Preparação concluída.\n');return status;
    } catch(error){
      const diagnostic=wslDiagnostic(error);
      // A WSL that stops answering mid-preparation gets the same guidance as the status screen.
      if(['windows-restart-required','wsl-timeout'].includes(diagnostic.phase)){
        if(diagnostic.phase==='wsl-timeout')this.log(diagnostic.message+'\n');
        throw new Error(diagnostic.message,{cause:error});
      }
      throw error;
    } finally {this.busy=false;this.activity=null;}
  }
  // Switches to the prepared version; if it does not come up and the data schema is
  // unchanged, the version that was active is restored.
  async activate(identity,build){
    const prior=this.state.source;
    // What was active before the switch; restored if the new version does not come up.
    const active=prior&&this.state.ready&&prior!==this.state.pendingSource?{source:prior,bundle:this.state.bundle,sourceHash:this.state.sourceHash,sessionProtocol:this.state.sessionProtocol||1,dataSchema:this.state.dataSchema||1}:null;
    const earlier=this.state.previous;
    if(active)this.state.previous=active;
    this.state.source=this.state.pendingSource;this.state.sourceHash=identity;
    this.state.bundle='/home/genein/runtimes/'+build.environment_id;
    this.state.sessionProtocol=build.session_protocol;this.state.dataSchema=build.data_schema;
    this.state.ready=true;this.state.phase='ready';delete this.state.failedSource;await this.save();
    const status=await this.status();
    if(!status.ready){
      // Same data schema only: the previous version can read the data as it is.
      if(active&&active.dataSchema===build.data_schema){
        const failed=this.state.source;
        Object.assign(this.state,{source:active.source,bundle:active.bundle,sourceHash:active.sourceHash,sessionProtocol:active.sessionProtocol,dataSchema:active.dataSchema,ready:true,phase:'ready'});
        // The record of the version before this one is kept: "previous" never names the version active again.
        if(earlier)this.state.previous=earlier;else delete this.state.previous;
        // The new apps/<hash> stays (its data folders are bind mounts of work/, never removed here);
        // a new Prepare reuses it. It is recorded for the diagnostic.
        this.state.failedSource=failed;
        delete this.state.pendingSource;await this.save();
        this.log('A versão nova não ficou pronta: '+status.message+'\nA versão anterior foi reativada; os dados não foram alterados. A pasta da versão nova ('+failed+') fica para a próxima tentativa.\n');
        throw new Error('A versão nova não ficou pronta e a versão anterior foi reativada. Seus dados não foram alterados. Consulte o diagnóstico e tente Preparar/reparar novamente. Detalhe: '+status.message);
      }
      throw new Error(status.message);
    }
    return status;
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
    this.busy=true;this.activity='backup';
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
      this.busy=false;this.activity=null;
    }
  }
  // Optional assembler: a separate prefix inside the distribution, never the scientific environment.
  // Runs like the preparation: under setsid with an operation id, so Cancel (cancelPrepare) can stop
  // the whole process group, and with its output in the setup log. Also updates an older Builder.
  async installBuilder(){
    if(this.busy)throw new Error('Aguarde a preparação em andamento.');
    const status=await this.status();
    if(!status.ready)throw new Error(status.message||'Prepare o ambiente do Gene-In antes de instalar o Gene-In Builder.');
    this.busy=true;this.activity='builder';
    this.builderOperation=randomUUID();this.builderCancelRequested=false;
    try{
      await this.owned();
      const script=await fs.readFile(path.join(this.scripts,'install-builder.sh'),'utf8');
      this.log('Instalando o montador Gene-In Builder…\n');
      try{
        await this.exec(['setsid','--wait','bash','-s','--',this.state.source,this.state.bundle,this.builderOperation],{input:script});
      }catch(error){
        if(this.builderCancelRequested)return {cancelled:true,message:'Instalação do Gene-In Builder cancelada. O ambiente principal do Gene-In não foi alterado; você pode tentar de novo.'};
        if(BUILDER_REFUSALS.has(error.code)){
          const line=String(error.message).split(/\r?\n/).map(part=>part.trim()).filter(Boolean).pop();
          if(line)throw new Error(line,{cause:error});
        }
        throw error;
      }
      this.state.builder={installedAt:new Date().toISOString(),bundle:this.state.bundle};
      await this.save();
      return {message:'Gene-In Builder instalado. Ele aparece como opção de montador em Nova análise.'};
    }finally{this.busy=false;this.activity=null;this.builderOperation=null;}
  }
  async builderStatus(){
    const {source,bundle}=this.state;
    try{
      const input=await fs.readFile(path.join(this.scripts,'builder_status.py'),'utf8');
      const raw=await this.exec([bundle+'/env/bin/python','-',source,bundle],{input,timeout:15000,onLog:()=>{}});
      const status=JSON.parse(raw);
      if(!['ready','outdated','missing','incomplete','incompatible','unverified'].includes(status.state)||typeof status.message!=='string')throw new Error('Resposta inválida da verificação do Builder.');
      return status;
    }catch(error){
      const diagnostic=wslDiagnostic(error);
      this.log('Verificação do Builder: '+diagnostic.message+'\n');
      return {state:'unverified',message:'Não foi possível consultar a instalação do Gene-In Builder. Verifique o diagnóstico e tente novamente.'};
    }
  }
  async cancelPrepare(){
    if(this.busy&&this.activity==='builder'&&this.builderOperation){
      this.builderCancelRequested=true;
      await this.owned();
      await this.exec(['bash','-s','--',this.builderOperation,this.state.bundle],{root:true,input:await fs.readFile(path.join(this.scripts,'cancel-prepare.sh'),'utf8')});
      return {message:'Cancelamento da instalação do Gene-In Builder solicitado. Aguarde o encerramento.'};
    }
    if(!this.busy||this.activity!=='prepare'||!this.state.prepareOperation)return {message:'Não há preparação ativa.'};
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
    const child=spawn(WSL_EXE,args,{windowsHide:true,env:{...process.env,WSL_UTF8:'1'},stdio:['pipe','pipe','pipe']});
    let launchError=null, stderr='';
    child.once('error',e=>{launchError=e;});child.stdin.on('error',e=>{launchError=e;});
    child.stdout.on('data',b=>this.log(decode(b)));
    child.stderr.on('data',b=>{const message=decode(b);stderr=(stderr+message).slice(-5000);this.log(message);});
    try{
      // Modern sessions retain this pipe: EOF is independent of heartbeat/network.
      if(modern)child.stdin.write(token+'\n');
      else{
        const ticks=await run(POWERSHELL_EXE,['-NoProfile','-NonInteractive','-Command',`(Get-Process -Id ${process.pid}).StartTime.ToUniversalTime().Ticks`],{timeout:10000});
        if(!/^\d+$/.test(ticks))throw new Error('A versão anterior requer identificação Windows disponível.');
        child.stdin.end('export GENEIN_DESKTOP_TOKEN='+token+'\nexport GENEIN_DESKTOP_OWNER_PID='+process.pid+'\nexport GENEIN_DESKTOP_OWNER_TICKS='+ticks+'\n'+script);
      }
      return await waitForBackend({
        stderr:()=>stderr,
        failure:()=>launchError||(child.exitCode!==null||child.signalCode?new Error('O ambiente encerrou antes de abrir o painel. Consulte o diagnóstico.'):null),
        read:()=>this.exec(['cat',ready],{onLog:()=>{},timeout:5000}),
        check:async url=>{
          if(!validBackend(url))throw new Error('Endereço de inicialização inválido.');
          await authenticateBackend(url,token);
          const response=await fetch(url+'api/desktop/health',{headers:{'X-GeneIn-Session':token},signal:AbortSignal.timeout(1500)});
          const health=await response.json();
          if(!response.ok||health.protocol!==1)return null;
          await this.exec(['rm','-f',ready],{onLog:()=>{},timeout:5000}).catch(error=>this.log('Registro de abertura: '+error.message+'\n'));
          return {url,token,child};
        },
      });
    }catch(error){
      child.stdin.end();
      if(child.exitCode===null&&!child.signalCode)child.kill();
      if(WSL_TIMEOUT.test(error.message)){
        const diagnostic=wslDiagnostic(error);
        this.log(diagnostic.message+'\n');
        throw new Error(diagnostic.message,{cause:error});
      }
      throw error;
    }
  }
}
module.exports={WslRuntime,run,hash,download,decode,probeWsl,validateState,authenticateBackend,wslDiagnostic,wslFailure,waitForBackend,quitPrompt};
