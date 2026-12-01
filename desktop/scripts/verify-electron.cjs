// SPDX-License-Identifier: GPL-3.0-or-later
// Build an isolated test app with the actual main/preload/UI and production fuses.
// Only the test entry and automatic file-dialog responses differ from production.
const fs=require('node:fs/promises');
const path=require('node:path');
const {spawn,execFileSync}=require('node:child_process');
const assert=require('node:assert/strict');
const {getCurrentFuseWire,FuseV1Options}=require('@electron/fuses');
const root=path.resolve(__dirname,'..');
function execute(file,args,options={}){
  return new Promise((resolve,reject)=>{
    const child=spawn(file,args,{windowsHide:true,stdio:'inherit',...options});
    child.once('error',reject);child.once('close',code=>code===0?resolve():reject(new Error('Processo do ensaio terminou com código '+code)));
  });
}
(async()=>{
  assert.equal(process.platform,'win32');
  const git=(...args)=>execFileSync('git',['-C',path.dirname(root),...args]).toString().trim();
  assert.equal(git('status','--porcelain','--untracked-files=no'),'','O ensaio final exige commit limpo.');
  const commit=git('rev-parse','HEAD');
  assert.equal(JSON.parse(await fs.readFile(path.join(root,'generated/build.json'),'utf8')).desktop_commit,commit,'Prepare a fonte do mesmo commit antes do ensaio.');
  const withRuntime=process.argv.includes('--with-runtime');
  const generated=path.join(root,'generated');
  await fs.mkdir(generated,{recursive:true});
  const configFile=path.join(generated,'smoke-config.cjs');
  await fs.writeFile(configFile,`const base=require('../package.json').build;module.exports={...base,directories:{output:'generated/smoke-package'},files:[...base.files,'scripts/renderer-smoke.cjs'],extraMetadata:{main:'scripts/renderer-smoke.cjs'}};`);
  await execute(process.execPath,[require.resolve('electron-builder/out/cli/cli.js'),'--win','--dir','--x64','--config',configFile],{cwd:root});
  const executable=path.join(generated,'smoke-package/win-unpacked/Gene-In Desktop.exe');
  const wire=await getCurrentFuseWire(executable);
  for(const name of ['RunAsNode','EnableNodeOptionsEnvironmentVariable','EnableNodeCliInspectArguments','GrantFileProtocolExtraPrivileges'])assert.equal(wire[FuseV1Options[name]],48);
  for(const name of ['OnlyLoadAppFromAsar','EnableEmbeddedAsarIntegrityValidation'])assert.equal(wire[FuseV1Options[name]],49);
  const profile=await fs.mkdtemp(path.join(generated,'electron-profile-'));
  const local=path.join(profile,'Local'),roaming=path.join(profile,'Roaming');
  await fs.mkdir(local);await fs.mkdir(roaming);
  if(withRuntime){
    const recordPath=process.env.GENEIN_SMOKE_RUNTIME_RECORD||path.join(generated,'fresh-state.json');
    const record=JSON.parse(await fs.readFile(recordPath,'utf8'));
    const target=path.join(local,'Gene-In Desktop/runtime');
    await fs.mkdir(target,{recursive:true});await fs.copyFile(path.join(record.directory,'runtime.json'),path.join(target,'runtime.json'));
  }
  const settings={withRuntime,expectRecovery:process.env.GENEIN_SMOKE_EXPECT_RECOVERY==='1',recoveryTag:process.env.GENEIN_SMOKE_RECOVERY_TAG,sample:'ui_smoke_'+Date.now(),report:path.join(profile,'report.json'),diagnostic:path.join(profile,'diagnostic.txt'),fixture:path.join(profile,'artificial.fastq'),screenshot:path.join(profile,'setup.png')};
  await fs.writeFile(settings.fixture,'@artificial\nACGTACGTACGT\n+\nIIIIIIIIIIII\n');
  const settingsFile=path.join(profile,'settings.json');await fs.writeFile(settingsFile,JSON.stringify(settings));
  let failure;
  try{await execute(executable,[],{env:{...process.env,LOCALAPPDATA:local,APPDATA:roaming,GENEIN_SMOKE_SETTINGS:settingsFile}});}catch(error){failure=error;}
  const report=JSON.parse(await fs.readFile(settings.report,'utf8'));
  console.log('ELECTRON_SMOKE',JSON.stringify({...report,desktop_commit:commit,profile}));
  await fs.writeFile(path.join(generated,'electron-smoke-latest.json'),JSON.stringify({...report,desktop_commit:commit,profile},null,2));
  if(failure)throw failure;
  assert.equal(report.status,'PASS');
})().catch(error=>{console.error(error);process.exitCode=1;});
