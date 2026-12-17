export const REGION9 = Object.freeze(['Aishalton','Annai','Karasabai','Lethem','Rupunau','Surama']);
export function eligible(row, approvals) {
 if (!row || row.variable==='precipitation' || !REGION9.includes(row.location)) return false;
 if (row.location==='Karasabai' && row.variable==='wind_speed_10m' && [5,6].includes(row.lead_day)) return false;
 if (row.variable==='temperature_2m' && !(row.value > -80 && row.value < 65)) return false;
 const units={temperature_2m:'°C',precipitation:'mm',relative_humidity_2m:'%',wind_speed_10m:'km/h'};
 if (!Object.hasOwn(units,row.variable) || row.unit!==units[row.variable]) return false;
 if (!Number.isInteger(row.lead_day)||row.lead_day<1||row.lead_day>7||!Number.isFinite(row.value)) return false;
 if (row.variable!=='temperature_2m'&&row.value<0 || row.variable==='relative_humidity_2m'&&row.value>100) return false;
 const utcHour = t => typeof t==='string' && /^\d{4}-\d{2}-\d{2}T\d{2}:00:00(?:\.000)?Z$/.test(t) &&
   Number.isFinite(Date.parse(t)) && new Date(t).toISOString()===t.replace(/(?:\.000)?Z$/,'.000Z');
 if (!utcHour(row.issued_at)||!utcHour(row.valid_at)) return false;
 const hours=(Date.parse(row.valid_at)-Date.parse(row.issued_at))/3600000;
 if (!Number.isFinite(hours)||hours<=0||Math.ceil(hours/24)!==row.lead_day) return false;
 if (typeof row.model_version!=='string'||!row.model_version.trim()) return false;
 // Decisions are a current snapshot, not a time-ordered history. Never
 // infer precedence from array order or trust the provider to approve itself.
 if (!Array.isArray(approvals)) return false;
 const matching=approvals.filter(a=>a&&a.location===row.location&&
   a.variable===row.variable&&a.lead_day===row.lead_day&&a.model_version===row.model_version);
 if(matching.length!==1) return false;
 const decision=matching[0];
 return decision.approved===true&&typeof decision.evidence==='string'&&decision.evidence.trim().length>0;
}
export function publication(raw,derived,approvals=[]) {const candidates=Array.isArray(derived)?derived.filter(r=>eligible(r,approvals)):[]; const key=r=>JSON.stringify([r.location,r.variable,Date.parse(r.issued_at),Date.parse(r.valid_at)]); const counts=new Map(); for(const r of candidates) counts.set(key(r),(counts.get(key(r))||0)+1); return {raw,derived:candidates.filter(r=>counts.get(key(r))===1)};}
