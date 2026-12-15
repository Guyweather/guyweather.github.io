import assert from 'node:assert/strict';
import {publication,eligible} from './publication_gate.mjs';
const row={location:'Lethem',variable:'temperature_2m',lead_day:1,value:30,unit:'°C',issued_at:'2026-12-06T00:00:00Z',valid_at:'2026-12-06T12:00:00Z',model_version:'candidate-v1'};
const approval={...row,approved:true,evidence:'synthetic-test-only'};
const raw=Object.freeze(Array.from({length:40},(_,i)=>Object.freeze({id:i})));
assert.equal(publication(raw,[row]).raw,raw);
assert.equal(publication(raw,[row]).derived.length,0);
assert.equal(publication(raw,[row],[approval]).derived.length,1);
for(const patch of [{location:'Georgetown'},{lead_day:8},{value:NaN},{value:null},{unit:'K'},{model_version:'other'},{valid_at:'2026-12-05T00:00:00Z'},{issued_at:'badZ'}]) assert.equal(eligible({...row,...patch},[approval]),false);
assert.equal(eligible(row,[{...approval,evidence:''}]),false);
assert.equal(eligible(row,[{...approval,approved:false}]),false);
assert.equal(publication(raw,[row,{...row,value:31}],[approval]).derived.length,0);
assert.equal(publication(raw,[row,{...row,valid_at:'2026-12-06T12:00:00.000Z'}],[approval]).derived.length,0);
assert.equal(publication(raw,[row,{...row,valid_at:'2026-12-06T13:00:00Z'}],[approval]).derived.length,2);
assert.equal(publication(raw,[row,row],[approval]).raw,raw);
console.log('17 publication gate checks passed');
for (const patch of [
 {variable:'precipitation',unit:'mm'},
 {issued_at:'2026-02-30T00:00:00Z',valid_at:'2026-03-02T12:00:00Z'},
 {issued_at:'2026-12-06T00:30:00Z'}
]) assert.equal(eligible({...row,...patch},[{...approval,...patch}]),false);
console.log('Rain and UTC safeguards passed');
for (const lead of [4,5,6,7]) {
 const wind={...row,location:'Karasabai',variable:'wind_speed_10m',unit:'km/h',lead_day:lead,valid_at:new Date(Date.parse(row.issued_at)+lead*86400000).toISOString()};
 assert.equal(eligible(wind,[{...wind,approved:true,evidence:'test-only'}]),![5,6].includes(lead));
}
for(const value of [-80,65]) assert.equal(eligible({...row,value},[approval]),false);
console.log('Wind exclusions and temperature bounds passed');
const outside = {...row, location:"Fixture only"};
assert.equal(eligible(outside,[{...approval,location:outside.location}]),false);
