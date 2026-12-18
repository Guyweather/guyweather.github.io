import assert from 'node:assert/strict';
import {validateIrrigationInputs as v} from './irrigation_inputs.mjs';
const b={mode:'baseline',location:'Lethem',crop_id:'cassava',planting_date:'2026-12-01',area_ha:2,efficiency_fraction:.8};
const a={...b,mode:'accurate',texture:'loam',field_capacity:.27,wilting_point:.12,current_moisture:.2,conductivity_mm_h:10,infiltration_mm_h:8,soil_depth_m:.6,slope_percent:2,groundwater_relevant:false};
const e={...a,mode:'enhanced',bulk_density_g_cm3:1.3,porosity:.5,organic_matter_fraction:.03};
for(const x of [b,a,e]) assert.deepEqual(v(x),[]);
for(const x of [{...b,area_ha:''},{...b,efficiency_fraction:80},{...b,planting_date:'2026-02-30'},{...b,location:'Georgetown'},{...a,current_moisture:null},{...a,field_capacity:.1},{...a,groundwater_relevant:true},{...e,porosity:.1},{...e,bulk_density_g_cm3:NaN},{...e,organic_matter_fraction:undefined}]) assert.ok(v(x).length);
assert.ok(v({...b,area_ha:1e308}).includes('area/efficiency conversion overflow'));
assert.ok(v({...b,efficiency_fraction:Number.MIN_VALUE}).includes('area/efficiency conversion overflow'));
assert.ok(v({...b,area_ha:1e-300,efficiency_fraction:1e-310}).includes('area/efficiency conversion overflow'));
console.log('16 irrigation input checks passed');
assert.ok(v({...b,location:"Fixture only"}).includes("location"));
for (const current_moisture of [.01,.28]) assert.ok(v({...e,current_moisture}).length);
for (const current_moisture of [.12,.27]) assert.deepEqual(v({...a,current_moisture}),[]);
assert.ok(v({...e,bulk_density_g_cm3:10}).length);
assert.ok(v({...e,porosity:1}).length);
for(const [organic_matter_fraction,lo,hi] of [[0,1.30,1.375],[1,.60,.75],[.5,.5/(.5/2.6+.5/1.2),.5/(.5/2.75+.5/1.5)]]) {
 const field={...e,organic_matter_fraction};
 for(const bulk_density_g_cm3 of [lo,hi]) assert.deepEqual(v({...field,bulk_density_g_cm3}),[]);
 for(const bulk_density_g_cm3 of [lo-1e-6,hi+1e-6]) assert.ok(v({...field,bulk_density_g_cm3}).length);
}
console.log('Density, porosity and dry organic fraction boundaries passed');
