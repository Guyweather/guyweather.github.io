// Staging only: never returns an operational advisory.
export function stageSchedule(input, envelope) {
 if (!input || !['baseline','accurate','enhanced'].includes(input.mode) ||
 !Number.isFinite(input.area_ha) || input.area_ha<=0 ||
 !Number.isFinite(input.efficiency_fraction) || input.efficiency_fraction<=0 || input.efficiency_fraction>1)
 throw new Error('Invalid field inputs');
 if (!envelope || envelope.fixture!==true || envelope.location!==input.location ||
 envelope.mode!==input.mode || !Array.isArray(envelope.days) || !envelope.days.length)
 throw new Error('Staging fixture required');
 let previous=null;
 const days=envelope.days.map(d=>{
 const t=Date.parse(d.date+'T00:00:00Z');
 if(typeof d.date!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(d.date)||!Number.isFinite(t)||new Date(t).toISOString().slice(0,10)!==d.date||
 (previous!==null&&t-previous!==86400000)) throw new Error('Invalid local date sequence');
 previous=t;
 if(!Number.isFinite(d.net_mm)||d.net_mm<0||typeof d.reason!=='string'||!d.reason.trim()||
 typeof d.uncertainty!=='string'||!d.uncertainty.trim()||typeof d.source!=='string'||!d.source.trim()) throw new Error('Incomplete schedule row');
 const gross_mm=d.net_mm/input.efficiency_fraction;
 const litres_ha=gross_mm*10000,total_litres=litres_ha*input.area_ha;
 if(![gross_mm,litres_ha,total_litres].every(Number.isFinite)) throw new Error('Volume overflow');
 return {date:d.date,net_mm:d.net_mm,gross_mm,litres_ha,total_litres,reason:d.reason,uncertainty:d.uncertainty,source:d.source,no_irrigation:d.net_mm===0};
 });
 return {fixture:true,advisory:false,conditional:input.mode==='baseline',days};
}
