// SPDX-License-Identifier: GPL-3.0-or-later
'use strict';
// Checks that source.tar (scripts/package-source.cjs) carries what the optional Gene-In Builder
// needs inside WSL: its vendored source, the lock of its separate environment and the installer,
// and that the vendored version is the one the adapter expects (achado #27).
const BUILDER_FILES=[
  'third_party/genein-builder/pyproject.toml',
  'third_party/genein-builder/COMMIT',
  'third_party/genein-builder/src/genein_builder/__init__.py',
  'third_party/builder-env.linux-64.explicit.txt',
  'desktop/linux/install-builder.sh',
  'desktop/linux/builder_status.py',
  'scripts/pipeline/assemblers/builder_adapter.py',
];

// Regular files of a ustar/pax archive as made by git archive: name -> contents.
function tarFiles(buffer){
  const files=new Map();let position=0,longName=null;
  while(position+512<=buffer.length){
    const header=buffer.subarray(position,position+512);
    if(header.every(byte=>byte===0))break;
    const field=(start,end)=>header.subarray(start,end).toString('utf8').replace(/\0.*$/s,'');
    const size=parseInt(field(124,136).trim()||'0',8);
    if(!Number.isSafeInteger(size)||size<0)throw new Error('Arquivo tar inválido.');
    const type=field(156,157)||'0';
    const body=buffer.subarray(position+512,position+512+size);
    const prefix=field(345,500);
    const name=longName??(prefix?prefix+'/':'')+field(0,100);
    if(type==='x'){
      const match=/(?:^|\n)\d+ path=([^\n]*)\n/.exec(body.toString('utf8'));
      longName=match?match[1]:null;
    }else{
      if(type==='0')files.set(name,body);
      longName=null;
    }
    position+=512+Math.ceil(size/512)*512;
  }
  return files;
}

function verifySourceArchive(buffer){
  const files=tarFiles(buffer);
  const missing=BUILDER_FILES.filter(name=>!files.has(name)||!files.get(name).length);
  if(missing.length)throw new Error('source.tar sem o montador opcional Gene-In Builder: falta(m) '+missing.join(', ')+
    '. Confira as entradas third_party/genein-builder e o lock em scripts/package-source.cjs.');
  const vendored=/^__version__ = "([^"]+)"$/m.exec(files.get('third_party/genein-builder/src/genein_builder/__init__.py').toString('utf8'))?.[1];
  const expected=/^EXPECTED_VERSION = "([^"]+)"$/m.exec(files.get('scripts/pipeline/assemblers/builder_adapter.py').toString('utf8'))?.[1];
  if(!vendored||vendored!==expected)throw new Error(`source.tar: Gene-In Builder embutido ${vendored||'sem versão'}, mas o adaptador espera ${expected||'sem versão'}.`);
  const commit=files.get('third_party/genein-builder/COMMIT').toString('utf8').trim();
  if(!/^[a-f0-9]{40}$/.test(commit))throw new Error('source.tar: third_party/genein-builder/COMMIT inválido.');
  return {builderVersion:vendored,builderCommit:commit,files:files.size};
}

module.exports={BUILDER_FILES,tarFiles,verifySourceArchive};
