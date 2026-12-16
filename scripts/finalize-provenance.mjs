import fs from 'node:fs/promises';
import crypto from 'node:crypto';
const file='data/demo/manifest.json',manifest=JSON.parse(await fs.readFile(file,'utf8'));
const coast=JSON.parse(await fs.readFile('frontend/public/reference/provenance.json','utf8'));
manifest.reference_coastline={name:'Natural Earth 1:110m coastline',version:coast.version,fetched_at:coast.fetched_at,url:coast.url,original_sha256:coast.original_sha256,output_sha256:coast.output_sha256,license:coast.license,transformation_steps:coast.transform};
manifest.file_hashes['source-status.json']=crypto.createHash('sha256').update(await fs.readFile('data/demo/source-status.json')).digest('hex');
await fs.writeFile(file,JSON.stringify(manifest,null,2));
console.log('Added verified reference asset and source-status provenance; seed --replace-demo required for existing demo');
