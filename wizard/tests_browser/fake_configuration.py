"""An Onshape group's configuration as the browser suite's fake front server keeps it (unit 3A, for
the screens of stage 3): the merge of the built-in default with the differences, and the
differences kept with their revision, saves, repeats, another user's save first and the history.
The twin of the Node fake's tests/fakes/configuration-merge.js and configuration-kept.js, whose
comments say each rule; tests/python/test_fake_front_server_stage3.py plays the same steps
(tests/fakes/stage3-scenario.json) on this one, and holds the merge to the contract's examples."""
import copy
import json
import re
from datetime import datetime, timedelta, timezone

MAPS = ("overrides", "filament_overrides")
DISPLAY_SUFFIX = " (PenguinSlicer)"
SAVE_ID = re.compile(r"[a-z0-9]{20}")
START = datetime(2026, 12, 16, 22, 40, tzinfo=timezone.utc)


def _folded(name):
    """As the Node fake folds a name: upper case, then lower case."""
    return str(name).upper().lower()


def _entry_profile(source):
    item = copy.deepcopy(source)
    for key in MAPS:
        item.setdefault(key, {})
    item["_holds"], item["_own"] = False, False
    return item


def _entry_filament(source, holds, own):
    item = {k: copy.deepcopy(v) for k, v in source.items() if k != "profiles"}
    item["profiles"] = [_entry_profile(p) for p in source["profiles"]]
    item["_holds"], item["_own"] = holds, own
    return item


def _put(values, name, value):
    values = dict(values)
    if value is None:
        values.pop(name, None)
    elif isinstance(value, dict):
        flows = dict(values[name]) if isinstance(values.get(name), dict) else {}
        for flow, v in value.items():
            if v is None:
                flows.pop(flow, None)
            else:
                flows[flow] = v
        if flows:
            values[name] = flows
        else:
            values.pop(name, None)
    else:
        values[name] = value
    return values


def _uses(change):
    return any(k != "id" for k in change)


def _changed_profile(profile, change):
    if not change or not _uses(change):
        return profile
    profile["_holds"] = True
    for key in ("name", "purpose", "layers"):
        if key in change:
            profile[key] = change[key]
    profile["_own"] = "name" in change
    for key in MAPS:
        for name, value in (change.get(key) or {}).items():
            profile[key] = _put(profile[key], name, value)
    return profile


def _filament(source, change, dropped_profiles, dropped=False):
    item = _entry_filament(source, bool(change and _uses(change)), bool(change and "name" in change))
    if dropped:
        item["no_longer_offered"] = True
    if not change:
        return item
    if "name" in change:
        item["name"] = change["name"]
    pc = change.get("profiles") or {}
    removed = set(pc.get("removed") or ())
    changed = {p["id"]: p for p in pc.get("changed") or ()}
    profiles = [_changed_profile(p, changed.get(p["id"])) for p in item["profiles"] if p["id"] not in removed]
    for pid, profile in dropped_profiles.get(source["id"], {}).items():
        if pid not in removed and pid in changed:
            back = _changed_profile(_entry_profile(profile), changed[pid])
            back["no_longer_offered"] = True
            profiles.append(back)
    for profile in pc.get("added") or ():
        added = _entry_profile(profile)
        added["_holds"], added["_own"] = True, True
        profiles.append(added)
    if not profiles:
        for profile in dropped_profiles.get(source["id"], {}).values():
            back = _entry_profile(profile)
            back["no_longer_offered"] = True
            profiles.append(back)
    item["profiles"] = profiles
    return item


def _settle(items):
    by_name = {}
    for item in items:
        by_name.setdefault(item["name"], []).append(item)
    kept = []
    for item in items:
        holding = [o for o in by_name[item["name"]] if o["_holds"]]
        if holding and not item["_holds"]:
            continue
        if len(holding) > 1 and item["_holds"] and not item["_own"]:
            item["display_suffix"] = DISPLAY_SUFFIX
        kept.append(item)
    return kept


def _shown(item):
    return {k: v for k, v in item.items() if not k.startswith("_")}


def merged(default, differences):
    """The merged configuration of the built-in default and an Onshape group's differences."""
    d = differences or {}
    wanted = d.get("filaments") or {}
    removed = set(wanted.get("removed") or ())
    changed = {c["id"]: c for c in wanted.get("changed") or ()}
    dropped_filaments = {x["id"]: x for x in default.get("dropped") or () if "id" in x}
    dropped_profiles = {}
    for x in default.get("dropped") or ():
        if "profile" in x:
            dropped_profiles.setdefault(x["filament"], {})[x["profile"]["id"]] = x["profile"]
    filaments = [_filament(s, changed.get(s["id"]), dropped_profiles) for s in default["filaments"] if s["id"] not in removed]
    for fid, source in dropped_filaments.items():
        change = changed.get(fid)
        if fid not in removed and change and _uses(change):
            filaments.append(_filament(source, change, dropped_profiles, dropped=True))
    for source in wanted.get("added") or ():
        filaments.append(_entry_filament(source, True, True))
    if not filaments:
        left = [s for fid, s in dropped_filaments.items() if fid not in removed] or list(dropped_filaments.values())
        filaments = [_filament(s, None, dropped_profiles, dropped=True) for s in left]
    filaments = _settle(filaments)
    for item in filaments:
        item["profiles"] = [_shown(p) for p in _settle(item["profiles"])]
    filaments.sort(key=lambda f: (_folded(f["name"]), f["id"]))
    return {"format": 2, "upload_units": d.get("upload_units", default["upload_units"]),
            "download_printers": copy.deepcopy(d.get("download_printers") or []),
            "filaments": [_shown(f) for f in filaments]}


