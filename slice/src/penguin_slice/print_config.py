"""The profile choice of a plate configuration, read against the profile catalog, and its
overrides written over the process profile.

A plate configuration names its printer, filament and process by Orca's own profile names
(catalog.py holds the catalog), and the printer type and nozzle by `printer` and its
`nozzle_flow`. A plate configuration with no printer prints with the default set in
profiles/. A printer type and nozzle the catalog does not hold fails closed: no fallback. A
filament or process the catalog does not know, or that does not fit the printer type and
nozzle, is refused. Its overrides are checked against the table of settings
(settings_table.validate_overrides) and replace values of the process profile only.
"""
import json
import math
from pathlib import Path

from .build_plates import WORD_OF_NAME, supported
from .catalog import CATALOG_DIR, Catalog, load_catalog  # noqa: F401 - the catalog, as the service reads it
from .settings_table import OverrideError, per_variant, validate_overrides  # noqa: F401 - the plate's checks
from .slicer import DEFAULT_PROFILES, PROFILE_DIR, SliceProfiles

PKG = Path(__file__).resolve().parent      # the penguin_slice package directory

UNKNOWN_PRINTER_MESSAGE = "The printer '{name}' is not one the slicer knows."
CHOOSE_PROFILES_MESSAGE = "This plate's filament or print settings cannot be used with this printer."
BUILD_PLATE_NOT_TAKEN_MESSAGE = "This printer does not take the build plate chosen."
BUILD_PLATE_NOT_SUPPORTED_MESSAGE = "The filament cannot be printed on the build plate chosen."
BUILD_PLATE_REMEDY = "Choose another build plate and slice again."

SHOWN_CHARS = 120     # a value a caller sent, as a sentence or a detail shows it, at most


def _shown(value, quoted=True):
    """A value a caller sent, for a sentence or a detail: its repr (its text when not
    `quoted`), cut to SHOWN_CHARS with "...", whatever its size or depth."""
    try:
        text = repr(value) if quoted or not isinstance(value, str) else value
    except RecursionError:
        return "a value nested too deeply"
    return text if len(text) <= SHOWN_CHARS else text[:SHOWN_CHARS] + "..."


class ProfileError(ValueError):
    """A printer, filament or process the slice service will not slice with.

    `message` is one sentence for the user; `details` names the choice for the log;
    `error_code` is the error report's code. `remedy`, when set, replaces the code's remedy
    and `no_action` drops its action (service.check_part sets both for a part being added)."""

    def __init__(self, message, details="", error_code="slice.profiles_not_offered"):
        super().__init__(message)
        self.message = message
        self.details = details
        self.error_code = error_code
        self.remedy = None
        self.no_action = False


def _profile_name(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)['name']


def default_names():
    """(printer, filament, process): the names of the three files in profiles/."""
    return tuple(_profile_name(PROFILE_DIR / f'{kind}.json') for kind in ('printer', 'filament', 'process'))


def _build_plate_refused(message, details):
    exc = ProfileError(message, details)
    exc.remedy = BUILD_PLATE_REMEDY
    return exc


def choose_profiles(printer, filament, process, catalog=None, nozzle_flow=None, build_plate=None):
    """The three files for a slice. `printer` None is the default set, whose filament and
    process may be left out (None) or named. Otherwise (`printer`, `nozzle_flow`) is a printer
    type and nozzle of the catalog, `nozzle_flow` None meaning High Flow, but standard for a printer
    with no High Flow nozzle; the filament and process must fit it, and `build_plate` (a word of
    build_plates.py, None meaning Textured PEI) be one the printer takes. Raises ProfileError
    otherwise."""
    if printer is None:
        not_offered = f"filament {_shown(filament)} or process {_shown(process)} is not offered"
        _printer, default_filament, default_process = default_names()
        if filament not in (None, default_filament) or process not in (None, default_process):
            raise ProfileError(CHOOSE_PROFILES_MESSAGE, not_offered + " with the default set")
        return DEFAULT_PROFILES
    catalog = catalog or load_catalog()
    unknown = UNKNOWN_PRINTER_MESSAGE.format(name=_shown(printer, quoted=False))
    if not catalog.has_printer(printer):
        raise ProfileError(unknown, f"printer {_shown(printer)} is not in the catalog",
                           error_code="slice.unknown_printer")
    flow = nozzle_flow or catalog.default_flow(printer)
    if not catalog.has_pair(printer, flow):
        raise ProfileError(unknown, f"printer {_shown(printer)} with nozzle_flow {flow!r} is not in the catalog",
                           error_code="slice.unknown_printer")
    unfit = [f"{kind} {_shown(name)}" for kind, name, held in (
        ("filament", filament, catalog.has_filament(filament)), ("process", process, catalog.has_process(process)))
        if not (held and catalog.fits(name, printer, flow))]
    if unfit:
        raise ProfileError(CHOOSE_PROFILES_MESSAGE, f"{' and '.join(unfit)} not offered for printer "
                                                    f"{_shown(printer)} with nozzle_flow {flow!r}")
    if build_plate is not None and build_plate not in (catalog.build_plates(printer) or ()):
        raise _build_plate_refused(BUILD_PLATE_NOT_TAKEN_MESSAGE,
                                   f"build plate {build_plate!r} is not taken by printer {_shown(printer)}")
    return SliceProfiles(catalog.profile_path('printer', printer, flow, build_plate),
                         catalog.profile_path('filament', filament), catalog.profile_path('process', process))


