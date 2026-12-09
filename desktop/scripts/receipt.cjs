// SPDX-License-Identifier: GPL-3.0-or-later
const fs=require('node:fs');
const path=require('node:path');
const {createHash}=require('node:crypto');
const root=path.resolve(__dirname,'..');
const buildFile=fs.readFileSync(path.join(root,'dist/win-unpacked/resources/build.json'));
if(!buildFile.equals(fs.readFileSync(path.join(root,'generated/build.json')))){
  throw new Error('O build.json empacotado diverge do build original.');
}
const build=JSON.parse(buildFile);
const buildJsonSha256=createHash('sha256').update(buildFile).digest('hex');
const name=`Gene-In-Desktop-${build.desktop_version}-Windows-x64.exe`;
const file=path.join(root,'dist',name);
const manifest=JSON.parse(fs.readFileSync(path.join(root,'dist/ASSETS.json')));
const record={...build,build_json_sha256:buildJsonSha256,installer:name,installer_bytes:fs.statSync(file).size,installer_sha256:createHash('sha256').update(fs.readFileSync(file)).digest('hex'),app_asar_bytes:manifest.app_asar_bytes,app_asar_sha256:manifest.app_asar_sha256,assets_manifest:'ASSETS.json',state:'ENGINEERING_CANDIDATE'};
fs.writeFileSync(path.join(root,'dist','CANDIDATO.json'),JSON.stringify(record,null,2)+'\n');
fs.writeFileSync(path.join(root,'dist','SHA256SUMS.txt'),`${record.installer_sha256}  ${name}\n`);
console.log('Recibo ligado ao commit:',build.desktop_commit);
