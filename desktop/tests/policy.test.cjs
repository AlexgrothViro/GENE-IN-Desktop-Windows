// SPDX-License-Identifier: GPL-3.0-or-later
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {sessionToken,validBackend,sameOrigin,linuxPath,selectedFile}=require('../policy.cjs');
test('backend addresses reject remote hosts, credentials and injected paths',()=>{
  assert.equal(validBackend('http://127.0.0.1:18760/'),true);
  for(const url of ['https://evil.test/','http://127.0.0.1.evil.test/','http://user@127.0.0.1/','http://127.0.0.1/api','http://127.0.0.1/?token=secret','file:///x'])assert.equal(validBackend(url),false,url);
});
test('session secret is unique and never part of the URL',()=>{
  const a=sessionToken(),b=sessionToken();assert.match(a,/^[a-f0-9]{64}$/);assert.notEqual(a,b);
});
test('origin match does not accept prefix lookalikes',()=>{
  assert.equal(sameOrigin('http://127.0.0.1:12/a','http://127.0.0.1:12'),true);
  assert.equal(sameOrigin('http://127.0.0.1:123/a','http://127.0.0.1:12'),false);
});
test('native paths preserve spaces and accents without shell interpolation',()=>{
  assert.equal(linuxPath('C:\\Amostras de João\\R1.fastq.gz'),'/mnt/c/Amostras de João/R1.fastq.gz');
  for(const input of ['relative.fastq','\\\\server\\share\\x','C:\\x\ncommand',null])assert.throws(()=>linuxPath(input));
});

test('the native picker keeps the resolved file inside its selected folder', async () => {
  const file = 'C:\\Projetos\\arquivo.tsv';
  const folder = 'C:\\Projetos';
  const stat = async () => ({isFile: () => true});
  assert.equal(await selectedFile(file, async value => value, stat), file);
  await assert.rejects(selectedFile(file, async value => value === folder ? folder : 'C:\\Outra pasta\\arquivo.tsv', stat), /pasta escolhida/);
  await assert.rejects(selectedFile(file, async value => value === folder ? 'C:\\Outra pasta' : value, stat), /redirecionamento/);
  for (const invalid of ['C:\\Projetos\\..\\arquivo.tsv', 'C:\\~user\\arquivo.tsv', '\\\\wsl.localhost\\distro\\arquivo.tsv']) {
    await assert.rejects(selectedFile(invalid, async value => value, stat));
  }
});