def build_plate_of(printer):
    """The word of the build plate a printer profile (a dict) is written for; None for a printer
    whose profiles make no difference between build plates."""
    if not load_catalog().build_plates(printer.get('name')):
        return None
    name = printer.get('curr_bed_type')
    return WORD_OF_NAME.get(name) if isinstance(name, str) else None


def check_build_plate(profiles, filament_overrides):
    """Refuse a filament that, with the plate's checked `filament_overrides`, does not support the
    build plate the printer profile is written for, as Orca would after starting ("Plate 1: Cool
    Plate does not support filament 1"). Raises ProfileError."""
    word = build_plate_of(_profile(profiles.printer))
    filament = {**_profile(profiles.filament), **filament_overrides}
    if word is not None and not supported(filament, word):
        raise _build_plate_refused(BUILD_PLATE_NOT_SUPPORTED_MESSAGE,
                                   f"filament {_shown(filament.get('name'))} does not support build plate {word!r}")


def printer_profile(profiles):
    """The chosen printer's flattened profile, for plate.plate_from_printer."""
    with open(profiles.printer, encoding='utf-8') as fh:
        return json.load(fh)


# The printer profile's nozzle_volume_type[0] -> the summary's nozzle_flow
# (contracts/sliced-file.md, "What the plate needs"); any other value is null.
NOZZLE_FLOWS = {'Standard': 'standard', 'High Flow': 'high_flow'}


def _first(path, key):
    """`key`'s first item in the profile at `path`, or None: a file that does not read, a key
    missing, or a value that is not a non-empty list."""
    try:
        with open(path, encoding='utf-8') as fh:
            profile = json.load(fh)
    except (OSError, ValueError):
        return None
    value = profile.get(key) if isinstance(profile, dict) else None
    return value[0] if isinstance(value, list) and value else None


