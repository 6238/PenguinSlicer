// The tools, in the one fixed order Claude is given them, collected from the files that hold them.
// A tool module exports `tools`, a list of
//
//   { name, title, description,
//     readOnly, destructive, idempotent,       // all three stated
//     inputSchema, outputSchema,               // JSON Schema; a file argument carries "x-mcp-file"
//     needsPlate,                              // true: the plate named by `plate` is opened first;
//                                              // 'new': an empty plate is begun (make_plate)
//     async run(call) {} }                     // {structured, pictures?, wait?}, or throws ToolRefusal(report)
//
// A tool with `needsPlate: true` whose call names no plate (`plate` left out, where its schema lets
// it be) runs without one. `call` is
//
//   { input,                  // held to the tool's inputSchema before run() is called
//     files,                  // [{name, bytes, sha256}]
//     user,                   // {id, name, timeZone, configurations}
//     wizard,                 // the page's objects for this call (wizard/engine/opening.js)
//     pictures,               // plate(), faces(), layer() (wizard/engine/pictures/index.js)
//     now,                    // milliseconds since 1970, at the call's start
//     offsetMin,              // the user's minutes BEHIND UTC at `now`, as the page counts them
//                             // (Date's getTimezoneOffset): 480 in California in winter
//     offsetAt(ms),           // the same at another moment
//     inThread }              // inThread(moduleUrl, name, args): runs the function `name` of a module in
//                             // a thread of the geometry pool, under its limits of time and memory, and
//                             // resolves to what it gives; its arguments and result are copied between
//                             // the threads. A ToolRefusal thrown there is thrown here

// The files that hold tools.
export const TOOL_FILES = ['printers.js', 'plate.js', 'settings.js', 'slice.js', 'printing.js', 'configuration.js'];

// Every tool by name, in the order of the list.
export const TOOL_NAMES = [
  'see_printers', 'see_filaments', 'search_settings', 'make_plate', 'see_plate', 'make_upload_address', 'add_parts',
  'change_parts', 'see_faces', 'arrange_plate', 'choose_settings', 'slice_plate', 'see_slice', 'see_print_choices',
  'take_camera_picture', 'start_print', 'see_print', 'answer_printer_warning', 'stop_print', 'stop_following_print',
  'search_filament_catalog', 'see_configuration_history', 'save_filament', 'save_profile', 'import_slicer_files',
  'delete_from_configuration', 'put_back_configuration', 'add_printer_connector', 'change_printers', 'remove_printer',
];

// The tools of the modules, in the list's order; throws when one is missing, twice there or not on
// the list, so that an engine with half its tools never starts.
export function inOrder(modules, names = TOOL_NAMES) {
  const found = new Map();
  for (const tool of modules.flatMap((m) => m.tools)) {
    if (!names.includes(tool.name)) throw new Error(`the tool ${tool.name} is not on the list of tools`);
    if (found.has(tool.name)) throw new Error(`the tool ${tool.name} is there twice`);
    found.set(tool.name, tool);
  }
  const missing = names.filter((name) => !found.has(name));
  if (missing.length) throw new Error(`no module holds the tools ${missing.join(', ')}`);
  return names.map((name) => found.get(name));
}

export async function loadTools() {
  return inOrder(await Promise.all(TOOL_FILES.map((file) => import(`./${file}`))));
}
