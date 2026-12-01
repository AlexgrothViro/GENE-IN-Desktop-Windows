// SPDX-License-Identifier: GPL-3.0-or-later
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {createSleepGuard}=require('../sleep-guard.cjs');

function fakeBlocker(){
  const started=new Set();let next=1;const calls=[];
  return {calls,started,
    start(kind){calls.push('start:'+kind);started.add(next);return next++;},
    stop(id){calls.push('stop');started.delete(id);},
    isStarted(id){return started.has(id);}};
}

test('sleep guard holds one blocker while busy and releases it when idle',()=>{
  const blocker=fakeBlocker(),changes=[];
  const guard=createSleepGuard(blocker,held=>changes.push(held));
  guard.update(false);assert.deepEqual(blocker.calls,[]);
  guard.update(true);guard.update(true);
  assert.deepEqual(blocker.calls,['start:prevent-app-suspension']);assert.equal(guard.active,true);
  guard.update(false);guard.update(false);
  assert.deepEqual(blocker.calls,['start:prevent-app-suspension','stop']);assert.equal(guard.active,false);
  assert.deepEqual(changes,[true,false]);
});

test('sleep guard release is safe on every exit path, including a blocker stopped elsewhere',()=>{
  const blocker=fakeBlocker();const guard=createSleepGuard(blocker);
  guard.release();
  guard.update(true);blocker.started.clear();
  guard.release();assert.equal(guard.active,false);
  assert.deepEqual(blocker.calls,['start:prevent-app-suspension']);
  guard.update(true);assert.equal(blocker.started.size,1);guard.release();assert.equal(blocker.started.size,0);
});
