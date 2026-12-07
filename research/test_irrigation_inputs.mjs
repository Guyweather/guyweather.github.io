import assert from 'node:assert/strict';
import {validateIrrigationInputs as v} from './irrigation_inputs.mjs';
const b={mode:'baseline',location:'Lethem',crop_id:'cassava',planting_date:'2026-12-01',area_ha:2,efficiency_fraction:.8};
const a={...b,mode:'accurate',texture:'loam',field_capacity:.27,wilting_point:.12,current_moisture:.2,conductivity_mm_h:10,infiltration_mm_h:8,soil_depth_m:.6,slope_percent:2,groundwater_relevant:false};
const e={...a,mode:'enhanced',bulk_density_g_cm3:1.3,porosity:.5,organic_matter_fraction:.03};
for(const x of [b,a,e]) assert.deepEqual(v(x),[]);
for(const x of [{...b,area_ha:''},{...b,efficiency_fraction:80},{...b,planting_date:'2026-02-30'},{...b,location:'Georgetown'},{...a,current_moisture:null},{...a,field_capacity:.1},{...a,groundwater_relevant:true},{...e,porosity:.1},{...e,bulk_density_g_cm3:NaN},{...e,organic_matter_fraction:undefined}]) assert.ok(v(x).length);
console.log('13 irrigation input checks passed');
