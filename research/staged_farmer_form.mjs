// Staged form schema and parser; no operational advisory or fixture publication.
const base=['location','crop_id','planting_date','area_ha','efficiency_fraction'];
const soil=['texture','field_capacity','wilting_point','current_moisture','conductivity_mm_h','infiltration_mm_h','soil_depth_m','slope_percent','groundwater_relevant'];
const enhanced=['bulk_density_g_cm3','porosity','organic_matter_fraction'];
export function fields(mode, groundwater=false){
 if(!['baseline','accurate','enhanced'].includes(mode)) throw Error('Invalid mode');
 return [...base,...(mode==='baseline'?[]:[...soil,...(groundwater?['groundwater_depth_m']:[])]),...(mode==='enhanced'?enhanced:[])];
}
export function parseForm(mode, values){
 const relevant=values.groundwater_relevant==='true';
 const out={mode};
 for(const key of fields(mode,relevant)){
 const v=values[key];
 if(key==='groundwater_relevant'){if(v==='true'||v==='false')out[key]=relevant;}
 else if(['location','crop_id','planting_date','texture'].includes(key))out[key]=v;
 else if(typeof v==='string'&&v.trim()!=='')out[key]=Number(v);
 }
 return out;
}
