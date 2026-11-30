const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const os=require('node:os');
const path=require('node:path');
const {probeWsl,decode,WslRuntime,authenticateBackend}=require('../wsl.cjs');
const {runtimeDir,userDataDir,windowsScript}=require('../locations.cjs');
const {append,endOffset}=require('../tar-utils.cjs');
test('WSL without distributions is a prepared Windows feature, not an error',async()=>{
  const calls=[];const probe=await probeWsl(async(_file,args,options)=>{calls.push({args,options});return args[0]==='--version'?'WSL 2':'';});
  assert.equal(probe.wsl,true);assert.deepEqual(probe.names,[]);assert.deepEqual(calls[1].options.allowedCodes,[0,1]);
});
test('WSL list failure allows guarded import rather than assuming an exit code',async()=>{
  const result=await probeWsl(async(_file,args)=>{if(args[0]==='--list')throw new Error('damaged');return '2';});
  assert.equal(result.wsl,true);assert.equal(result.listingUnknown,true);assert.deepEqual(result.names,[]);
});
test('a failed logon registration still requires a reboot and allows manual resumption',
  {skip:process.platform!=='win32'},async t=>{
    t.mock.method(os,'release',()=> '10.0.26300');
    const dir=await fs.mkdtemp(path.join(os.tmpdir(),'genein-windows-setup-'));
    t.after(()=>fs.rm(dir,{recursive:true,force:true}));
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
    assert.match(resumed.message,/Preparar \/ reparar Gene-In/);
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
  }finally{await fs.rm(dir,{recursive:true,force:true});}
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
    t.after(()=>fs.rm(dir,{recursive:true,force:true}));
    const scripts=path.join(dir,'scripts');
    await fs.mkdir(scripts);
    await fs.writeFile(path.join(scripts,'install-builder.sh'),'echo instalado\n');
    const runtime=new WslRuntime(dir,'archive',scripts,()=>{});
    await runtime.load();
    runtime.state.ready=true;
    runtime.state.source='/home/genein/apps/'+'a'.repeat(64);
    runtime.state.bundle='/home/genein/runtimes/'+'b'.repeat(64);
    const calls=[];
    runtime.exec=async(args,options={})=>{calls.push(args);return options.input?'':'';};
    runtime.owned=async()=>{};
    runtime.status=async()=>({ready:true});

    assert.equal(await runtime.builderInstalled(),false);
    const result=await runtime.installBuilder();
    assert.match(result.message,/Builder instalado/);
    const script=calls.find(args=>args[0]==='bash');
    assert.deepEqual(script.slice(0,3),['bash','-s','--']);
    assert.deepEqual(script.slice(3),[runtime.state.source,runtime.state.bundle]);
    assert.equal(runtime.state.builder.bundle,runtime.state.bundle);
    assert.equal(await runtime.builderInstalled(),true);

    // A new dependency prefix invalidates the Builder recorded for the previous one.
    runtime.state.bundle='/home/genein/runtimes/'+'c'.repeat(64);
    assert.equal(await runtime.builderInstalled(),false);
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
