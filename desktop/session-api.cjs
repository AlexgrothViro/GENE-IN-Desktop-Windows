'use strict';
async function request(session,route,body){
  const response=await fetch(session.url+route,{method:body?'POST':'GET',headers:{'X-GeneIn-Session':session.token,'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined,signal:AbortSignal.timeout(body?600000:10000)});
  const text=await response.text();let result;
  try{result=JSON.parse(text);}catch{result={};}
  if(!response.ok){const error=new Error(result.error||`Falha na operação (HTTP ${response.status}).`);error.status=response.status;throw error;}
  return result;
}
async function acknowledge(session){
  try{await request(session,'api/desktop/ack-interrupted',{});}
  catch(error){if(error.status!==404)throw error;}
}
async function closeFailedSession(session,log=()=>{}){
  try{await request(session,'api/desktop/shutdown',{});}
  catch(error){log('Encerramento após falha de abertura: '+error.message+'\n');}
  finally{session.child.stdin.end();}
}
module.exports={request,acknowledge,closeFailedSession};
