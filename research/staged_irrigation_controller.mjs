import {validateIrrigationInputs} from './irrigation_inputs.mjs';
import {stageSchedule} from './staged_schedule.mjs';
// Staging controller: never accepts operational data.
export function preview(input, fixture) {
 const errors=validateIrrigationInputs(input);
 if(errors.length) return {errors, schedule:null};
 try {return {errors:[],schedule:stageSchedule(input,fixture)};}
 catch(e){return {errors:[e.message],schedule:null};}
}
