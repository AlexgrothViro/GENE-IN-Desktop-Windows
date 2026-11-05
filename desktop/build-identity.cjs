const {createHash}=require('node:crypto');
function environmentIdentity(files,baseCommit,recipeVersion=1){
  if(!Number.isSafeInteger(recipeVersion)||recipeVersion<1)throw new Error('Versão da receita de ambiente inválida.');
  const hash=createHash('sha256').update('genein-environment-v2\0'+baseCommit+'\0recipe:'+recipeVersion+'\0');
  for(const name of Object.keys(files).sort()){
    const body=Buffer.from(files[name]);hash.update(name+'\0'+body.length+'\0').update(body);
  }
  return hash.digest('hex');
}
module.exports={environmentIdentity};
