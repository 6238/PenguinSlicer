// A small stand-in for Orca's pages of process settings, written by hand for the tests of
// scripts/make_settings_table.py. Not Orca's code.

void TabPrint::build()
{
    auto page = add_options_page(L("Quality"), "custom-gcode_quality");
        auto optgroup = page->new_optgroup(L("Layer height"), L"param_layer_height");
        optgroup->append_single_option_line("layer_height", "quality_settings_layer_height");
        optgroup = page->new_optgroup(L("Line width"), L"param_line_width");
        optgroup->append_single_option_line("first_line_width");
        optgroup = page->new_optgroup(L("Ironing"), L"param_ironing");
        // optgroup->append_single_option_line("ironing_inset");

    page = add_options_page(L("Strength"), "custom-gcode_strength");
        optgroup = page->new_optgroup(L("Walls"), L"param_wall");
        optgroup->append_single_option_line("wall_loops", "strength_settings_walls#wall-loops");
        optgroup->append_single_option_line("wall_order");
        optgroup = page->new_optgroup(L("Infill"), L"param_infill");
        optgroup->append_single_option_line("infill_pattern");
        optgroup->append_single_option_line("infill_density");
        optgroup->append_single_option_line("template_text");
        optgroup->append_single_option_line("solid_pattern");

    page = add_options_page(L("Speed"), "custom-gcode_speed");
        optgroup = page->new_optgroup(L("Other layers speed"), L"param_speed", 15);
        Line line = { L("Walls"), L("Speeds of the walls") };
        line.append_option(optgroup->get_option("outer_speed"));
        line.append_option(optgroup->get_option("variant_speed"));
        optgroup->append_line(line);

    page = add_options_page(L("Support"), "custom-gcode_support");
        optgroup = page->new_optgroup(L("Support"), L"param_support");
        optgroup->append_single_option_line("support_on", "support_settings_support");

    page = add_options_page(L("Others"), "custom-gcode_other");
        optgroup = page->new_optgroup(L("End G-code"), L"param_gcode", 0);
        Option option = optgroup->get_option("end_gcode");
        option.opt.full_width = true;
        optgroup->append_single_option_line(option);
}

void TabPrint::reload_config()
{
}

void TabFilament::add_filament_overrides_page()
{
    PageShp page = add_options_page(L("Setting Overrides"), "custom-gcode_setting_override");

    ConfigOptionsGroupShp retraction_optgroup = page->new_optgroup(L("Retraction"), L"param_retraction");
    auto append_retraction_option = [this, retraction_optgroup](const std::string& opt_key, int opt_index)
    {
        Line line {"",""};
        line = retraction_optgroup->create_single_option_line(retraction_optgroup->get_option(opt_key, opt_index));
        retraction_optgroup->append_line(line);
    };

    for (const std::string opt_key : {  "filament_retraction_length",
                                        "filament_wipe"
                                        // "filament_seam_gap"
                                     })
        append_retraction_option(opt_key, extruder_idx);

    ConfigOptionsGroupShp ironing_optgroup = page->new_optgroup(L("Ironing"), L"param_ironing");
    for (const std::string opt_key : {  "filament_ironing_flow"
                                     })
        append_ironing_option(opt_key, extruder_idx);
}

void TabFilament::update_filament_overrides_page(const DynamicPrintConfig* printers_config)
{
    std::vector<std::string> opt_keys = {   "filament_retraction_length",
                                            "not_a_line_of_a_page"
                                        };
}

void TabFilament::build()
{
    m_presets = &m_preset_bundle->filaments;

    auto page = add_options_page(L("Filament"), "custom-gcode_filament");
        auto optgroup = page->new_optgroup(L("Basic information"), L"param_information");
        optgroup->append_single_option_line("filament_type", "material_basic_information#type");
        optgroup->append_single_option_line("filament_diameter", "material_basic_information#diameter");
        Line line = { L("Recommended nozzle temperature"), L("Recommended nozzle temperature range") };
        line.append_option(optgroup->get_option("nozzle_temp_range_low"));
        optgroup->append_line(line);
        optgroup = page->new_optgroup(L("Flow ratio"), L"param_flow_ratio");
        optgroup->append_single_option_line("flow_ratio", "material_flow_ratio#flow-ratio", 0);
        optgroup = page->new_optgroup(L("Temperature"), L"param_temperature");
        optgroup->append_single_option_line("bed_temperature");
        line = { L("Nozzle"), L("Nozzle temperature when printing") };
        line.append_option(optgroup->get_option("nozzle_temp", 0));
        optgroup->append_line(line);

    page = add_options_page(L("Cooling"), "custom-gcode_cooling_fan");
        optgroup = page->new_optgroup(L("Part cooling fan"), L"param_cooling_part_fan");
        optgroup->append_single_option_line("fan_on", "material_cooling#keep-fan-always-on");
        optgroup->append_single_option_line("fan_threshold");
        //BBS
        add_filament_overrides_page();

    page = add_options_page(L("Advanced"), "custom-gcode_advanced");
        optgroup = page->new_optgroup(L("Filament start G-code"), L"param_gcode", 0);
        option = optgroup->get_option("fil_start_gcode");
        optgroup->append_single_option_line(option);

    page = add_options_page(L("Multimaterial"), "custom-gcode_multi_material");
        optgroup = page->new_optgroup(L("Multi Filament"));
        // optgroup->append_single_option_line("flush_temp", "", 0);
}

void TabFilament::reload_config()
{
}
