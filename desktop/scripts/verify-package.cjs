const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const asar=require('@electron/asar');
const root=path.resolve(__dirname,'../..');
const resources=path.join(root,'desktop/dist/win-unpacked/resources');
const build=JSON.parse(fs.readFileSync(path.join(resources,'build.json')));
const digest=createHash('sha256').update(fs.readFileSync(path.join(resources,'source.tar'))).digest('hex');
assert.equal(build.source_archive_sha256,digest);
assert.equal(build.desktop_commit,execFileSync('git',['-C',root,'rev-parse','HEAD']).toString().trim());
assert.equal(fs.existsSync(path.join(resources,'windows/enable-wsl.ps1')),true);
assert.equal(fs.existsSync(path.join(resources,'genein.ico')),true);
const archive=path.join(resources,'app.asar');
assert.equal(asar.listPackage(archive).some(name=>name.replaceAll('\\','/').replace(/^\/?/,'/').endsWith('/scripts/renderer-smoke.cjs')),false,'O executor de teste não deve integrar o aplicativo entregue.');
const paths=execFileSync('git',['-C',root,'ls-tree','-r','--name-only','HEAD','desktop']).toString().trim().split('\n');
for(const tracked of paths.filter(name=>/^desktop\/[^/]+\.cjs$/.test(name)||/^desktop\/(ui|linux)\//.test(name)||/^desktop\/(BASE|rootfs|environment-recipe)\.json$/.test(name))){
  const file=tracked.slice('desktop/'.length);
  assert.deepEqual(asar.extractFile(archive,file),execFileSync('git',['-C',root,'show','HEAD:'+tracked]),file);
}
assert.deepEqual(fs.readFileSync(path.join(resources,'windows/enable-wsl.ps1')),execFileSync('git',['-C',root,'show','HEAD:desktop/windows/enable-wsl.ps1']));
const {getCurrentFuseWire,FuseV1Options}=require('@electron/fuses');
getCurrentFuseWire(path.join(root,'desktop/dist/win-unpacked/Gene-In Desktop.exe')).then(wire=>{
  for(const name of ['RunAsNode','EnableNodeOptionsEnvironmentVariable','EnableNodeCliInspectArguments','GrantFileProtocolExtraPrivileges'])assert.equal(wire[FuseV1Options[name]],48,name);
  for(const name of ['EnableEmbeddedAsarIntegrityValidation','OnlyLoadAppFromAsar'])assert.equal(wire[FuseV1Options[name]],49,name);
  console.log('PASS all packaged code, external bootstrap, desktop commit, source hash, icon and fuses');
}).catch(error=>{console.error(error);process.exitCode=1;});
