// SPDX-License-Identifier: GPL-3.0-or-later
'use strict';
function entry(name,body,epoch=0){
  body=Buffer.from(body);const h=Buffer.alloc(512);h.write(name,0,100,'utf8');
  const oct=(n,pos,size)=>h.write(n.toString(8).padStart(size-1,'0')+'\0',pos,size,'ascii');
  oct(0o644,100,8);oct(0,108,8);oct(0,116,8);oct(body.length,124,12);oct(epoch,136,12);
  h.fill(32,148,156);h.write('0',156);h.write('ustar\0',257,6);h.write('00',263,2);
  const sum=h.reduce((a,b)=>a+b,0);h.write(sum.toString(8).padStart(6,'0')+'\0 ',148,8);
  return Buffer.concat([h,body,Buffer.alloc((512-body.length%512)%512)]);
}
function endOffset(buffer){
  let position=0;
  while(position+512<=buffer.length){
    const header=buffer.subarray(position,position+512);if(header.every(b=>b===0))return position;
    const raw=header.subarray(124,136).toString('ascii').replace(/\0.*$/,'').trim();
    const size=parseInt(raw||'0',8);if(!Number.isSafeInteger(size)||size<0)throw new Error('Arquivo tar inválido.');
    position+=512+Math.ceil(size/512)*512;
  }throw new Error('Fim do arquivo tar ausente.');
}
function append(buffer,items,epoch=0){return Buffer.concat([buffer.subarray(0,endOffset(buffer)),...items.map(([name,data])=>entry(name,data,epoch)),Buffer.alloc(1024)]);}
module.exports={entry,append,endOffset};