def _diameter(value):
    """A positive finite number, from a number or a text that is wholly one, else None."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        number = float(value)
    except ValueError:
        return None
    return number if math.isfinite(number) and number > 0 else None


#: Where a filament profile's name turns to the printer it is for: "Generic PETG @BBL H2S 0.4
#: nozzle" is "Generic PETG" in the summary's `filament_profile` and in the contract's table of
#: filament profile names (contracts/sliced-file.md, "Filament profile names").
PROFILE_PRINTER_PART = ' @'


def _profile(path):
    try:
        with open(path, encoding='utf-8') as fh:
            profile = json.load(fh)
    except (OSError, ValueError):
        return {}
    return profile if isinstance(profile, dict) else {}


def short_profile_name(name):
    """A filament profile's name without the printer it is for; None for anything but a
    non-empty text."""
    if not isinstance(name, str):
        return None
    return name.split(PROFILE_PRINTER_PART, 1)[0].strip() or None


def _profile_id(value):
    return value if isinstance(value, str) and value.strip() else None


def filament_profile_names(directory=CATALOG_DIR):
    """Each filament profile id of the catalog (Orca's `filament_id`, the id a printer reports
    for a spool) with its profile's short name, sorted by id, from the catalog's files of its
    catalog filaments for Bambu Lab printers (each a shared part and each profile's own
    settings), the only ones that report an id. Raises ValueError
    when one id has two names."""
    names = {}
    for path in sorted((Path(directory) / 'filament').glob('*.json')):
        data = _profile(path)
        for profile in data.get('profiles', {}).values():
            profile = {**data.get('shared', {}), **profile.get('settings', {})}
            key, name = _profile_id(profile.get('filament_id')), short_profile_name(profile.get('name'))
            if key is None or name is None:
                continue
            if names.setdefault(key, name) != name:
                raise ValueError(f'filament id {key} names both {names[key]!r} and {name!r}')
    return dict(sorted(names.items()))


def _text(value):
    return value if isinstance(value, str) and value.strip() else None


def plate_needs(profiles):
    """What the plate needs of the printer, for the sliced file's summary: the filament
    profile's material (the catalog's word where the profile's own is the printer's, as FLEX is
    a Prusa's for TPU), id and short name, and the printer profile's nozzle diameter, flow
    and printer type (Orca's `printer_model`), each as the profile's own value gives it. Each
    is None when missing or unreadable, never a failure: the sliced file is still good. Also
    `build_plate`, the build plate's word, left out for a printer that has no such choice."""
    filament, printer = _profile(profiles.filament), _profile(profiles.printer)
    build_plate = build_plate_of(printer)
    material = (load_catalog().filament_material(filament.get('name'))
                or _first(profiles.filament, 'filament_type'))
    flow = _first(profiles.printer, 'nozzle_volume_type')
    return {'material': material if isinstance(material, str) and material else None,
            'nozzle_diameter_mm': _diameter(_first(profiles.printer, 'nozzle_diameter')),
            'nozzle_flow': NOZZLE_FLOWS.get(flow) if isinstance(flow, str) else None,
            'printer_model': _text(printer.get('printer_model')),
            **({'build_plate': build_plate} if build_plate else {}),
            'filament_id': _profile_id(filament.get('filament_id')),
            'filament_profile': short_profile_name(filament.get('name'))}


def supports_on(profiles, overrides):
    """Whether the plate is sliced with supports: `enable_support` of the overrides when they
    set it, else the chosen process profile's own value."""
    if 'enable_support' in overrides:
        return overrides['enable_support'] == '1'
    with open(profiles.process, encoding='utf-8') as fh:
        return str(json.load(fh).get('enable_support', '0')) == '1'


# Orca's own value of each setting a raft's height is worked out from, for a process profile
# that leaves it out.
RAFT_DEFAULTS = {'raft_layers': 0, 'raft_contact_distance': 0.1, 'support_top_z_distance': 0.2,
                 'initial_layer_print_height': 0.2, 'layer_height': 0.2}
RAFT_LAYER_OF_NOZZLE = 0.75     # a raft layer is at least this share of the nozzle's diameter tall


def raft_lift_mm(profiles, overrides, printer):
    """How far a raft lifts each instance off the plate, in mm; 0 when the plate has no raft.
    As the pinned Orca builds it, seen in its G-code on 0.2, 0.4, 0.6 and 0.8 mm nozzles: the
    raft's first layer as tall as the print's first layer, each other layer the layer height or
    RAFT_LAYER_OF_NOZZLE of the nozzle's diameter, whichever is more, then the gap under the
    instance, which is 0 when the supports' top gap is 0 (slice/README-details.md, "Rafts")."""
    with open(profiles.process, encoding='utf-8') as fh:
        values = {**RAFT_DEFAULTS, **json.load(fh), **overrides}
    layers, gap, top_gap, first, layer = (float(values[name]) for name in RAFT_DEFAULTS)
    if layers < 1:
        return 0.0
    nozzle = float(printer['nozzle_diameter'][0])
    return first + (layers - 1) * max(layer, RAFT_LAYER_OF_NOZZLE * nozzle) + (gap if top_gap > 0 else 0.0)


def write_process_with_overrides(process_path, overrides, out_path):
    """The process profile with `overrides` (checked by validate_overrides) written over it,
    to `out_path`. A setting Orca keeps for each extruder variant takes the one value for
    every variant the profile lists."""
    with open(process_path, encoding='utf-8') as fh:
        process = json.load(fh)
    variants = max(1, len(process.get('print_extruder_variant') or []))
    for name, value in overrides.items():
        process[name] = [value] * variants if per_variant(name) else value
    out_path = Path(out_path)
    out_path.write_text(json.dumps(process, indent=4, ensure_ascii=False, sort_keys=True) + '\n', encoding='utf-8')
    return out_path
