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
for(const file of ['main.cjs','wsl.cjs','locations.cjs','preload.cjs','ui/setup.js']){
  assert.deepEqual(asar.extractFile(archive,file),execFileSync('git',['-C',root,'show','HEAD:desktop/'+file]));
}
console.log('PASS packaged code, desktop commit, source hash, external Windows bootstrap and icon');
