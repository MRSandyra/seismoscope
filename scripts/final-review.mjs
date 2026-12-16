import fs from 'node:fs/promises';
import {execFileSync} from 'node:child_process';
import crypto from 'node:crypto';
import path from 'node:path';
const args=['-c',`safe.directory=${path.resolve('.').replaceAll('\\','/')}`];
const files=[...new Set([...execFileSync('git',[...args,'ls-files','--others','--exclude-standard','-z'],{encoding:'utf8'}).split('\0'),...execFileSync('git',[...args,'ls-files','--cached','-z'],{encoding:'utf8'}).split('\0')])].filter(p=>p&&p!=='docs/evidence/final-file-review.json');
const env=await fs.readFile('.env','utf8');const secrets=env.split(/\r?\n/).filter(x=>/PASSWORD=/.test(x)).map(x=>x.slice(x.indexOf('=')+1)).filter(x=>x&&!x.includes('GENERATE_'));
const matches=[];let size=0;const inventory=[];
for(const file of files){const stat=await fs.lstat(file);if(!stat.isFile())continue;const body=await fs.readFile(file);size+=body.length;if(secrets.some(s=>body.includes(Buffer.from(s))))matches.push(file);inventory.push({file,bytes:body.length,sha256:crypto.createHash('sha256').update(body).digest('hex')});}
const report={checked_at:new Date().toISOString(),file_count:inventory.length,total_bytes:size,secret_matches:matches,env_ignored:execFileSync('git',[...args,'check-ignore','.env'],{encoding:'utf8'}).trim()==='.env',files:inventory};await fs.writeFile('docs/evidence/final-file-review.json',JSON.stringify(report,null,2));console.log({file_count:inventory.length,total_bytes:size,secret_matches:matches,env_ignored:report.env_ignored});if(matches.length)process.exitCode=1;
