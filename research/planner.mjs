import { fields, parseForm } from "./staged_farmer_form.mjs";
import { validateIrrigationInputs, textures } from "./irrigation_inputs.mjs";
import { REGION9 } from "./publication_gate.mjs";

const labels = {
  crop_id: "Crop",
  planting_date: "Planting date",
  area_ha: "Area (ha)",
  efficiency_fraction: "Irrigation efficiency (0–1)",
  texture: "Soil texture",
  field_capacity: "Field capacity (m³/m³)",
  wilting_point: "Wilting point (m³/m³)",
  current_moisture: "Current moisture (m³/m³)",
  conductivity_mm_h: "Hydraulic conductivity (mm/h)",
  infiltration_mm_h: "Infiltration rate (mm/h)",
  soil_depth_m: "Soil depth (m)",
  slope_percent: "Slope (%)",
  groundwater_relevant: "Does groundwater affect the root zone?",
  groundwater_depth_m: "Depth to groundwater (m)",
  bulk_density_g_cm3: "Bulk density (g/cm³)",
  porosity: "Porosity (0–1)",
  organic_matter_fraction: "Organic matter (0–1)",
};
const options = {
  crop_id: {
    cassava_first_year: "Cassava · first year",
    field_maize: "Field maize",
    tomato: "Tomato",
    cabbage: "Cabbage",
  },
  groundwater_relevant: { true: "Yes", false: "No" },
  texture: Object.fromEntries(textures.map((v) => [v, v])),
};
const form = $("farm"),
  mode = $("mode"),
  message = $("feedback");
for (const [k, title] of Object.entries(labels)) {
  const label = document.createElement("label");
  label.textContent = title;
  const el = document.createElement(options[k] ? "select" : "input");
  el.name = k;
  if (options[k]) {
    el.add(new Option("Choose…", ""));
    for (const [v, t] of Object.entries(options[k])) el.add(new Option(t, v));
  } else {
    el.type = k === "planting_date" ? "date" : "number";
    el.step = "any";
  }
  label.append(el);
  $("inputs").append(label);
}
const saveField = $("save-field");
function clearExport() {
  saveField.hidden = true;
  saveField.removeAttribute("href");
}
function syncFields() {
  clearExport();
  const active = fields(
    mode.value,
    form.elements.groundwater_relevant.value === "true",
  );
  for (const k of Object.keys(labels)) {
    const el = form.elements[k];
    el.parentElement.hidden = el.disabled = !active.includes(k);
    el.removeAttribute("aria-invalid");
  }
  message.textContent = "";
}
function changePlace() {
  const name = locations[+$("place").value].name;
  form.reset();
  form.hidden = !REGION9.includes(name);
  $("coverage").textContent = form.hidden
    ? "Field input checks are available for Aishalton, Annai, Karasabai, Lethem, Rupunau and Surama."
    : "Check your field data for " + name + ". Inputs stay on this device.";
  syncFields();
}
form.oninput = syncFields;
form.onsubmit = (e) => {
  e.preventDefault();
  const input = parseForm(mode.value, {
    ...Object.fromEntries(new FormData(form)),
    location: locations[+$("place").value].name,
  });
  clearExport();
  const errors = validateIrrigationInputs(input);
  if (!errors.length) {
    saveField.href = "data:application/json;charset=utf-8," +
      encodeURIComponent(JSON.stringify({version: 1, field: input}));
    saveField.hidden = false;
  }
  for (const key of errors)
    form.elements[key]?.setAttribute("aria-invalid", "true");
  message.textContent = errors.length
    ? "Check " +
      errors.map((k) => labels[k] || k.replaceAll("_", " ")).join(", ") +
      "."
    : "Input checks passed. No irrigation schedule has been issued.";
};
$("place").addEventListener("change", changePlace);
changePlace();
