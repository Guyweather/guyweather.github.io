// Offline release smoke. No approval records are loaded or written.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {publication, REGION9} from './publication_gate.mjs';
const read = name => JSON.parse(readFileSync(new URL(name,import.meta.url)));
const sites=read('./locations.json');
assert.equal(new Set(sites.map(x=>x.name)).size,40);
const units={temperature_2m:'°C',relative_humidity_2m:'%',wind_speed_10m:'km/h',precipitation:'mm'};
const issued_at='2026-12-15T00:00:00Z';
let blocked=0, allowed=0;
for(const {name:location} of sites) for(let lead_day=1;lead_day<=10;lead_day++)
 for(const [variable,unit] of Object.entries(units)){
  const valid_at=new Date(Date.parse(issued_at)+lead_day*86400000).toISOString();
  const row={location,variable,unit,lead_day,issued_at,valid_at,value:25,model_version:'test-only'};
  const raw=Object.freeze([{...row,value:24}]);
  const approval={...row,approved:true,evidence:'in-memory test only'};
  const closed=publication(raw,[row]);
  assert.equal(closed.raw,raw);
  assert.deepEqual(closed.derived,[]);
  assert.deepEqual(publication(raw,[row],[{...approval,approved:false}]).derived,[]);
  assert.deepEqual(publication(raw,[row,row],[approval]).derived,[]);
  const revoked={...approval,approved:false};
  for(const decisions of [[revoked,approval],[approval,revoked],[approval,approval]]){
   const outcome=publication(raw,[row],decisions);
   assert.equal(outcome.raw,raw);
   assert.deepEqual(outcome.derived,[]);
  }
  const test=publication(raw,[row],[approval]);
  assert.equal(test.raw,raw);
  const expected=REGION9.includes(location)&&lead_day<=7&&variable!=='precipitation'&&
    !(location==='Karasabai'&&variable==='wind_speed_10m'&&[5,6].includes(lead_day));
  assert.deepEqual(test.derived,expected?[row]:[]);
  const other={...revoked,model_version:'unrelated'};
  assert.deepEqual(publication(raw,[row],[other,approval]),test);
  if(expected)allowed++;else blocked++;
 }
assert.equal(blocked,1476);
assert.equal(allowed,124);
let total=0;
for(const [name,issue] of [['20261214T18Z','2026-12-14T18:00:00Z'],['20261215T00Z','2026-12-15T00:00:00Z']]){
 const locked=read('./locked/'+name+'.json');
 const rows=locked.map(x=>({location:x.site,variable:x.variable,unit:units[x.variable],
    issued_at:issue,valid_at:new Date(x.valid).toISOString(),
    lead_day:Math.ceil((Date.parse(x.valid)-Date.parse(issue))/86400000),
    value:x.adjusted,model_version:x.model}));
 const raw=Object.freeze(locked.map(x=>x.raw));
 const result=publication(raw,rows);
 assert.equal(result.raw,raw);
 assert.deepEqual(result.derived,[]);
 total+=rows.length;
}
assert.equal(total,1224);
console.log('Publication smoke passed. 1600 default denials, 4800 ambiguous decisions blocked, 1476 scope denials and 124 synthetic controls. 1224 locked rows withheld.');
