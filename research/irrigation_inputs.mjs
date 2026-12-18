import { pilotSites } from "./pilot_sites.mjs";
export const textures=['sand','loamy sand','sandy loam','loam','silt loam','silt','sandy clay loam','clay loam','silty clay loam','sandy clay','silty clay','clay'];
export function validateIrrigationInputs(x) {
 const errors=[];
 if(!x || typeof x!=='object') return ['input required'];
 const number=(k,min,max,strict=false)=>{if(!Number.isFinite(x[k]) || (strict?x[k]<=min:x[k]<min)||x[k]>max) errors.push(k);};
 if(!['baseline','accurate','enhanced'].includes(x.mode)) errors.push('mode');
 if(!pilotSites.includes(x.location)) errors.push('location');
 if(typeof x.crop_id!=='string'||!x.crop_id.trim()) errors.push('crop_id');
 const date=x.planting_date;
 if(typeof date!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(date)||!Number.isFinite(Date.parse(date))||new Date(date).toISOString().slice(0,10)!==date) errors.push('planting_date');
 number('area_ha',0,Infinity,true); number('efficiency_fraction',0,1,true);
 if(!Number.isFinite(10000/x.efficiency_fraction)||!Number.isFinite(x.area_ha*10000/x.efficiency_fraction)) errors.push('area/efficiency conversion overflow');
 if(x.mode==='accurate'||x.mode==='enhanced') {
  if(!textures.includes(x.texture)) errors.push('texture');
  for(const k of ['field_capacity','wilting_point','current_moisture']) number(k,0,1);
  if(!(x.field_capacity>x.wilting_point)) errors.push('field_capacity > wilting_point');
  if(x.current_moisture<x.wilting_point||x.current_moisture>x.field_capacity) errors.push('current_moisture outside model range');
  number('conductivity_mm_h',0,Infinity); number('infiltration_mm_h',0,Infinity); number('soil_depth_m',0,Infinity,true); number('slope_percent',0,Infinity);
  if(typeof x.groundwater_relevant!=='boolean') errors.push('groundwater_relevant');
  if(x.groundwater_relevant===true) number('groundwater_depth_m',0,Infinity);
 }
 if(x.mode==='enhanced') {
  number('bulk_density_g_cm3',0,Infinity,true); number('porosity',0,1,true); number('organic_matter_fraction',0,1);
  // Dry-mass mixture bounds and assumptions in field_integration.md.
  const f=x.organic_matter_fraction, solid=1-x.porosity;
  const low=solid/((1-f)/2.60+f/1.20), high=solid/((1-f)/2.75+f/1.50);
  if(solid<=0 || x.bulk_density_g_cm3<low*(1-1e-12) || x.bulk_density_g_cm3>high*(1+1e-12))
   errors.push('dry bulk density, porosity and organic matter together (outside supported soil range)');
  if(x.porosity<x.field_capacity||x.porosity<x.current_moisture) errors.push('porosity below water content');
 }
 return errors;
}
