// SPDX-License-Identifier: GPL-3.0-or-later
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const os=require('node:os');
const path=require('node:path');
const {probeWsl,decode,WslRuntime,authenticateBackend}=require('../wsl.cjs');
const {runtimeDir,userDataDir,windowsScript}=require('../locations.cjs');
const {append,endOffset}=require('../tar-utils.cjs');
// A stand-in for wsl.exe: answers per command, or throws like run() does on a non-zero exit.
function fakeWsl(answers){
  const calls=[];
  const execute=async(_file,args)=>{
    calls.push(args[0]);
    const answer=answers[args[0]];
    if(answer===undefined)throw Object.assign(new Error('comando inesperado '+args[0]),{code:1});
    if(answer instanceof Error)throw answer;
    return answer;
  };
  return {execute,calls};
}
const failure=(message,code=4294967295,extra={})=>Object.assign(new Error(message),{code,...extra});
test('the distribution list decides first, even when --version is not supported',async()=>{
  const wsl=fakeWsl({'--list':'Ubuntu\r\nDebian\r\n','--version':failure('Invalid command line option: --version')});
  const probe=await probeWsl(wsl.execute);
  assert.equal(probe.wsl,true);assert.deepEqual(probe.names,['Ubuntu','Debian']);
  assert.deepEqual(wsl.calls,['--list']);
});
test('WSL without distributions is available, not a Windows to prepare',async()=>{
  for(const answer of [
    '',
    failure('Windows Subsystem for Linux has no installed distributions.\nError code: Wsl/WSL_E_DEFAULT_DISTRO_NOT_FOUND'),
    failure('O Subsistema do Windows para Linux não tem distribuições instaladas.'),
    failure('Processo terminou com código 1',1),
  ]){
    const probe=await probeWsl(fakeWsl({'--list':answer,'--version':failure('Invalid command line option: --version')}).execute);
    assert.equal(probe.wsl,true);assert.deepEqual(probe.names,[]);assert.equal(probe.error,undefined);
  }
  const printed=await probeWsl(fakeWsl({'--list':'Windows Subsystem for Linux has no installed distributions.'}).execute);
  assert.deepEqual(printed.names,[]);
});
test('missing WSL asks to enable it on Windows',async()=>{
  for(const answer of [
    failure('spawn wsl.exe ENOENT','ENOENT'),
    failure('The Windows Subsystem for Linux is not installed.\nError code: Wsl/WSL_E_WSL_OPTIONAL_COMPONENT_REQUIRED'),
    failure('The Windows Subsystem for Linux optional component is not enabled. Please enable it and try again.'),
  ]){
    const probe=await probeWsl(fakeWsl({'--list':answer}).execute);
    assert.equal(probe.wsl,false);assert.equal(probe.phase,'wsl-unavailable');assert.equal(probe.canEnableWsl,true);
    assert.match(probe.message,/Habilitar WSL no Windows/);assert.match(probe.message,/menu Iniciar/);
  }
});
test('access, service and virtualization failures keep the original error and do not prepare Windows',async()=>{
  for(const [answer,kind,enable] of [
    [failure('Access is denied.\nError code: Wsl/E_ACCESSDENIED'),'access',false],
    [failure('O serviço não pode ser iniciado. Error code: Wsl/0x80070422'),'service',false],
    [failure('Please enable the Virtual Machine Platform Windows feature and ensure virtualization is enabled in the BIOS.\nError code: Wsl/HCS_E_HYPERV_NOT_INSTALLED'),'virtualization',true],
  ]){
    const wsl=fakeWsl({'--list':answer});
    const probe=await probeWsl(wsl.execute);
    assert.equal(probe.wsl,false);assert.equal(probe.error,true);assert.equal(probe.phase,'wsl-error');
    assert.equal(probe.failure,kind);assert.equal(probe.canEnableWsl,enable);
    assert.ok(probe.message.includes(answer.message));assert.match(probe.message,/Verificar novamente/);
    assert.deepEqual(wsl.calls,['--list']);
  }
  const slow=await probeWsl(fakeWsl({'--list':failure('wsl.exe não respondeu em 15 s. ',null,{timedOut:true})}).execute);
  assert.equal(slow.phase,'wsl-timeout');assert.match(slow.message,/não respondeu/);
});
test('a WSL connection timeout never offers to enable Windows virtualization',async()=>{
  for(const code of ['Wsl/Service/CreateInstance/HCS_E_CONNECTION_TIMEOUT','0x80370109']){
    const checked=fakeWsl({'--list':failure(code)});
    const outcome=await probeWsl(checked.execute);
    assert.equal(outcome.phase,'wsl-timeout');
    assert.equal(outcome.canEnableWsl,false);
    assert.match(outcome.message,/Verificar novamente/);
    assert.ok(outcome.message.includes(code));
    assert.deepEqual(checked.calls,['--list']);
  }
});
test('an unrecognised list failure falls back to --version for the guarded ownership check',async()=>{
  const result=await probeWsl(fakeWsl({'--list':failure('damaged'),'--version':'WSL 2'}).execute);
  assert.equal(result.wsl,true);assert.equal(result.listingUnknown,true);assert.deepEqual(result.names,[]);
  const neither=await probeWsl(fakeWsl({'--list':failure('damaged'),'--version':failure('also damaged')}).execute);
  // An unknown state is not evidence that WSL is missing: check again or save the diagnostic.
  assert.equal(neither.phase,'wsl-error');assert.equal(neither.failure,'unknown');assert.equal(neither.canEnableWsl,false);
  assert.match(neither.message,/damaged[\s\S]*also damaged/);
});
async function windowsRuntime(t,probe){
  t.mock.method(os,'release',()=> '10.0.26300');
  const platform=Object.getOwnPropertyDescriptor(process,'platform'),arch=Object.getOwnPropertyDescriptor(process,'arch');
  Object.defineProperty(process,'platform',{value:'win32'});Object.defineProperty(process,'arch',{value:'x64'});
  t.after(()=>{Object.defineProperty(process,'platform',platform);Object.defineProperty(process,'arch',arch);});
  const dir=await fs.mkdtemp(path.join(os.tmpdir(),'genein-unlisted-'));
  t.after(()=>fs.rm(dir,{recursive:true,force:true,maxRetries:5,retryDelay:200}));
  const runtime=new WslRuntime(dir,'archive','scripts',()=>{});
  await runtime.load();
  runtime.probe=async()=>probeWsl(fakeWsl(probe).execute);
  return runtime;
}
test('an unreadable list with a working --version does not open preparation for a new distribution',async t=>{
  const runtime=await windowsRuntime(t,{'--list':failure('damaged'),'--version':'WSL 2'});
  runtime.exec=async()=>{throw new Error('distribution not found');};
  const state=await runtime.status();
  assert.equal(state.ready,false);assert.equal(state.phase,'wsl-error');assert.equal(state.failure,'listing');
  assert.equal(state.canEnableWsl,false);assert.equal(state.wsl,false);
  assert.match(state.message,/Verificar novamente/);assert.match(state.message,/damaged/);
  runtime.owned=async()=>{throw new Error('not owned');};
  await assert.rejects(runtime.prepare(),/lista de distribuições não pôde ser lida/);
});
test('an unreadable list still lets an existing owned distribution through',async t=>{
  const runtime=await windowsRuntime(t,{'--list':failure('damaged'),'--version':'WSL 2'});
  runtime.exec=async()=>'';
  runtime.owned=async()=>{};
  runtime.sourceIdentity=async()=>'a'.repeat(64);
  const state=await runtime.status();
  assert.notEqual(state.phase,'wsl-error');
  assert.equal(state.message,'O ambiente precisa ser preparado.');
});
test('status logs the original WSL answer once for the saved diagnostic',async t=>{
  t.mock.method(os,'release',()=> '10.0.26300');
  const platform=Object.getOwnPropertyDescriptor(process,'platform'),arch=Object.getOwnPropertyDescriptor(process,'arch');
  Object.defineProperty(process,'platform',{value:'win32'});Object.defineProperty(process,'arch',{value:'x64'});
  t.after(()=>{Object.defineProperty(process,'platform',platform);Object.defineProperty(process,'arch',arch);});
  const dir=await fs.mkdtemp(path.join(os.tmpdir(),'genein-probe-log-'));
  t.after(()=>fs.rm(dir,{recursive:true,force:true,maxRetries:5,retryDelay:200}));
  const lines=[];const runtime=new WslRuntime(dir,'archive','scripts',line=>lines.push(line));
  await runtime.load();
  runtime.probe=async()=>probeWsl(fakeWsl({'--list':failure('Access is denied.\nError code: Wsl/E_ACCESSDENIED')}).execute);
  const first=await runtime.status();await runtime.status();
  assert.equal(first.ready,false);assert.equal(first.phase,'wsl-error');
  assert.equal(lines.filter(line=>line.includes('E_ACCESSDENIED')).length,1);
});
test('a failed logon registration still requires a reboot and allows manual resumption',
  {skip:process.platform!=='win32'},async t=>{
    t.mock.method(os,'release',()=> '10.0.26300');
    const dir=await fs.mkdtemp(path.join(os.tmpdir(),'genein-windows-setup-'));
    t.after(()=>fs.rm(dir,{recursive:true,force:true,maxRetries:5,retryDelay:200}));
    const script=path.join(dir,'fixture.ps1');
    await fs.writeFile(script,`Write-Output '{"exitCode":3010,"resumeRegistered":false,"resumeError":"Registry denied"}'\n`);
    const diagnostics=[];
    const priorBoot=Date.UTC(2026,10,19,13);
    const runtime=new WslRuntime(dir,'archive','scripts',line=>diagnostics.push(line));
    runtime.windowsBootTime=async()=>priorBoot;
    await runtime.load();
    const result=await runtime.prepareWindows(script);
    assert.match(result.message,/Reinicie o Windows.*menu Iniciar/);
    assert.match(diagnostics.join(''),/Registry denied/);

    const reopened=new WslRuntime(dir,'archive','scripts');
    reopened.windowsBootTime=async()=>priorBoot;
    reopened.probe=async()=>({wsl:true,names:[]});
    await reopened.load();
    assert.equal(reopened.state.phase,'windows-prepared');
    assert.equal((await reopened.status()).restartPending,true);
    await assert.rejects(reopened.prepare(),/Reinicie o Windows/);

    reopened.windowsBootTime=async()=>priorBoot+60000;
    const resumed=await reopened.status();
    assert.equal(resumed.wsl,true);
    assert.equal(resumed.installed,false);
    assert.match(resumed.message,/Preparar \/ reparar Gene-In Desktop/);
    assert.equal(reopened.state.phase,'windows-resumed');
  });
