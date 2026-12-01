// SPDX-License-Identifier: GPL-3.0-or-later
const {test}=require('node:test');
const assert=require('node:assert/strict');
const http=require('node:http');
const {EventEmitter}=require('node:events');
const {request,acknowledge,closeFailedSession,stop,abandon}=require('../session-api.cjs');

test('legacy acknowledgement is optional and other failures become a visible warning',async()=>{
  let broken=false;const calls=[];
  const server=http.createServer((req,res)=>{
    calls.push(req.url);
    if(req.url.endsWith('/ack-interrupted')){res.writeHead(broken?500:404);return res.end('<html>legacy route</html>');}
    res.setHeader('Content-Type','application/json');res.end('{"ok":true}');
  });
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  const session={url:`http://127.0.0.1:${server.address().port}/`,token:'a'.repeat(64),child:{stdin:{end(){calls.push('stdin-end');}}}};
  try{
    await acknowledge(session);
    await request(session,'api/desktop/health');
    broken=true;const warnings=[];const result=await acknowledge(session,text=>warnings.push(text));assert.equal(result.warnings.length,1);assert.equal(warnings.length,1);
    await closeFailedSession(session);
    assert.deepEqual(calls.slice(-2),['/api/desktop/shutdown','stdin-end']);
  }finally{await new Promise(resolve=>server.close(resolve));}
});

test('an accepting but stalled backend cannot hold opening cleanup or acknowledgement',async()=>{
  const server=http.createServer(()=>{});
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  let ended=false;const warnings=[];
  const session={url:`http://127.0.0.1:${server.address().port}/`,token:'a'.repeat(64),child:{stdin:{end(){ended=true;}}}};
  try{
    const started=Date.now();
    await closeFailedSession(session,text=>warnings.push(text),{timeoutMs:100});
    assert.equal(ended,true);assert.ok(Date.now()-started<3000);assert.equal(warnings.length,1);
    const result=await acknowledge(session,text=>warnings.push(text),{timeoutMs:100});
    assert.equal(result.warnings.length,1);assert.equal(warnings.length,2);
  }finally{server.closeAllConnections();await new Promise(resolve=>server.close(resolve));}
});

test('failed opening always closes its pipe even if the shutdown endpoint fails',async()=>{
  let ended=false;const warnings=[];
  await closeFailedSession({url:'http://127.0.0.1:1/',token:'test',child:{stdin:{end(){ended=true;}}}},text=>warnings.push(text));
  assert.equal(ended,true);assert.equal(warnings.length,1);
});

test('stopping a child has a finite deadline and releases listeners without force-killing',async()=>{
  const server=http.createServer((_req,res)=>res.end('{"ok":true}'));
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  const child=new EventEmitter();child.exitCode=null;
  const session={url:`http://127.0.0.1:${server.address().port}/`,token:'a'.repeat(64),child};
  try{
    await assert.rejects(stop(session,{exitTimeoutMs:100}),/ainda não confirmou/);
    assert.equal(child.listenerCount('close'),0);
    const stopped=stop(session,{exitTimeoutMs:1000});
    setTimeout(()=>{child.exitCode=0;child.emit('close',0);},20);
    await stopped;assert.equal(child.listenerCount('close'),0);
  }finally{server.closeAllConnections();await new Promise(resolve=>server.close(resolve));}
});

test('abandoning a session only closes its private pipe and tolerates a missing or broken one',()=>{
  let ended=0;const warnings=[];
  assert.equal(abandon({child:{stdin:{end(){ended++;}}}}),true);assert.equal(ended,1);
  assert.equal(abandon(null),false);
  assert.equal(abandon({child:{stdin:{end(){throw new Error('pipe closed');}}}},text=>warnings.push(text)),false);
  assert.match(warnings[0],/pipe closed/);
});
