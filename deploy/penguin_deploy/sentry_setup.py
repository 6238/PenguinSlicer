"""`sentry-setup` and the key commands: PenguinSlicer's Sentry project brought to what the design
asks, through Sentry's interface (the Sentry design's details, "What the owner hears").

`sentry-setup` creates what is absent and corrects what differs, and changes nothing else:

  * the project `penguinslicer`, platform `python`, created with `default_rules` false (the one
    alert is the workflow below), `scrubIPAddresses` true, spike protection on;
  * a client key, made when the project has no active one, and one more with `--new-key` (the
    DSN's rotation: `setup` writes the newest, a deploy of both services follows, then
    `sentry-revoke-key` revokes the old one);
  * the workflow `penguinslicer: mail on a new issue`: on a new issue, a regression or an issue
    reappearing, at once (frequency 0), mailing the organisation's one member, linked to the
    project's own issue stream.

It prints one line per item, `found`, `created`, `changed (...)`, `not made (...)` or
`refused (...)`, and exits 1 naming every refusal. It refuses to go on when the organisation
has more than one member. It creates, changes or deletes nothing whose slug or name does not
begin `penguinslicer` (`config.guard_sentry_slug`): the statbotics mirror's projects, workflow
and monitors, the organisation's settings and members are read at most. It creates no monitor.

`sentry-key-disable` and `sentry-key-enable` mark the project's client keys inactive and active
again (the way to stop sending at once, the plan's "The off state"); `sentry-revoke-key`
revokes one key that is not the one stored at Railway. Each refuses a key of another project.
"""

from . import config
from .sentry import detail, key_dsn, newest_active_key

WORKFLOW_NAME = "penguinslicer: mail on a new issue"
WORKFLOW_TRIGGERS = ("first_seen_event", "regression_event", "reappeared_event")
KEY_NAME = "penguinslicer"


class SentrySetup:
    """`learn(value)` is given each key's DSN, public and secret part as they are read, so the
    printing that follows replaces them (`sentry.Redactor.add`)."""

    def __init__(self, api, sentry_settings, say, learn=lambda value: None):
        self.api = api
        self.org = sentry_settings.org
        self.slug = config.guard_sentry_slug(sentry_settings.project)
        self.say = say
        self.learn = learn
        self.refused = []

    def _item(self, name, outcome):
        self.say(f"{name}: {outcome}")

    def _refuse(self, name, why):
        self.refused.append(name)
        self._item(name, f"refused ({why})")

    def _read(self, name, path):
        status, body = self.api.call("GET", path)
        if status != 200:
            self._refuse(name, detail(status, body))
            return None
        return body

    def _write(self, name, method, path, body=None, guard=None):
        """A change of an item of PenguinSlicer's: its answer, or None after naming the
        refusal."""
        config.guard_sentry_slug(guard)
        status, answer = self.api.call(method, path, body)
        if status not in (200, 201, 202, 204):
            self._refuse(name, detail(status, answer))
            return None
        return answer if isinstance(answer, (dict, list)) else {}

    def run(self, *, new_key=False):
        """The items, in order; the names refused."""
        org = self._read("organisation", f"organizations/{self.org}/")
        if org is None:
            return self.refused
        members = self._read("organisation", f"organizations/{self.org}/members/")
        if members is None:
            return self.refused
        if len(members) != 1:
            self._refuse("organisation", f"it has {len(members)} members, expected one: the "
                                         "mail goes to the owner alone")
            return self.refused
        teams = org.get("teams") or []
        if len(teams) != 1:
            self._refuse("organisation", f"it has {len(teams)} teams, expected one")
            return self.refused
        project = self._project(teams[0]["slug"])
        if project is None:
            for item in (f"key {self.slug}", f"workflow {WORKFLOW_NAME}"):
                self._item(item, f"not made (no project {self.slug})")
            return self.refused
        self._spike_protection(project)
        self._key(new_key)
        self._workflow(project, members[0]["user"]["id"])
        return self.refused

    def _project(self, team):
        name = f"project {self.slug}"
        path = f"projects/{self.org}/{self.slug}/"
        status, project = self.api.call("GET", path)
        created = status == 404
        if created:
            if self._write(name, "POST", f"teams/{self.org}/{team}/projects/",
                           {"name": self.slug, "slug": self.slug, "platform": "python",
                            "default_rules": False}, guard=self.slug) is None:
                return None
            self._item(name, "created")
            project = self._read(name, path)
            if project is None:
                return None
        elif status != 200:
            self._refuse(name, detail(status, project))
            return None
        want = {"platform": "python", "scrubIPAddresses": True}
        differ = {k: v for k, v in want.items() if project.get(k) != v}
        if differ:
            if self._write(name, "PUT", path, differ, guard=self.slug) is None:
                return None
            self._item(name, f"changed ({', '.join(differ)})")
            project.update(differ)
        elif not created:
            self._item(name, "found")
        return project

    def _spike_protection(self, project):
        name = f"spike protection {self.slug}"
        if (project.get("options") or {}).get("quotas:spike-protection-disabled") is not True:
            self._item(name, "found")
        elif self._write(name, "POST", f"organizations/{self.org}/spike-protections/",
                         {"projects": [self.slug]}, guard=self.slug) is not None:
            self._item(name, "changed (on)")

    def _key(self, new_key):
        name = f"key {self.slug}"
        keys = self._read(name, f"projects/{self.org}/{self.slug}/keys/")
        if keys is None:
            return
        for key in keys:
            self._learn(key)
        if newest_active_key(keys) is None or new_key:
            made = self._write(name, "POST", f"projects/{self.org}/{self.slug}/keys/",
                               {"name": KEY_NAME}, guard=self.slug)
            if made is not None:
                self._learn(made)
                self._item(name, "created (a new key; setup writes it, then revoke the old)"
                           if newest_active_key(keys) else "created")
        else:
            self._item(name, "found")

    def _learn(self, key):
        for value in (key_dsn(key), key.get("public"), key.get("secret")):
            self.learn(value)

    def _workflow(self, project, user):
        name = f"workflow {WORKFLOW_NAME}"
        detectors = self._read(name, f"organizations/{self.org}/detectors/")
        if detectors is None:
            return
        streams = [d["id"] for d in detectors if d.get("type") == "issue_stream"
                   and str(d.get("projectId")) == str(project["id"])]
        if len(streams) != 1:
            self._refuse(name, f"{len(streams)} issue stream detectors for {self.slug}, "
                               "expected one")
            return
        want = {
            "name": WORKFLOW_NAME, "enabled": True, "environment": None,
            "config": {"frequency": 0},
            "triggers": {"logicType": "any-short", "actions": [], "conditions": [
                {"type": t, "comparison": True, "conditionResult": True}
                for t in WORKFLOW_TRIGGERS]},
            "actionFilters": [{"logicType": "any-short", "conditions": [], "actions": [
                {"type": "email", "config": {"targetType": "user", "targetIdentifier": user},
                 "data": {}}]}],
            "detectorIds": streams}
        workflows = self._read(name, f"organizations/{self.org}/workflows/")
        if workflows is None:
            return
        found = [w for w in workflows if w.get("name") == WORKFLOW_NAME]
        if not found:
            if self._write(name, "POST", f"organizations/{self.org}/workflows/", want,
                           guard=WORKFLOW_NAME) is not None:
                self._item(name, "created")
            return
        workflow, differ = found[0], []
        if sorted(map(str, workflow.get("detectorIds") or [])) != streams:
            differ.append("detectors")
        if sorted(c.get("type") for c in (workflow.get("triggers") or {}).get(
                "conditions", [])) != sorted(WORKFLOW_TRIGGERS):
            differ.append("triggers")
        actions = [(a.get("type"), (a.get("config") or {}).get("targetType"),
                    (a.get("config") or {}).get("targetIdentifier"))
                   for f in workflow.get("actionFilters") or [] for a in f.get("actions", [])]
        if actions != [("email", "user", user)]:
            differ.append("mail")
        if (workflow.get("config") or {}).get("frequency") != 0:
            differ.append("frequency")
        if not workflow.get("enabled"):
            differ.append("enabled")
        if not differ:
            self._item(name, "found")
        elif self._write(name, "PUT", f"organizations/{self.org}/workflows/{workflow['id']}/",
                         want, guard=workflow["name"]) is not None:
            self._item(name, f"changed ({', '.join(differ)})")