test('dependency identity is independent of documentation and changes with a lock',()=>{
  const {environmentIdentity}=require('../build-identity.cjs');
  const a=environmentIdentity({'requirements.lock.txt':'pinned','environment.linux-64.explicit.txt':'tools'},'base');
  assert.equal(a,environmentIdentity({'environment.linux-64.explicit.txt':'tools','requirements.lock.txt':'pinned'},'base'));
  assert.notEqual(a,environmentIdentity({'requirements.lock.txt':'changed','environment.linux-64.explicit.txt':'tools'},'base'));
  assert.notEqual(environmentIdentity({'lock':'same'},'base',1),environmentIdentity({'lock':'same'},'base',2));
  assert.throws(()=>environmentIdentity({'lock':'same'},'base',0),/receita/);
});

test('recipe source guard detects unacknowledged edits while keeping identity versioned',()=>{
  const {createHash}=require('node:crypto');
  const {verifyRecipe,recipeSources,environmentIdentity}=require('../build-identity.cjs');
  const files=Object.fromEntries(recipeSources.map(name=>[name,Buffer.from('original recipe '+name)]));
  const recipe={version:1,sources:Object.fromEntries(recipeSources.map(name=>[name,createHash('sha256').update(files[name]).digest('hex')]))};
  verifyRecipe(recipe,name=>files[name]);
  files[recipeSources[0]]=Buffer.from('unacknowledged edit');
  assert.throws(()=>verifyRecipe(recipe,name=>files[name]),/Receita alterada/);
  const id=environmentIdentity({'lock':'pinned'},'base',recipe.version);
  recipe.sources[recipeSources[0]]=createHash('sha256').update(files[recipeSources[0]]).digest('hex');
  verifyRecipe(recipe,name=>files[name]);
  assert.equal(id,environmentIdentity({'lock':'pinned'},'base',recipe.version));
});
test('UTF16 Portuguese diagnostics and UTF8 accents are decoded',()=>{
  for(const encoding of ['utf16le','utf8'])assert.equal(decode(Buffer.from('Permissão negada',encoding)),'Permissão negada');
});
test('installed Windows bootstrap resolves to an external resource',()=>{
  assert.equal(windowsScript('resources','app.asar',true),path.join('resources','windows','enable-wsl.ps1'));
});
test('developer and installed runtime locator preserve a legacy identity',()=>{
  const env={APPDATA:'roaming',LOCALAPPDATA:'local'};
  assert.equal(userDataDir(env),path.join('local','Gene-In Desktop'));
  assert.equal(runtimeDir(env,()=>false),path.join('local','Gene-In Desktop','runtime'));
  assert.equal(runtimeDir(env,file=>file.startsWith('roaming')),path.join('roaming','Gene-In Desktop','runtime'));
});
test('corrupt runtime state recovers its existing owner from backup',async()=>{
  const dir=await fs.mkdtemp(path.join(os.tmpdir(),'genein-state-'));
  try{
    const runtime=new WslRuntime(dir,'archive','scripts');await runtime.load();const owner=runtime.state.owner;
    await fs.writeFile(path.join(dir,'runtime.json'),'{broken');
    const retry=new WslRuntime(dir,'archive','scripts');await retry.load();assert.equal(retry.state.owner,owner);
  }finally{await fs.rm(dir,{recursive:true,force:true,maxRetries:5,retryDelay:200});}
});
test('a fake backend is rejected before receiving any credential',async()=>{
  const calls=[];
  await assert.rejects(authenticateBackend('http://127.0.0.1:1/','a'.repeat(64),async(url,options)=>{
    calls.push({url,options});return {ok:true,json:async()=>({protocol:1,proof:'00'.repeat(32)})};
  }),/identidade/);
  assert.equal(calls.length,1);assert.equal(calls[0].options.headers,undefined);
  assert.equal(calls[0].url.includes('a'.repeat(64)),false);
});
test('tar metadata is deterministic and ends on a block boundary',()=>{
  const a=append(Buffer.alloc(1024),[['DESKTOP_BUILD.json','{"commit":"123"}']],123);
  assert.deepEqual(a,append(Buffer.alloc(1024),[['DESKTOP_BUILD.json','{"commit":"123"}']],123));
  assert.equal(endOffset(a),1024);assert.equal(a.length%512,0);
});

