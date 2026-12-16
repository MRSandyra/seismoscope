import fs from 'node:fs/promises';
import crypto from 'node:crypto';
const tree=JSON.parse(await fs.readFile('docs/evidence/naturalearth-tree.json','utf8'));
const entry=tree.tree.find(x=>x.path==='geojson/ne_110m_coastline.geojson');
const r=await fetch(entry.url);if(!r.ok)throw Error(`HTTP ${r.status}`);const blob=await r.json();const bytes=Buffer.from(blob.content,'base64');
await fs.mkdir('frontend/public/reference',{recursive:true});
await fs.writeFile('docs/evidence/coastline-original.geojson',bytes);
const original=JSON.parse(bytes);const lines=[];
for(const feature of original.features){const parts=feature.geometry.type==='LineString'?[feature.geometry.coordinates]:feature.geometry.coordinates;for(const coords of parts){let line=[];for(const p of coords){if(line.length&&Math.abs(p[0]-line.at(-1)[0])>180){if(line.length>1)lines.push(line);line=[];}line.push(p.slice(0,2));}if(line.length>1)lines.push(line);}}
const output=JSON.stringify(lines);await fs.writeFile('frontend/public/reference/coastline.json',output);
const ver=tree.tree.find(x=>x.path==='110m_physical/ne_110m_coastline.VERSION.txt');const version=await fetch(ver.url).then(r=>r.json()).then(x=>Buffer.from(x.content,'base64').toString().trim());
await fs.writeFile('frontend/public/reference/provenance.json',JSON.stringify({source_page:'https://www.naturalearthdata.com/downloads/110m-physical-vectors/110m-coastline/',source_repository:'https://github.com/nvkelso/natural-earth-vector',url:entry.url,git_blob:entry.sha,tree_commit:tree.sha,version,fetched_at:new Date().toISOString(),license:'Public domain',terms:'https://www.naturalearthdata.com/about/terms-of-use/',original_sha256:crypto.createHash('sha256').update(bytes).digest('hex'),output_sha256:crypto.createHash('sha256').update(output).digest('hex'),transform:['Extract all line coordinates unchanged','Split discontinuities >180 degrees','Runtime great-circle resample at max 2 degrees angular step'],note:'Official dataset page malformed download link; official linked repository used instead'},null,2));
console.log({version,lines:lines.length,bytes:output.length});
await fs.mkdir('data/reference',{recursive:true});
await fs.copyFile('frontend/public/reference/provenance.json','data/reference/coastline-provenance.json');
