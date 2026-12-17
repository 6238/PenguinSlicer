// A small stand-in for Orca's option definitions, written by hand for the tests of
// scripts/make_settings_table.py in the form Orca's own file takes. Not Orca's code.

static t_config_enum_values s_keys_map_Pattern {
    { "lines", ptLines },
    { "grid", ptGrid },
    { "hidden", ptHidden },
    { "honeycomb", ptHoneycomb }
};
CONFIG_OPTION_ENUM_DEFINE_STATIC_MAPS(Pattern)

static t_config_enum_values s_keys_map_WallOrder = {
    { "inner_outer", woInnerOuter },
    { "outer_inner", int(WallOrder::woOuterInner) },
};
CONFIG_OPTION_ENUM_DEFINE_STATIC_MAPS(WallOrder)

static t_config_enum_values s_keys_map_FanThreshold {
    { "0%", Fan_threshold_none },
    { "50%", Fan_threshold_half },
    { "bridge", Fan_threshold_bridge }
};
CONFIG_OPTION_ENUM_DEFINE_STATIC_MAPS(FanThreshold)

const std::vector<std::string> filament_extruder_override_keys = {
    // floats
    "filament_retraction_length",
    // bools
    "filament_wipe"
};

void PrintConfigDef::init_fff_params()
{
    ConfigOptionDef* def;
    const int max_speed = 1000;
    const int max_temp = 1500;

    def = this->add("layer_height", coFloat);
    def->label = L("Layer height");
    def->category = L("Quality");
    def->tooltip = L("How tall each layer is. "
                     "Smaller is finer.");
    def->sidetext = L("mm");	// millimetres
    def->min = 0;
    def->set_default_value(new ConfigOptionFloat(0.2));

    def = this->add("wall_loops", coInt);
    def->label = L("Wall loops");
    def->tooltip = L("Number of walls.");
    def->min = 0;
    def->max = 1000;
    def->set_default_value(new ConfigOptionInt(2));

    def = this->add("infill_density", coPercent);
    def->label = L("Infill density");
    // xgettext:no-c-format
    def->tooltip = L("Density of the \"sparse\" infill, 100% is solid.");
    def->sidetext = "%";
    def->min = 0;
    def->max = 100;
    def->set_default_value(new ConfigOptionPercent(15));

    def = this->add("first_line_width", coFloatOrPercent);
    def->label = L("First layer");
    def->tooltip = L("Line width of the first layer. If expressed as a %, it will be computed over the nozzle diameter.");
    def->sidetext = L("mm or %");
    def->min = 0;
    def->max_literal = 10;
    def->set_default_value(new ConfigOptionFloatOrPercent(0., false));

    auto def_pattern = def = this->add("infill_pattern", coEnum);
    def->label = L("Infill pattern");
    def->tooltip = L("Line pattern of the infill.");
    def->enum_keys_map = &ConfigOptionEnum<Pattern>::get_enum_values();
    def->enum_values.push_back("lines");
    def->enum_values.push_back("grid");
    def->enum_values.emplace_back("honeycomb");
    def->enum_labels.push_back(L("Lines"));
    def->enum_labels.push_back(L("Grid"));
    def->enum_labels.emplace_back(L("Honeycomb"));
    def->set_default_value(new ConfigOptionEnum<Pattern>(Pattern::ptGrid));

    def = this->add("solid_pattern", coEnum);
    def->label = L("Solid pattern");
    def->tooltip = def_pattern->tooltip;
    def->enum_keys_map = &ConfigOptionEnum<Pattern>::get_enum_values();
    def->enum_values = def_pattern->enum_values;
    def->enum_labels = def_pattern->enum_labels;
    def->set_default_value(new ConfigOptionEnum<Pattern>(ptLines));

    def = this->add("wall_order", coEnum);
    def->label = L("Wall order");
    def->tooltip = L("Which wall comes first.");
    def->enum_values = {"inner_outer", "outer_inner"};
    def->enum_labels = {L("Inner, then outer"), L("Outer, then inner")};
    def->set_default_value(new ConfigOptionEnum<WallOrder>(woInnerOuter));

    def = this->add("support_on", coBool);
    def->label = L("Enable support");
    def->tooltip = L("Enable support generation.");
    def->set_default_value(new ConfigOptionBool(false));

    def = this->add("outer_speed", coFloat);
    def->full_label = L("Outer wall speed");
    def->label = L("Outer wall");
    def->tooltip = L("Speed of the outer wall.");
    def->sidetext = L("mm/s");
    def->min = -max_speed;
    def->max = max_speed;
    def->set_default_value(new ConfigOptionFloat(60));

    def = this->add("template_text", coString);
    def->label = L("Rotation template");
    def->set_default_value(new ConfigOptionString(""));

    def = this->add("ironing_inset", coFloat);
    def->label = L("Ironing inset");
    def->tooltip = L("Distance from the edges.");
    def->set_default_value(new ConfigOptionFloat(0));

    def = this->add("end_gcode", coString);
    def->label = L("End G-code");
    def->tooltip = L("G-code at the end.");
    def->set_default_value(new ConfigOptionString("M400"));

    def = this->add("extruder_slots", coInts);
    def->label = L("Extruder slots");
    def->set_default_value(new ConfigOptionInts{ 1 });

    def = this->add_nullable("variant_speed", coFloats);
    def->label = L("Variant speed");
    def->tooltip = L("One speed for each extruder variant.");
    def->sidetext = L("mm/s");
    def->min = 0;
    def->set_default_value(new ConfigOptionFloatsNullable{ 30 });

    for (const char *opt_key : { "loop_a", "loop_b" }) {
        def = this->add(opt_key, coFloat);
        def->label = L("Made in a loop");
    }

    def = this->add("bed_temperature", coInts);
    def->label = L("Bed temperature");
    def->max = bed_limit(); // not read, and not needed: not offered
    def->set_default_value(new ConfigOptionInts{ 60 });

    def = this->add("filament_type", coStrings);
    def->label = L("Type");
    def->tooltip = L("The material type of filament.");
    def->set_default_value(new ConfigOptionStrings { "PLA" });

    def = this->add("filament_diameter", coFloats);
    def->label = L("Diameter");
    def->tooltip = L("Filament diameter is used to calculate extrusion.");
    def->sidetext = L("mm");
    def->min = 0;
    def->set_default_value(new ConfigOptionFloats { 1.75 });

    def = this->add("flow_ratio", coFloats);
    def->label = L("Flow ratio");
    def->tooltip = L("The flow of this filament.");
    def->min = 0;
    def->max = 2;
    def->nullable = true;
    def->set_default_value(new ConfigOptionFloatsNullable { 1. });

    def = this->add("nozzle_temp", coInts);
    def->label = L("Other layers");
    def->full_label = L("Nozzle temperature");
    def->tooltip = L("Nozzle temperature for layers after the initial one.");
    def->sidetext = L(u8"℃" /* °C */);
    def->min = 0;
    def->max = max_temp;
    def->set_default_value(new ConfigOptionInts { 200 });

    def = this->add("fan_on", coBools);
    def->label = L("Keep fan always on");
    def->tooltip = L("The fan never stops.");
    def->set_default_value(new ConfigOptionBools { false });

    def = this->add("fan_threshold", coEnums);
    def->label = L("Overhang cooling activation threshold");
    def->tooltip = L("When the fan starts for overhangs.");
    def->enum_keys_map = &ConfigOptionEnum<FanThreshold>::get_enum_values();
    def->enum_values.emplace_back("0%");
    def->enum_values.emplace_back("50%");
    def->enum_values.emplace_back("bridge");
    def->enum_labels.emplace_back(L("0%"));
    def->enum_labels.emplace_back(L("50%"));
    def->enum_labels.emplace_back(L("Bridge"));
    def->set_default_value(new ConfigOptionEnumsGeneric{ (int)Fan_threshold_half });

    def = this->add("fil_start_gcode", coStrings);
    def->label = L("Start G-code");
    def->set_default_value(new ConfigOptionStrings { " ; filament start gcode\n" });

    def = this->add("retraction_length", coFloats);
    def->label = L("Length");
    def->full_label = L("Retraction length");
    def->tooltip = L("How far the filament is pulled back.");
    def->sidetext = L("mm");
    def->min = 0;
    def->set_default_value(new ConfigOptionFloats { 0.8 });

    def = this->add("wipe", coBools);
    def->label = L("Wipe while retracting");
    def->tooltip = L("Move the nozzle along the last path when retracting.");
    def->set_default_value(new ConfigOptionBools { false });

    def = this->add("filament_ironing_flow", coPercents);
    def->label = L("Ironing flow");
    def->tooltip = L("The flow of ironing for this filament.");
    def->sidetext = "%";
    def->min = 0;
    def->max = 100;
    def->nullable = true;
    def->set_default_value(new ConfigOptionPercentsNullable{ ConfigOptionPercentsNullable::nil_value() });

    def = this->add("flush_temp", coInts);
    def->label = L("Flush temperature");
    def->nullable = true;
    def->set_default_value(new ConfigOptionIntsNullable{0});

    def = this->add("nozzle_temp_range_low", coInts);
    def->label = L("Min");
    def->set_default_value(new ConfigOptionInts { 190 });

    // Declare retract values for filament profile, overriding the printer's extruder profile.
    for (auto& opt_key : filament_extruder_override_keys) {
        const std::string filament_prefix = "filament_";
        std::string extruder_raw_key = opt_key.substr(opt_key.find(filament_prefix) + filament_prefix.length());
        auto it_opt = options.find(extruder_raw_key);
        def = this->add_nullable(opt_key, it_opt->second.type);
        def->label 		= it_opt->second.label;
    }
}

std::set<std::string> print_options_with_variant = {
    //"outer_speed",
    "variant_speed",
    "extruder_slots"
};

std::set<std::string> filament_options_with_variant = {
    "flow_ratio",
    //"nozzle_temp",
    "filament_retraction_length",
    "filament_wipe"
};
