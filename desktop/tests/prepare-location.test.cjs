// SPDX-License-Identifier: GPL-3.0-or-later
// Preparation decisions made before WSL is touched: disk space, data location, cleanup.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const os=require('node:os');
const path=require('node:path');
const {WslRuntime}=require('../wsl.cjs');
const GIB=1024**3;
const distro='GeneIn-Desktop-12345678';

async function fixture(t,callback){
  const dir=await fs.mkdtemp(path.join(os.tmpdir(),'genein-prepare-'));
  t.after(()=>fs.rm(dir,{recursive:true,force:true}));
  const archive=path.join(dir,'source.tar');await fs.writeFile(archive,'synthetic test archive');
  await fs.writeFile(path.join(dir,'build.json'),JSON.stringify({environment_id:'c'.repeat(64),data_schema:1,session_protocol:2}));
  const logs=[],imports=[];
  const runtime=new WslRuntime(dir,archive,path.join(__dirname,'../linux'),text=>logs.push(text));
  runtime.state={schema:1,owner:'00000000-0000-4000-8000-000000000000',distro};
  runtime.probe=async()=>({wsl:true,names:[]});
  runtime.save=async()=>{};
  runtime.freeBytes=async()=>100*GIB;
  runtime.ownedImage=async()=>{const image=path.join(dir,'owned-rootfs.tar');await fs.writeFile(image,'image');return image;};
  runtime.importDistro=async(location,image)=>{imports.push({location,image});};
  // Stop right after the import: the remaining steps need a real distribution.
  runtime.owned=async()=>{throw new Error('stop after import');};
  return callback(runtime,{dir,logs,imports});
}

test('a first preparation is refused before any download or import when the disk cannot hold it',async t=>fixture(t,async(runtime,{imports})=>{
  let downloaded=false;const measured=[];
  runtime.ownedImage=async()=>{downloaded=true;};
  runtime.freeBytes=async directory=>{measured.push(directory);return 1*GIB;};
  await assert.rejects(runtime.prepare(),/Espaço insuficiente.*Nada foi alterado/);
  assert.equal(downloaded,false);assert.deepEqual(imports,[]);assert.equal(runtime.busy,false);
  assert.equal(runtime.state.installLocation,undefined);assert.deepEqual(measured,[runtime.dir]);
}));

test('low but possible space only warns, and an unmeasurable disk does not block',async t=>fixture(t,async(runtime,{logs,imports})=>{
  runtime.freeBytes=async()=>6*GIB;
  await assert.rejects(runtime.prepare(),/stop after import/);
  assert.equal(imports.length,1);assert.ok(logs.some(text=>/Pouco espaço livre/.test(text)));
  runtime.freeBytes=async()=>{throw new Error('statfs indisponível');};
  await assert.rejects(runtime.prepare(),/stop after import/);
  assert.equal(imports.length,2);assert.ok(logs.some(text=>/Espaço livre não medido/.test(text)));
}));

test('the default location is unchanged and a chosen location receives the virtual disk',async t=>fixture(t,async(runtime,{dir,imports})=>{
  await assert.rejects(runtime.prepare(),/stop after import/);
  assert.equal(path.dirname(imports[0].location),dir);assert.match(path.basename(imports[0].location),/^linux-[a-f0-9]{8}$/);
  assert.equal(runtime.state.installLocation,imports[0].location);
  // The temporary image is removed once the distribution holds its own copy.
  await assert.rejects(fs.stat(imports[0].image),{code:'ENOENT'});
  const chosen=path.join(dir,'outro disco','Gene-In Desktop');const measured=[];
  runtime.state.dataRoot=chosen;delete runtime.state.installLocation;
  runtime.freeBytes=async directory=>{measured.push(directory);return 100*GIB;};
  await assert.rejects(runtime.prepare(),/stop after import/);
  assert.equal(path.dirname(imports[1].location),chosen);assert.deepEqual(measured,[chosen]);
  assert.equal((await fs.stat(chosen)).isDirectory(),true);
  assert.equal(runtime.dataLocation(),imports[1].location);
}));

test('an existing environment is never imported again and keeps its location',async t=>fixture(t,async(runtime,{dir,imports})=>{
  const measured=[];
  runtime.probe=async()=>({wsl:true,names:[distro]});
  runtime.state.installLocation=path.join(dir,'linux-existing');runtime.state.dataRoot=path.join(dir,'ignored');
  runtime.freeBytes=async directory=>{measured.push(directory);return 100*GIB;};
  await assert.rejects(runtime.prepare(),/stop after import/);
  assert.deepEqual(imports,[]);assert.deepEqual(measured,[runtime.state.installLocation]);
}));

test('the data location can only change before the environment exists',async t=>fixture(t,async(runtime,{dir})=>{
  runtime.state.dataRoot='X:\\antigo';runtime.state.installLocation=path.join(dir,'linux-failed');
  assert.equal(await runtime.chooseDataRoot(null),dir);
  assert.equal(runtime.state.dataRoot,undefined);assert.equal(runtime.state.installLocation,undefined);
  runtime.probe=async()=>({wsl:true,names:[distro]});
  await assert.rejects(runtime.chooseDataRoot(null),/já foi criado/);
  runtime.probe=async()=>({wsl:true,names:[]});runtime.state.ready=true;
  await assert.rejects(runtime.chooseDataRoot(null),/já foi criado/);
  runtime.state.ready=false;runtime.state.installLocation=path.join(dir,'linux-unknown');
  for(const probe of [{wsl:false},{wsl:true,names:[],listingUnknown:true}]){
    runtime.probe=async()=>probe;
    await assert.rejects(runtime.chooseDataRoot(null),/não pôde ser conferida/);
  }
  assert.equal(runtime.state.installLocation,path.join(dir,'linux-unknown'));
  runtime.busy=true;runtime.probe=async()=>({wsl:true,names:[]});
  await assert.rejects(runtime.chooseDataRoot(null),/Aguarde/);
}));

test('cleanup measures first, removes only after confirmation and always clears busy',async t=>fixture(t,async runtime=>{
  const calls=[];let measure='1073741824 2';
  runtime.owned=async()=>{};
  runtime.exec=async(args,options)=>{calls.push(args[3]);assert.equal(options.root,undefined);assert.match(options.input,/env\\\.interrupted/);return args[3]==='measure'?measure:'2';};
  assert.deepEqual(await runtime.cleanup(async found=>{assert.deepEqual(found,{bytes:1073741824,count:2});return false;}),{cancelled:true});
  assert.deepEqual(calls,['measure']);assert.equal(runtime.busy,false);
  const done=await runtime.cleanup(async()=>true);
  assert.equal(done.removed,2);assert.match(done.message,/1,0 GB/);assert.deepEqual(calls,['measure','measure','remove']);
  measure='0 0';
  assert.equal((await runtime.cleanup(async()=>{throw new Error('must not ask');})).removed,0);
  measure='garbage';
  await assert.rejects(runtime.cleanup(async()=>true),/Resposta inválida/);assert.equal(runtime.busy,false);
  runtime.busy=true;await assert.rejects(runtime.cleanup(async()=>true),/Aguarde/);
}));
