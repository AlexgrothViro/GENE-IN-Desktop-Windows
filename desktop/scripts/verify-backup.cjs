// SPDX-License-Identifier: GPL-3.0-or-later
// Synthetic backup check against the explicitly created verification distribution.
const fs=require('node:fs/promises');
const path=require('node:path');
const assert=require('node:assert/strict');
const {WslRuntime,hash}=require('../wsl.cjs');
const {linuxPath}=require('../policy.cjs');
(async()=>{
  const desktop=path.resolve(__dirname,'..');
  const record=JSON.parse(await fs.readFile(path.join(desktop,'generated/fresh-state.json'),'utf8'));
  assert.match(path.basename(record.directory),/^verification-\d+$/);
  const runtime=new WslRuntime(record.directory,path.join(desktop,'generated/source.tar'),path.join(desktop,'linux'),text=>process.stdout.write(text));
  await runtime.load();await runtime.owned();
  const id=Date.now();
  const fixture=path.join(desktop,`generated/backup-external-${id}.fastq`);
  const output=path.join(desktop,`generated/backup-verification-${id}.tar`);
  const content='artificial linked backup input\n';await fs.writeFile(fixture,content);
  await runtime.ensureDrive(fixture);
  const name=`backup_link_${id}.fastq`;
  await runtime.exec(['ln','-s',linuxPath(fixture),'/home/genein/work/data/raw/'+name]);
  await runtime.backup(output,false);
  const code="import sys,tarfile; from pathlib import Path; archive=tarfile.open(sys.argv[1]); member=archive.getmember('data/raw/'+sys.argv[2]); assert member.isfile(); assert archive.extractfile(member).read()==sys.argv[3].encode(); print('LINKED_CONTENT_VERIFIED'); archive.close()";
  const result=await runtime.exec(['python3','-c',code,linuxPath(output),name,content]);
  assert.match(result,/LINKED_CONTENT_VERIFIED/);
  assert.equal(runtime.state.lastBackup.sha256,await hash(output));
  console.log('BACKUP_VERIFICATION',JSON.stringify({status:'PASS',path:output,bytes:(await fs.stat(output)).size,sha256:await hash(output),linked_external_content:true,includesBanks:false}));
})().catch(error=>{console.error(error);process.exitCode=1;});
