// A small stand-in for Orca's classes of settings, written by hand for the tests of
// scripts/make_settings_table.py. Not Orca's code.

#define PRINT_CONFIG_CLASS_DEFINE(CLASS_NAME, SETTINGS) \
    class CLASS_NAME {};

// An object's settings.
PRINT_CONFIG_CLASS_DEFINE(
    PrintObjectConfig,

    ((ConfigOptionFloat,          layer_height))
    ((ConfigOptionBool,           support_on))
    // ((ConfigOptionFloat,       outer_speed))
)

// A region's settings.
PRINT_CONFIG_CLASS_DEFINE(
    PrintRegionConfig,

    ((ConfigOptionInt,                   wall_loops))
    ((ConfigOptionPercent,               infill_density))
    ((ConfigOptionEnum<InfillPattern>,   infill_pattern))
)

// The whole plate's.
PRINT_CONFIG_CLASS_DERIVED_DEFINE(
    PrintConfig,
    (MachineConfig),

    ((ConfigOptionFloat,          variant_speed))
)
