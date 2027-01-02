"""The area of its plate an Orca printer profile says the printer keeps clear. Standard library
only, since the catalog reads it where no geometry is installed."""


def keep_clear_area(printer):
    """The corners of the area of the plate Orca keeps clear on a printer, from its profile's
    `bed_exclude_area` (["0x0", "18x0", ...]), each number whole where it is, or None: a profile
    with no such area leaves it empty or names one point."""
    area = [[int(v) if v.is_integer() else v for v in map(float, corner.lower().split('x'))]
            for corner in printer.get('bed_exclude_area') or []]
    return area if len(area) >= 3 else None