def _project_keys(api, sentry_settings, say):
    """PenguinSlicer's project's id and keys, or None after saying why."""
    slug = config.guard_sentry_slug(sentry_settings.project)
    status, project = api.call("GET", f"projects/{sentry_settings.org}/{slug}/")
    if status != 200:
        say(f"project {slug}: refused ({detail(status, project)})")
        return None
    status, keys = api.call("GET", f"projects/{sentry_settings.org}/{slug}/keys/")
    if status != 200 or not isinstance(keys, list):
        say(f"key {slug}: refused ({detail(status, keys)})")
        return None
    return str(project["id"]), keys


def set_keys_active(api, sentry_settings, active, say):
    """Every client key of PenguinSlicer's project marked active or inactive; the status."""
    slug = sentry_settings.project
    found = _project_keys(api, sentry_settings, say)
    if found is None:
        return 1
    project_id, keys = found
    status_of_run = 0
    for key in keys:
        name = f"key {key.get('id')}"
        if str(key.get("projectId")) != project_id:
            say(f"{name}: refused (not a key of {slug})")
            status_of_run = 1
            continue
        if bool(key.get("isActive")) == active:
            say(f"{name}: found {'active' if active else 'inactive'}")
            continue
        status, answer = api.call("PUT", f"projects/{sentry_settings.org}/{slug}/keys/"
                                         f"{key['id']}/", {"isActive": active})
        if status != 200:
            say(f"{name}: refused ({detail(status, answer)})")
            status_of_run = 1
        else:
            say(f"{name}: {'enabled' if active else 'disabled'}")
    return status_of_run


def revoke_key(api, sentry_settings, key_id, stored_dsns, say):
    """Revoke one client key of PenguinSlicer's project; refused (`config.Refused`) for a key
    of another project or the key a service holds at Railway. The status."""
    slug = sentry_settings.project
    found = _project_keys(api, sentry_settings, say)
    if found is None:
        return 1
    project_id, keys = found
    [key] = [k for k in keys if k.get("id") == key_id] or [None]
    if key is None or str(key.get("projectId")) != project_id:
        raise config.Refused(f"the key {key_id!r} is not a key of {slug}")
    if any(key.get("public") and key["public"] in (dsn or "") for dsn in stored_dsns):
        raise config.Refused(f"the key {key_id!r} is the one stored at Railway: run "
                             "sentry-setup --new-key, setup and a deploy of both services first")
    status, answer = api.call("DELETE", f"projects/{sentry_settings.org}/{slug}/keys/{key_id}/")
    if status not in (200, 202, 204):
        say(f"key {key_id}: refused ({detail(status, answer)})")
        return 1
    say(f"key {key_id}: revoked")
    return 0
