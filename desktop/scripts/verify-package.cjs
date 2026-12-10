// SPDX-License-Identifier: GPL-3.0-or-later
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const asar=require('@electron/asar');
const {verifySourceArchive}=require('./source-archive.cjs');
const root=path.resolve(__dirname,'../..');
const resources=path.join(root,'desktop/dist/win-unpacked/resources');
const build=JSON.parse(fs.readFileSync(path.join(resources,'build.json')));
const digest=createHash('sha256').update(fs.readFileSync(path.join(resources,'source.tar'))).digest('hex');
assert.equal(build.source_archive_sha256,digest);
// The optional Gene-In Builder travels inside source.tar (achado #27).
const builder=verifySourceArchive(fs.readFileSync(path.join(resources,'source.tar')));
console.log(`Gene-In Builder ${builder.builderVersion} (${builder.builderCommit}) presente em source.tar`);
assert.equal(build.desktop_commit,execFileSync('git',['-C',root,'rev-parse','HEAD']).toString().trim());
assert.equal(fs.existsSync(path.join(resources,'windows/enable-wsl.ps1')),true);
assert.equal(fs.existsSync(path.join(resources,'genein.ico')),true);
const archive=path.join(resources,'app.asar');
const assets=asar.listPackage(archive).map(name=>name.replaceAll('\\','/').replace(/^\//,''))
  .filter(name=>!asar.statFile(archive,name).files).sort().map(name=>{
    const bytes=asar.extractFile(archive,name);
    return {path:name,bytes:bytes.length,sha256:createHash('sha256').update(bytes).digest('hex')};
  });
for(const name of ['ui/setup.html','ui/setup.js','ui/setup.css'])assert.ok(assets.some(file=>file.path===name&&file.bytes>0),name);
fs.writeFileSync(path.join(root,'desktop/dist/ASSETS.json'),JSON.stringify({desktop_commit:build.desktop_commit,app_asar_bytes:fs.statSync(archive).size,app_asar_sha256:createHash('sha256').update(fs.readFileSync(archive)).digest('hex'),files:assets},null,2)+'\n');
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
  for(const name of ['EnableCookieEncryption','EnableEmbeddedAsarIntegrityValidation','OnlyLoadAppFromAsar'])assert.equal(wire[FuseV1Options[name]],49,name);
  console.log('PASS all packaged code, external bootstrap, desktop commit, source hash, icon and fuses');
}).catch(error=>{console.error(error);process.exitCode=1;});
