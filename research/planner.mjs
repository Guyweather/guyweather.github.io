import { fields, parseForm } from "./staged_farmer_form.mjs";
import { validateIrrigationInputs, textures } from "./irrigation_inputs.mjs";
import { pilotSites } from "./pilot_sites.mjs";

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
  bulk_density_g_cm3: "Dry bulk density (g/cm³)",
  porosity: "Porosity (0–1)",
  organic_matter_fraction: "Organic matter (dry mass fraction, 0–1)",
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
  form.hidden = !pilotSites.includes(name);
  $("site-scope").textContent = name + (form.hidden
    ? " · Raw weather only"
    : " · Pilot site · Raw weather and field input checks");
  $("coverage").textContent = form.hidden
    ? "Field input checks are available at these pilot sites — " + pilotSites.join(", ") + "."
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
$("pilot-control").hidden = false;
$("pilot-only").onchange = () => {
  const select = $("place");
  const previous = select.value;
  const onlyPilot = $("pilot-only").checked;
  for (const option of select.options)
    option.hidden = onlyPilot && !pilotSites.includes(locations[+option.value].name);
  for (const group of select.children)
    group.hidden = !group.querySelector("option:not([hidden])");
  if (onlyPilot && !pilotSites.includes(locations[+previous].name)) {
    select.value = select.querySelector("option:not([hidden])").value;
    select.dispatchEvent(new Event("change", {bubbles: true}));
  }
};
$("place").addEventListener("change", changePlace);
changePlace();
