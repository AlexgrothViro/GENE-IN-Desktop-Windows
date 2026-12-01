// SPDX-License-Identifier: GPL-3.0-or-later
// Actual Windows files; only the WSL transport and selected failures are stubbed.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const path=require('node:path');
const os=require('node:os');
const {WslRuntime}=require('../wsl.cjs');
async function fixture(callback){
  const dir=await fs.mkdtemp(path.join(os.tmpdir(),'genein-backup-'));
  const destination=path.join(dir,'backup.tar');
  const runtime=new WslRuntime(dir,'archive',path.join(__dirname,'../linux'));
  runtime.state={sourceHash:'synthetic'};
  runtime.owned=async()=>{};runtime.save=async()=>{};
  runtime.validateBackupDestination=async()=>['data'];
  runtime.exec=async()=>{await fs.writeFile(destination+'.partial','synthetic archive',{flag:'wx'});return '';};
  try{await callback(runtime,destination,dir);}finally{await fs.rm(dir,{recursive:true,force:true});}
}
const windows={skip:process.platform!=='win32'};
test('Windows backup failure removes its own partial and clears busy',windows,async t=>fixture(async(runtime,destination)=>{
  t.mock.method(fs,'link',async()=>{throw Object.assign(new Error('artificial IO failure'),{code:'EIO'});});
  await assert.rejects(runtime.backup(destination),/IO failure/);
  await assert.rejects(fs.stat(destination+'.partial'),{code:'ENOENT'});assert.equal(runtime.busy,false);
}));
test('Windows backup checksum mismatch removes its own newly published output',windows,async t=>fixture(async(runtime,destination)=>{
  t.mock.method(fs,'link',async(source,target)=>{await fs.copyFile(source,target,require('node:fs').constants.COPYFILE_EXCL);await fs.appendFile(target,'corrupt');});
  await assert.rejects(runtime.backup(destination),/integridade/);
  await assert.rejects(fs.stat(destination),{code:'ENOENT'});
  await assert.rejects(fs.stat(destination+'.partial'),{code:'ENOENT'});
}));
test('Windows backup preserves an older partial',windows,async(runtimeTest)=>fixture(async(runtime,destination)=>{
  await fs.writeFile(destination+'.partial','older partial');
  await assert.rejects(runtime.backup(destination),{code:'EEXIST'});
  assert.equal(await fs.readFile(destination+'.partial','utf8'),'older partial');assert.equal(runtime.busy,false);
}));
test('Windows backup does not erase a destination created by someone else',windows,async t=>fixture(async(runtime,destination)=>{
  t.mock.method(fs,'link',async(_source,target)=>{await fs.writeFile(target,'preserve existing');throw Object.assign(new Error('exists'),{code:'EEXIST'});});
  await assert.rejects(runtime.backup(destination),{code:'EEXIST'});
  assert.equal(await fs.readFile(destination,'utf8'),'preserve existing');
  await assert.rejects(fs.stat(destination+'.partial'),{code:'ENOENT'});
}));
test('Windows backup cleanup preserves a replaced partial with a different identity',windows,async t=>fixture(async(runtime,destination,dir)=>{
  t.mock.method(fs,'link',async()=>{const replacement=path.join(dir,'replacement');await fs.writeFile(replacement,'preserve replacement');await fs.rename(replacement,destination+'.partial');throw Object.assign(new Error('artificial IO failure'),{code:'EIO'});});
  await assert.rejects(runtime.backup(destination),/IO failure/);
  assert.equal(await fs.readFile(destination+'.partial','utf8'),'preserve replacement');
}));
