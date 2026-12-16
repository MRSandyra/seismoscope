import fs from 'node:fs/promises';
import {execFileSync} from 'node:child_process';
const started=Date.now(),samples=[];
while(Date.now()-started<305000){
 const now=new Date().toISOString();
 try{const r=await fetch('http://127.0.0.1:8081/api/v1/source-status');const status=await r.json();let resources=[];try{resources=execFileSync('docker',['stats','--no-stream','--format','{{json .}}'],{encoding:'utf8'}).trim().split('\n').filter(Boolean).map(x=>JSON.parse(x)).filter(x=>x.Name.startsWith('seismoscope-'));}catch(e){resources=[{error:String(e)}];}samples.push({checked_at:now,http_status:r.status,status,resources});console.log(now,status.status,status.event_count,status.bootstrap_cursor);}catch(e){samples.push({checked_at:now,error:String(e)});console.log(now,String(e));}
 await fs.writeFile('docs/evidence/live-smoke.json',JSON.stringify({started_at:new Date(started).toISOString(),elapsed_seconds:(Date.now()-started)/1000,samples},null,2));
 await new Promise(r=>setTimeout(r,15000));
}
const logs=execFileSync('docker',['compose','-p','seismoscope-live','logs','--no-color','--no-log-prefix','worker'],{encoding:'utf8'});await fs.writeFile('docs/evidence/live-worker.jsonl',logs);
await fs.writeFile('docs/evidence/live-smoke.json',JSON.stringify({started_at:new Date(started).toISOString(),finished_at:new Date().toISOString(),elapsed_seconds:(Date.now()-started)/1000,samples},null,2));
console.log('Smoke completed',samples.length,'samples');
