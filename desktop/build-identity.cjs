const {createHash}=require('node:crypto');
function environmentIdentity(files,baseCommit){
  const hash=createHash('sha256').update('genein-environment-v1\0'+baseCommit+'\0');
  for(const name of Object.keys(files).sort()){
    const body=Buffer.from(files[name]);hash.update(name+'\0'+body.length+'\0').update(body);
  }
  return hash.digest('hex');
}
module.exports={environmentIdentity};
