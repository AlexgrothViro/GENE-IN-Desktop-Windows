'use strict';
const fs = require('node:fs/promises');
const path = require('node:path');
const os = require('node:os');
const {spawn} = require('node:child_process');
const {createHash,randomUUID} = require('node:crypto');
const {createReadStream,createWriteStream} = require('node:fs');
const {pipeline} = require('node:stream/promises');
const {Readable} = require('node:stream');
const {linuxPath,sessionToken,validBackend} = require('./policy.cjs');
const rootfs = require('./rootfs.json');
const base = require('./BASE.json');

function run(file,args,{input,onLog=()=>{},timeout=0,env}={}) {
  return new Promise((resolve,reject)=>{
    const child=spawn(file,args,{windowsHide:true,env:env||process.env,stdio:['pipe','pipe','pipe']});
    let output='',error='';
    child.stdout.on('data',b=>{const s=b.toString('utf8').replaceAll('\0','');output+=s;onLog(s);});
    child.stderr.on('data',b=>{const s=b.toString('utf8').replaceAll('\0','');error+=s;onLog(s);});
    child.once('error',reject);
    const timer=timeout?setTimeout(()=>child.kill(),timeout):null;
    child.once('close',code=>{clearTimeout(timer);code===0?resolve(output.trim()):reject(new Error((error||output||`Processo terminou com código ${code}`).slice(-5000)));});
    child.stdin.on('error',()=>{});child.stdin.end(input||'');
  });
}
async function hash(file) { const h=createHash('sha256');for await(const b of createReadStream(file))h.update(b);return h.digest('hex'); }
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
    try {this.state=JSON.parse(await fs.readFile(path.join(this.dir,'runtime.json'),'utf8'));}
    catch(e) {if(e.code!=='ENOENT')throw e;this.state={schema:1,owner:randomUUID(),distro:'GeneIn-Desktop-'+randomUUID().slice(0,8)};await this.save();}
    if(this.state.schema!==1||!/^GeneIn-Desktop-[a-f0-9]{8}$/.test(this.state.distro)||!/^[-a-f0-9]{36}$/.test(this.state.owner))throw new Error('Identidade do ambiente inválida; preserve os dados e solicite reparo.');
  }
  async save() {const file=path.join(this.dir,'runtime.json');await fs.writeFile(file+'.tmp',JSON.stringify(this.state,null,2));await fs.rename(file+'.tmp',file);}
  exec(args,options={}) {return run('wsl.exe',['--distribution',this.state.distro,'--user',options.root?'root':'genein','--exec',...args],{onLog:this.log,...options});}
  async owned() {const value=await this.exec(['cat','/etc/genein-desktop-owner'],{root:true,onLog:()=>{}});if(value!==this.state.owner)throw new Error('Esta distribuição não pertence a esta instalação. Nenhuma alteração foi feita.');}
  async status() {
    if(process.platform!=='win32'||process.arch!=='x64')return {ready:false,message:'Esta versão requer Windows x64 e WSL2.'};
    try {
      await run('wsl.exe',['--status'],{timeout:15000});
      const names=await run('wsl.exe',['--list','--quiet']);
      const installed=names.split(/\r?\n/).map(x=>x.trim()).includes(this.state.distro);
      if(!installed)return {ready:false,wsl:true,message:'Prepare o ambiente para começar. Os demais ambientes WSL serão preservados.'};
      await this.owned();
      const identity=await hash(this.archive);
      if(this.state.sourceHash!==identity||!this.state.ready)return {ready:false,wsl:true,message:'O ambiente precisa ser preparado ou atualizado.'};
      await this.exec(['test','-x',this.state.bundle+'/env/bin/python']);
      return {ready:true,wsl:true,distro:this.state.distro,message:'Ambiente preparado.'};
    } catch(e) {return {ready:false,message:e.message,wsl:false};}
  }
  async prepare() {
    if(this.busy)throw new Error('Já existe uma preparação em andamento.');this.busy=true;
    try {
      await run('wsl.exe',['--status'],{timeout:15000});
      const names=(await run('wsl.exe',['--list','--quiet'])).split(/\r?\n/).map(x=>x.trim());
      if(!names.includes(this.state.distro)) {
        const image=path.join(this.dir,'ubuntu-base.tar.gz');
        await download(rootfs.url,image,rootfs.sha256,this.log);
        this.state.phase='importing';await this.save();
        await run('wsl.exe',['--import',this.state.distro,path.join(this.dir,'linux'),image,'--version','2'],{onLog:this.log});
        await this.exec(['bash','-s','--',this.state.owner],{root:true,input:'set -eu\n[ ! -e /etc/genein-desktop-owner ]\nprintf "%s" "$1" > /etc/genein-desktop-owner\n'});
      }
      await this.owned();
      this.state.ready=false;this.state.phase='preparing';await this.save();
      const identity=await hash(this.archive);
      this.state.pendingSource='/home/genein/apps/'+identity;
      const setup=await fs.readFile(path.join(this.scripts,'prepare.sh'),'utf8');
      await this.exec(['bash','-s','--',linuxPath(this.archive),identity,base.commit],{root:true,input:setup});
      const prior=this.state.source;
      this.state.previous=prior&&prior!==this.state.pendingSource?prior:this.state.previous;
      this.state.source=this.state.pendingSource;this.state.sourceHash=identity;
      this.state.bundle='/home/genein/runtimes/'+base.commit;
      this.state.ready=true;this.state.phase='ready';await this.save();
      this.log('Preparação concluída.\n');return this.status();
    } finally {this.busy=false;}
  }
  async launch() {
    if(!(await this.status()).ready)throw new Error('Prepare o ambiente antes de abrir o Gene-In.');
    await this.owned();
    await this.exec(['bash','-s','--',this.state.source],{root:true,input:await fs.readFile(path.join(this.scripts,'mount-data.sh'),'utf8')});
    const token=sessionToken();const ready='/home/genein/.desktop-ready-'+randomUUID();
    const script=await fs.readFile(path.join(this.scripts,'launch.sh'),'utf8');
    const child=spawn('wsl.exe',['-d',this.state.distro,'-u','genein','--exec','bash','-s','--',this.state.source,this.state.bundle,ready],{windowsHide:true,stdio:['pipe','pipe','pipe']});
    // Secret travels on stdin; never in command arguments, URL, saved state or log.
    child.stdin.end('export GENEIN_DESKTOP_TOKEN='+token+'\n'+script);
    let launchError=null;child.once('error',e=>{launchError=e;});
    child.stdout.on('data',b=>this.log(b.toString()));child.stderr.on('data',b=>this.log(b.toString()));
    for(let i=0;i<120;i++) {
      if(launchError||child.exitCode!==null)throw launchError||new Error('O ambiente encerrou antes de abrir o painel. Consulte o diagnóstico.');
      try {
        const url=await this.exec(['cat',ready],{onLog:()=>{}});
        if(!validBackend(url))throw new Error('Endereço de inicialização inválido.');
        const response=await fetch(url+'api/desktop/health',{headers:{'X-GeneIn-Session':token},signal:AbortSignal.timeout(1500)});
        const health=await response.json();
        if(response.ok&&health.protocol===1){await this.exec(['rm','-f',ready],{onLog:()=>{}});return {url,token,child};}
      } catch {}
      await new Promise(r=>setTimeout(r,500));
    }
    child.kill();throw new Error('O painel não respondeu. Tente abrir novamente.');
  }
}
module.exports={WslRuntime,run,hash,download};
