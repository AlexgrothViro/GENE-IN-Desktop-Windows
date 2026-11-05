const {test}=require('node:test');
const assert=require('node:assert/strict');
const http=require('node:http');
const {request,acknowledge,closeFailedSession}=require('../session-api.cjs');

test('legacy HTML 404 for acknowledgement is optional, other failures are visible',async()=>{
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
    broken=true;await assert.rejects(acknowledge(session),error=>error.status===500);
    await closeFailedSession(session);
    assert.deepEqual(calls.slice(-2),['/api/desktop/shutdown','stdin-end']);
  }finally{await new Promise(resolve=>server.close(resolve));}
});

test('failed opening always closes its pipe even if the shutdown endpoint fails',async()=>{
  let ended=false;const warnings=[];
  await closeFailedSession({url:'http://127.0.0.1:1/',token:'test',child:{stdin:{end(){ended=true;}}}},text=>warnings.push(text));
  assert.equal(ended,true);assert.equal(warnings.length,1);
});
