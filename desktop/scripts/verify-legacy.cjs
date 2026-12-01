// SPDX-License-Identifier: GPL-3.0-or-later
// Explicit compatibility check, only against the dedicated synthetic test profile.
const fs=require('node:fs/promises');
const path=require('node:path');
const {execFileSync,spawn}=require('node:child_process');
const {createHash,randomUUID}=require('node:crypto');
const assert=require('node:assert/strict');
const {append}=require('../tar-utils.cjs');
const {WslRuntime}=require('../wsl.cjs');
const {linuxPath}=require('../policy.cjs');
const desktop=path.resolve(__dirname,'..'),root=path.dirname(desktop);
const git=(...args)=>execFileSync('git',['-C',root,...args],{maxBuffer:64*1024*1024});
(async()=>{
  const record=JSON.parse(await fs.readFile(path.join(desktop,'generated/fresh-state.json'),'utf8'));
  assert.match(path.basename(record.directory),/^verification-\d+$/);
  const runtime=new WslRuntime(record.directory,path.join(desktop,'generated/source.tar'),path.join(desktop,'linux'),text=>process.stdout.write(text));
  await runtime.load();await runtime.owned();
  await runtime.exec(['flock','-n','/home/genein/work/.desktop.lock','true']);
  const commit='4954fb4cb92030b5793c6fafbaa8dde115f8e7d0';
  const base=JSON.parse(git('show',commit+':desktop/BASE.json'));
  const epoch=Number(git('show','-s','--format=%ct',commit).toString().trim());
  const entries=['scripts','src','config','dashboard','bundle','docs','Makefile','pyproject.toml','environment.yml','environment.lock.yml','environment.linux-64.explicit.txt','requirements.lock.txt','LICENSE','THIRD_PARTY_NOTICES.md','VERSION','RELEASE.json','README.md','desktop/BASE.json','desktop/linux'];
  const build={desktop_commit:commit,desktop_version:'0.1.1',upstream_commit:base.commit,epoch};
  const archive=append(git('archive','--format=tar',commit,'--',...entries),[['SOURCE_COMMIT',base.commit+'\n'],['DESKTOP_BUILD.json',JSON.stringify(build,null,2)+'\n']],epoch);
  const digest=createHash('sha256').update(archive).digest('hex');
  assert.equal(digest,'fdd676497d29d2d9a4920f286fe36816c9c311ad0b0698fe5582bf156beb918a');
  const archived=path.join(desktop,'generated/legacy-source.tar');await fs.writeFile(archived,archive);
  const source='/home/genein/apps/'+digest;
  await runtime.ensureDrive(archived);
  await runtime.exec(['bash','-s','--',source,linuxPath(archived),digest],{root:true,input:'set -euo pipefail\nif [[ ! -d "$1" ]]; then\nmkdir -p "$1"\ntar -xf "$2" -C "$1" --no-same-owner\nfor name in data results db blastdb logs; do mkdir -p "$1/$name"; done\nprintf "%s\\n" "$3" > "$1/.runtime-ready"\nchown -R genein:genein "$1"\nfi\n'});
  const profile=path.join(desktop,'generated','legacy-profile-'+Date.now());await fs.mkdir(profile);
  const state={...runtime.state,source,sourceHash:digest,sessionProtocol:1};
  await fs.writeFile(path.join(profile,'runtime.json'),JSON.stringify(state,null,2));
  const legacyRecord=path.join(desktop,'generated/legacy-state.json');await fs.writeFile(legacyRecord,JSON.stringify({directory:profile}));
  const id=randomUUID().replaceAll('-','');
  const edit=`import json,os,sys\nfrom pathlib import Path\nfor name in ['processes.json','processes.bak']:\n p=Path('/home/genein/work/desktop')/name\n value=json.loads(p.read_text()) if p.exists() else {}\n if sys.argv[1]=='add': value[sys.argv[2]]={'token':sys.argv[2],'status':'interrupted','command':['legacy-smoke-test']}\n else: value.pop(sys.argv[2],None)\n temp=p.with_suffix('.legacy-test-tmp');temp.write_text(json.dumps(value,indent=2));temp.chmod(0o600);temp.replace(p)\n`;
  await runtime.exec(['python3','-c',edit,'add',id]);
  try{
    await new Promise((resolve,reject)=>{
      const child=spawn(process.execPath,[path.join(__dirname,'verify-electron.cjs'),'--with-runtime'],{cwd:root,windowsHide:true,stdio:'inherit',env:{...process.env,GENEIN_SMOKE_RUNTIME_RECORD:legacyRecord,GENEIN_SMOKE_EXPECT_RECOVERY:'1'}});
      child.once('error',reject);child.once('close',code=>code===0?resolve():reject(new Error('Falha no cenário Electron/backend legado: '+code)));
    });
    await runtime.exec(['flock','-n','/home/genein/work/.desktop.lock','true']);
    console.log('LEGACY_COMPATIBILITY',JSON.stringify({status:'PASS',backend_commit:commit,source_sha256:digest,interrupted_notice:true,panel:true,native_import:true,shutdown_and_lock_released:true}));
  }finally{await runtime.exec(['python3','-c',edit,'remove',id]);}
})().catch(error=>{console.error(error);process.exitCode=1;});
