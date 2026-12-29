// Which printer type and nozzle the parts are sliced for (the wider profile catalog's details,
// "Which printer type and nozzle the parts are sliced for"): two pure functions over the
// catalog's printers, `catalog.printers` of the table of settings in format 2, one row a printer
// type and nozzle ({name, nozzle_flow, model, nozzle_diameter_mm, offered, ...}). The one place
// the mapping lives: the Printers section, the printer choice, the Settings step and the plate
// configuration take their answer. A model is compared as it is, in Orca's form ("Bambu Lab
// H2S"), the form the printer object's `model` has; nothing adds "Bambu Lab ".

// Printer delivery's tolerance on a nozzle's diameter.
export const DIAMETER_TOLERANCE_MM = 0.01;
const FLOWS = ['standard', 'high_flow'];

const rowsOf = (printers) => (Array.isArray(printers) ? printers.filter((p) => p && typeof p === 'object') : []);
export const sameDiameter = (a, b) => Number.isFinite(a) && Number.isFinite(b) && Math.abs(a - b) <= DIAMETER_TOLERANCE_MM + 1e-9;

// printerTypeAndNozzle(printers, model, nozzle): from a printer type (model) and a nozzle
// ({diameter_mm, flow}: the nozzle chosen, or a fitted or listed one) to the pair
// {printer, nozzle_flow} of the plate configuration, or {reason}: 'model_not_known' (no model),
// 'model_not_in_catalog', 'nozzle_not_in_catalog' (no such size and flow for the model, an A1
// reporting High Flow among them) or 'printer_type_and_nozzle_not_offered' (the offered list no
// longer offers it). The flow is standard when the diameter is 0.2 mm or the flow is null.
export function printerTypeAndNozzle(printers, model, nozzle) {
  if (typeof model !== 'string' || !model) return { reason: 'model_not_known' };
  const ofModel = rowsOf(printers).filter((p) => p.model === model);
  if (!ofModel.length) return { reason: 'model_not_in_catalog' };
  if (!nozzle || typeof nozzle !== 'object' || !Number.isFinite(nozzle.diameter_mm)) return { reason: 'nozzle_not_in_catalog' };
  const flow = sameDiameter(nozzle.diameter_mm, 0.2) || nozzle.flow == null ? 'standard' : nozzle.flow;
  const found = ofModel.find((p) => sameDiameter(p.nozzle_diameter_mm, nozzle.diameter_mm) && p.nozzle_flow === flow);
  if (!found) return { reason: 'nozzle_not_in_catalog' };
  if (found.offered === false) return { reason: 'printer_type_and_nozzle_not_offered' };
  return { printer: found.name, nozzle_flow: found.nozzle_flow };
}

// nozzlesOf(printers, model): the offered nozzles of a printer type, [{diameter_mm, flow}], in the
// order 0.2, 0.4, 0.6, 0.8 mm, standard before High Flow. Empty for a model the catalog does not
// hold or offers nothing for: not a printer type PenguinSlicer slices for.
export function nozzlesOf(printers, model) {
  if (typeof model !== 'string' || !model) return [];
  return rowsOf(printers)
    .filter((p) => p.model === model && p.offered !== false && FLOWS.includes(p.nozzle_flow) && Number.isFinite(p.nozzle_diameter_mm))
    .map((p) => ({ diameter_mm: p.nozzle_diameter_mm, flow: p.nozzle_flow }))
    .sort((a, b) => a.diameter_mm - b.diameter_mm || FLOWS.indexOf(a.flow) - FLOWS.indexOf(b.flow));
}