def _iso(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


class KeptConfiguration:
    """The Node fake's KeptConfiguration (tests/fakes/configuration-kept.js), method for method."""

    def __init__(self, default, group, name, user, differences=None):
        self.default, self.group, self.name, self.user = default, group, name, user
        self.writes = 0
        self.revision = None
        self.differences = None
        self.entries = []          # heads, oldest first
        self.documents = {}        # entry: differences
        self.saves = {}            # save id: the revision it wrote
        if differences:
            self.write(differences, save="k0start0000000000000", by="Sam Rivera", lines=[])

    def next_at(self):
        self.writes += 1
        return _iso(START + timedelta(minutes=self.writes))

    def write(self, differences, save, by, lines, at=None, put_back=None, from_file=None):
        at = at or self.next_at()
        kept = {**copy.deepcopy(differences), "saved": {"save": save, "by": {"name": by}, "at": at}}
        self.revision = f"r{len(self.saves) + 1}"
        self.differences = kept
        self.saves[save] = self.revision
        self.documents[save] = kept
        head = {"entry": save, "at": at, "by": {"name": by}, "kind": "save", "put_back": put_back,
                "has_document": True, "lines": lines}
        if from_file:
            head["from_file"] = from_file
        self.entries.append(head)
        return self.revision

    def answer(self):
        return {"configuration": merged(self.default, self.differences),
                "differences": copy.deepcopy(self.differences),
                "default_version": self.default["default_version"], "name": self.name,
                "revision": self.revision, "unusable": None}

    def save(self, body):
        if not isinstance(body, dict) or not SAVE_ID.fullmatch(str(body.get("save") or "")) \
                or not isinstance(body.get("differences"), dict):
            return 400, {"code": "front.bad_request"}
        if body["save"] in self.saves:
            revision = self.saves[body["save"]]
            answer = {"revision": revision, "name": self.name}
            if revision != self.revision:
                answer["repeated"] = True
            return 200, answer
        if body.get("based_on") != self.revision:
            return 409, {"code": "front.configuration_changed"}
        at = self.next_at()
        lines = self.lines_of(body)
        from_file = {"group": body["from_file"].get("group"), "entry": body["from_file"].get("entry")} \
            if body.get("from_file") else None
        revision = self.write(body["differences"], save=body["save"], by=self.user, lines=lines, at=at,
                              put_back=body.get("put_back"), from_file=from_file)
        return 200, {"revision": revision, "name": self.name}

    def lines_of(self, body):
        if body.get("put_back"):
            head = next((e for e in self.entries if e["entry"] == body["put_back"]), None)
            # as the front server writes it: the Onshape group's name, and the entry's time as `value`
            line = {"what": "put_back", "how": "changed", "name": self.name}
            if head:
                line["value"] = head["at"]
            return [line]
        if body.get("from_file"):
            f = body["from_file"]
            if f.get("group") == self.group:
                return [{"what": "put_back_file", "how": "changed", "name": self.name, "file_name": f.get("file_name")}]
            return [{"what": "replaced_from_file", "how": "changed", "name": self.name, "value": f.get("group_name"),
                     "file_name": f.get("file_name")}]
        return [{"what": "section", "how": "changed", "name": "Filaments"}]

    def save_first(self, differences, by="Sam Rivera", at=None, save=None, lines=None):
        save = save or f"other{len(self.saves) + 1:015d}"
        lines = lines if lines is not None else [{"what": "section", "how": "changed", "name": "Filaments"}]
        return self.write(differences, save=save, by=by, lines=lines, at=at or self.next_at())

    def add_entry(self, head, differences=None):
        self.entries.append({"put_back": None, "has_document": bool(differences), **head})
        self.entries.sort(key=lambda e: e["at"])
        if differences:
            self.documents[head["entry"]] = copy.deepcopy(differences)

    def history(self):
        return {"entries": list(reversed(self.entries))}

    def entry(self, entry_id):
        if not SAVE_ID.fullmatch(entry_id):
            return 400, {"code": "front.bad_request"}
        if entry_id not in self.documents:
            return 404, {"code": "front.configuration_save_unknown"}
        return 200, {"entry": entry_id, "differences": copy.deepcopy(self.documents[entry_id])}

    def file(self, entry_id):
        if not SAVE_ID.fullmatch(entry_id):
            return 400, {"code": "front.bad_request"}, {}
        at = next((i for i, e in enumerate(self.entries) if e["entry"] == entry_id), None)
        if at is None:
            return 404, {"code": "front.configuration_save_unknown"}, {}
        head = self.entries[at]
        save = next((e for e in reversed(self.entries[:at + 1]) if e["entry"] in self.documents), None)
        if len(head["at"]) == 10:
            day = head["at"]
        else:
            day = (datetime.strptime(head["at"], "%Y-%m-%dT%H:%M:%SZ") - timedelta(hours=8)).strftime("%Y-%m-%d")
        body = {"kind": "penguinslicer_configuration", "format": 1, "group": self.group, "group_name": self.name,
                "entry": entry_id, "at": head["at"], "by": head["by"],
                "default_version": self.default["default_version"],
                "differences": copy.deepcopy(self.documents[save["entry"]]) if save else {"format": 2}}
        return 200, body, {"Content-Disposition": f'attachment; filename="penguinslicer-{self.group}-{day}.json"'}


def parsed(body):
    try:
        return json.loads(body or b"null")
    except ValueError:
        return None