test('the optional Builder installs into its own prefix and never touches the scientific environment',
  {skip:process.platform==='win32'},async t=>{
    const dir=await fs.mkdtemp(path.join(os.tmpdir(),'genein-builder-arm-'));
    t.after(()=>fs.rm(dir,{recursive:true,force:true,maxRetries:5,retryDelay:200}));
    const scripts=path.join(dir,'scripts');
    await fs.mkdir(scripts);
    await fs.writeFile(path.join(scripts,'install-builder.sh'),'echo instalado\n');
    await fs.copyFile(path.join(__dirname,'../linux/builder_status.py'),path.join(scripts,'builder_status.py'));
    const runtime=new WslRuntime(dir,'archive',scripts,()=>{});
    await runtime.load();
    runtime.state.ready=true;
    runtime.state.source='/home/genein/apps/'+'a'.repeat(64);
    runtime.state.bundle='/home/genein/runtimes/'+'b'.repeat(64);
    const calls=[];
    runtime.exec=async args=>{
      calls.push(args);
      return JSON.stringify(runtime.state.builder?.bundle===runtime.state.bundle?
        {state:'ready',message:'Builder pronto'}:{state:'missing',message:'Builder ausente'});
    };
    runtime.owned=async()=>{};
    runtime.status=async()=>({ready:true});

    assert.equal((await runtime.builderStatus()).state,'missing');
    const result=await runtime.installBuilder();
    assert.match(result.message,/Builder instalado/);
    // Runs in its own process group with an operation id, so Cancel can stop it (builder-operation.test.cjs).
    const script=calls.find(args=>args[0]==='setsid');
    assert.deepEqual(script.slice(0,5),['setsid','--wait','bash','-s','--']);
    assert.deepEqual(script.slice(5,7),[runtime.state.source,runtime.state.bundle]);
    assert.match(script[7],/^[a-f0-9-]{36}$/);
    assert.equal(runtime.state.builder.bundle,runtime.state.bundle);
    assert.equal((await runtime.builderStatus()).state,'ready');

    // A new dependency prefix invalidates the Builder recorded for the previous one.
    runtime.state.bundle='/home/genein/runtimes/'+'c'.repeat(64);
    assert.equal((await runtime.builderStatus()).state,'missing');
    // The installation is refused while the environment is not ready.
    runtime.status=async()=>({ready:false,message:'O ambiente precisa ser preparado.'});
    await assert.rejects(runtime.installBuilder(),/precisa ser preparado/);
  });

test('the setup screen offers the Builder only once the environment is ready',async()=>{
  const html=await fs.readFile(path.join(__dirname,'../ui/setup.html'),'utf8');
  const script=await fs.readFile(path.join(__dirname,'../ui/setup.js'),'utf8');
  assert.match(html,/id="install-builder"/);
  assert.match(html,/id="builder-status"/);
  assert.match(script,/\$\('install-builder'\)\.disabled = busy \|\| !stateReady \|\| builderInstalled;/);
  assert.match(script,/window\.genein\.installBuilder\(\)/);
  const preload=await fs.readFile(path.join(__dirname,'../preload.cjs'),'utf8');
  assert.match(preload,/installBuilder:\(\)=>ipcRenderer\.invoke\('install-builder'\)/);
});

test('temporary folders are removed with retries (powershell.exe may still hold them on Windows, achado #26)',async()=>{
  const source=await fs.readFile(__filename,'utf8');
  const removals=[...source.matchAll(/fs\.rm\(dir,\{([^}]*)\}\)/g)].map(match=>match[1]);
  assert.ok(removals.length>=4);
  for(const options of removals)assert.match(options,/maxRetries:5/,options);
});
