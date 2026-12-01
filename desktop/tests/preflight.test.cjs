// SPDX-License-Identifier: GPL-3.0-or-later
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const os=require('node:os');
const path=require('node:path');
const {createHash}=require('node:crypto');
const {WslRuntime}=require('../wsl.cjs');
const scripts=path.join(__dirname,'../linux');
const source='/home/genein/apps/'+'a'.repeat(64);
const bundle='/home/genein/runtimes/'+'b'.repeat(64);
const good={schema:1,scope:'desktop-dependencies',ready:true,errors:[],message:'Dependências verificadas.'};
async function fixture(t,callback){
  const dir=await fs.mkdtemp(path.join(os.tmpdir(),'genein-preflight-'));
  t.after(()=>fs.rm(dir,{recursive:true,force:true}));
  const archive=path.join(dir,'source.tar');await fs.writeFile(archive,'synthetic test archive');
  const runtime=new WslRuntime(dir,archive,scripts);
  runtime.state={ready:true,source,bundle,sourceHash:createHash('sha256').update('synthetic test archive').digest('hex'),distro:'GeneIn-Desktop-12345678'};
  runtime.probe=async()=>({wsl:true,names:[runtime.state.distro]});
  runtime.owned=async()=>{};
  runtime.freeBytes=async()=>100*1024**3;
  return callback(runtime,dir);
}
test('preflight uses current packaged contract against selected prefix without root',async t=>fixture(t,async runtime=>{
  let called=false;
  runtime.exec=async(args,options)=>{
    called=true;assert.deepEqual(args,[bundle+'/env/bin/python','-',source,bundle]);
    assert.equal(options.root,undefined);assert.equal(options.timeout,30000);
    assert.deepEqual(options.allowedCodes,[0,2]);assert.match(options.input,/SYSTEM_TOOLS/);
    return JSON.stringify(good);
  };
  assert.equal((await runtime.preflight()).ready,true);assert.equal(called,true);
}));
test('preflight rejects unsafe paths before executing and rejects malformed success',async t=>fixture(t,async runtime=>{
  runtime.exec=async()=>{throw new Error('must not execute');};
  await assert.rejects(runtime.preflight('/tmp/foreign',bundle),/Caminhos/);
  runtime.exec=async()=>JSON.stringify({...good,errors:['gcc missing']});
  await assert.rejects(runtime.preflight(),/Resposta inválida/);
  runtime.exec=async()=>'{broken';await assert.rejects(runtime.preflight(),SyntaxError);
}));
test('status does not trust legacy ready=true when gcc/git are absent', {skip:process.platform!=='win32'},async t=>fixture(t,async runtime=>{
  t.mock.method(os,'release',()=> '10.0.26100');
  runtime.exec=async(args)=>args[0]==='test'?'':JSON.stringify({...good,ready:false,errors:['gcc','git'],message:'Prepare/Repare: gcc/git ausentes'});
  const result=await runtime.status();assert.equal(result.ready,false);assert.equal(result.phase,'dependencies-missing');
  await assert.rejects(runtime.launch(),/gcc\/git ausentes/);
}));
test('status is ready only after current preflight; transport failures stay not ready', {skip:process.platform!=='win32'},async t=>fixture(t,async runtime=>{
  t.mock.method(os,'release',()=> '10.0.26100');
  runtime.exec=async args=>args[0]==='test'?'':JSON.stringify(good);
  assert.equal((await runtime.status()).ready,true);
  runtime.exec=async()=>{throw new Error('preflight timeout');};
  const result=await runtime.status();assert.equal(result.ready,false);assert.match(result.message,/timeout/);
}));
test('failed prepare preflight preserves previous source/prefix and clears busy',{skip:process.platform!=='win32'},async t=>fixture(t,async(runtime,dir)=>{
  await fs.writeFile(path.join(dir,'build.json'),JSON.stringify({environment_id:'c'.repeat(64),data_schema:1,session_protocol:2}));
  runtime.save=async()=>{};runtime.exec=async()=>'';
  runtime.preflight=async()=>({...good,ready:false,errors:['git'],message:'git ausente'});
  await assert.rejects(runtime.prepare(),/git ausente/);
  assert.equal(runtime.state.source,source);assert.equal(runtime.state.bundle,bundle);assert.equal(runtime.busy,false);
}));
test('recipe hashes and version cover the new dependency contract',async()=>{
  const root=path.join(__dirname,'../..');
  const recipe=JSON.parse(await fs.readFile(path.join(root,'desktop/environment-recipe.json')));
  assert.equal(recipe.version,2);
  require('../build-identity.cjs').verifyRecipe(recipe,name=>require('node:fs').readFileSync(path.join(root,name)));
});
test('HCS errors explain restart/retry without claiming automatic recovery',()=>{
  const {wslDiagnostic}=require('../wsl.cjs');
  for(const code of ['HCS_E_SERVICE_NOT_AVAILABLE','HCS_E_HYPERV_NOT_INSTALLED','0x80370102']){
    const result=wslDiagnostic(new Error(code));
    assert.equal(result.phase,'windows-restart-required');assert.match(result.message,/reinicie/);assert.match(result.message,new RegExp(code));
  }
  assert.deepEqual(wslDiagnostic(new Error('network failed')),{phase:'runtime-error',message:'network failed'});
});
test('preparation HCS failure is actionable, preserves data identity and clears busy',{skip:process.platform!=='win32'},async t=>fixture(t,async(runtime,dir)=>{
  await fs.writeFile(path.join(dir,'build.json'),JSON.stringify({environment_id:'c'.repeat(64),data_schema:1,session_protocol:2}));
  runtime.save=async()=>{};runtime.exec=async()=>{throw new Error('HCS_E_SERVICE_NOT_AVAILABLE');};
  await assert.rejects(runtime.prepare(),/reinicie o Windows/);
  assert.equal(runtime.busy,false);assert.equal(runtime.state.source,source);assert.equal(runtime.state.bundle,bundle);
}));
