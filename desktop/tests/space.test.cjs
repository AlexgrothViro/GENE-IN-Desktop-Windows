// SPDX-License-Identifier: GPL-3.0-or-later
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const os=require('node:os');
const path=require('node:path');
const {GIB,PREPARE_SPACE,assessPrepareSpace,freeBytes,validateDataRoot}=require('../space.cjs');

test('prepare space blocks only below the floor, warns below the estimate and never blocks unknown',()=>{
  const first={needsEnvironment:true};
  assert.equal(assessPrepareSpace(PREPARE_SPACE.firstInstall.blockBelow-1,first).level,'block');
  assert.match(assessPrepareSpace(1*GIB,first).message,/Nada foi alterado/);
  assert.equal(assessPrepareSpace(PREPARE_SPACE.firstInstall.blockBelow,first).level,'warn');
  assert.equal(assessPrepareSpace(PREPARE_SPACE.firstInstall.warnBelow,first).level,'ok');
  assert.equal(assessPrepareSpace(3*GIB,{needsEnvironment:false}).level,'ok');
  assert.equal(assessPrepareSpace(0.5*GIB,{needsEnvironment:false}).level,'block');
  assert.equal(assessPrepareSpace(NaN,first).level,'unknown');
});

test('free space is read from the nearest existing parent and other errors are not hidden',async()=>{
  const seen=[];
  const statfs=async directory=>{seen.push(directory);if(directory!=='D:\\')throw Object.assign(new Error('missing'),{code:'ENOENT'});return {bavail:10,bsize:4096};};
  assert.equal(await freeBytes('D:\\Dados\\Gene-In Desktop',statfs),40960);
  assert.deepEqual(seen,['D:\\Dados\\Gene-In Desktop','D:\\Dados','D:\\']);
  await assert.rejects(freeBytes('D:\\Dados',async()=>{throw Object.assign(new Error('denied'),{code:'EACCES'});}),/denied/);
  await assert.rejects(freeBytes('Z:\\',async()=>{throw Object.assign(new Error('missing'),{code:'ENOENT'});}),/missing/);
});

test('data location must be an existing writable folder on a local drive',async()=>{
  const folder={isDirectory:()=>true};const probed=[];
  const options={realpath:async value=>value,stat:async()=>folder,probe:async directory=>{probed.push(directory);}};
  assert.equal(await validateDataRoot('D:\\Dados',options),'D:\\Dados\\Gene-In Desktop');
  assert.deepEqual(probed,['D:\\Dados\\Gene-In Desktop']);
  for(const invalid of ['\\\\servidor\\dados','dados','D:\\Dados\\..\\Windows','D:\\Da\ndos',null])
    await assert.rejects(validateDataRoot(invalid,options),/unidade local/);
  await assert.rejects(validateDataRoot('D:\\Dados',{...options,realpath:async()=>'\\\\servidor\\dados'}),/rede/);
  await assert.rejects(validateDataRoot('D:\\arquivo.txt',{...options,stat:async()=>({isDirectory:()=>false})}),/pasta existente/);
  await assert.rejects(validateDataRoot('D:\\Dados',{...options,probe:async()=>{throw new Error('acesso negado');}}),/acesso negado/);
});

test('data location write probe uses the real folder on Windows',{skip:process.platform!=='win32'},async t=>{
  const dir=await fs.mkdtemp(path.join(os.tmpdir(),'genein-location-'));
  t.after(()=>fs.rm(dir,{recursive:true,force:true}));
  const target=await validateDataRoot(dir);
  assert.equal(path.basename(target),'Gene-In Desktop');
  assert.deepEqual(await fs.readdir(target),[]);
});
