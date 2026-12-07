export const REGION9 = Object.freeze(['Aishalton','Annai','Karasabai','Lethem','Rupunau','Surama']);
export function eligible(row, approvals) {
 if (!row || !REGION9.includes(row.location)) return false;
 const units={temperature_2m:'°C',precipitation:'mm',relative_humidity_2m:'%',wind_speed_10m:'km/h'};
 if (!Object.hasOwn(units,row.variable) || row.unit!==units[row.variable]) return false;
 if (!Number.isInteger(row.lead_day)||row.lead_day<1||row.lead_day>7||!Number.isFinite(row.value)) return false;
 if (row.variable!=='temperature_2m'&&row.value<0 || row.variable==='relative_humidity_2m'&&row.value>100) return false;
 if (typeof row.issued_at!=='string'||typeof row.valid_at!=='string'||!row.issued_at.endsWith('Z')||!row.valid_at.endsWith('Z')) return false;
 const hours=(Date.parse(row.valid_at)-Date.parse(row.issued_at))/3600000;
 if (!Number.isFinite(hours)||hours<=0||Math.ceil(hours/24)!==row.lead_day) return false;
 if (typeof row.model_version!=='string'||!row.model_version.trim()) return false;
 return Array.isArray(approvals)&&approvals.some(a=>a&&a.location===row.location&&a.variable===row.variable&&a.lead_day===row.lead_day&&a.model_version===row.model_version&&a.approved===true&&typeof a.evidence==='string'&&a.evidence.trim().length>0);
}
export function publication(raw,derived,approvals=[]) {const candidates=Array.isArray(derived)?derived.filter(r=>eligible(r,approvals)):[]; const key=r=>JSON.stringify([r.location,r.variable,Date.parse(r.issued_at),Date.parse(r.valid_at)]); const counts=new Map(); for(const r of candidates) counts.set(key(r),(counts.get(key(r))||0)+1); return {raw,derived:candidates.filter(r=>counts.get(key(r))===1)};}
