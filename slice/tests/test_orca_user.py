"""Phase 3, item 5: Orca as a Unix user of its own (slice/README-details.md, "Orca as a Unix
user of its own").

What the fast suite can show on a machine with one user and no capabilities: the setting
and its refusals, the check of the capabilities at start, the command the slice service
builds (Popen's arguments name the user), what it shares and how, the sweep after Orca, and
that a switch it is not allowed to make is slice.orca_unstartable. That a fake Orca run as
that user cannot write outside its scratch folder needs two users and the capabilities, so
the slice container's checks show it (`slice/container/check-container.sh`, run in the
deployed slice container, or `make -C slice image-check` with docker)."""
import os
import pwd
import stat
import subprocess
import threading
from pathlib import Path

import pytest

from helpers import install_fake_orca
from penguin_slice import slicer
from penguin_slice.limits import SettingError
from penguin_slice.slicer import OrcaExit, OrcaUser, SliceError
from penguin_slice.web import create_app

ME = pwd.getpwuid(os.getuid()).pw_name
OTHER = OrcaUser("orca", os.getuid() + 1, os.getgid())
ALL_NEEDED = sum(1 << bit for bit in slicer.NEEDED_CAPABILITIES.values())


class TestTheSetting:
    def test_unset_or_empty_is_no_orca_user(self):
        assert slicer.orca_user({}) is None and slicer.orca_user({slicer.ORCA_USER_ENV: ""}) is None

    def test_a_known_user_is_its_uid_and_group(self):
        entry = pwd.getpwnam(ME)
        assert slicer.orca_user({slicer.ORCA_USER_ENV: ME}) == OrcaUser(ME, entry.pw_uid, entry.pw_gid)

    @pytest.mark.parametrize("raw", ["no-such-user-here", "a\0b"])
    def test_an_unknown_user_is_refused_naming_the_setting(self, raw):
        with pytest.raises(SettingError) as caught:
            slicer.orca_user({slicer.ORCA_USER_ENV: raw})
        assert str(caught.value).startswith(f"The setting PENGUIN_SLICE_ORCA_USER is {raw!r}, a user this machine "
                                            "does not know")

    def test_it_reads_the_process_environment(self, monkeypatch):
        monkeypatch.setenv(slicer.ORCA_USER_ENV, ME)
        assert slicer.orca_user().name == ME


class TestTheCheckAtStart:
    def test_no_orca_user_needs_nothing(self):
        assert slicer.check_orca_user(None, capabilities=0) is None

    def test_with_the_capabilities_and_the_group_it_passes(self):
        assert slicer.check_orca_user(OTHER, capabilities=ALL_NEEDED, uid=os.getuid(), groups=[OTHER.gid]) is None

    @pytest.mark.parametrize("missing", sorted(slicer.NEEDED_CAPABILITIES))
    def test_each_missing_capability_is_named(self, missing):
        held = ALL_NEEDED & ~(1 << slicer.NEEDED_CAPABILITIES[missing])
        with pytest.raises(SettingError, match=f"lacks {missing} to run Orca as another user"):
            slicer.check_orca_user(OTHER, capabilities=held, uid=os.getuid(), groups=[OTHER.gid])

    def test_the_services_own_user_is_refused(self):
        with pytest.raises(SettingError, match="the slice service's own user"):
            slicer.check_orca_user(OrcaUser(ME, os.getuid(), os.getgid()), capabilities=ALL_NEEDED)

    def test_a_group_the_service_is_not_in_is_refused(self):
        with pytest.raises(SettingError, match=r"whose group \(gid 4242\) the slice service is not a member of"):
            slicer.check_orca_user(OrcaUser("orca", 4242, 4242), capabilities=ALL_NEEDED, uid=1, groups=[1])

    def test_this_test_process_cannot_run_orca_as_another_user(self):
        # Read from /proc/self/status: an unprivileged test process holds none of the three.
        if slicer.effective_capabilities() & ALL_NEEDED == ALL_NEEDED:
            pytest.skip("this test process holds the capabilities")
        with pytest.raises(SettingError, match="lacks"):
            slicer.check_orca_user(OTHER, groups=[OTHER.gid])

    def test_the_capabilities_are_read_from_the_status_file(self, tmp_path):
        status = tmp_path / "status"
        status.write_text("Name:\tpython\nCapPrm:\t00000000000000e0\nCapEff:\t00000000000000e0\n")
        assert slicer.effective_capabilities(status) == ALL_NEEDED
        status.write_text("Name:\tpython\n")
        assert slicer.effective_capabilities(status) == 0
        assert slicer.effective_capabilities(tmp_path / "none") == 0

    def test_the_app_refuses_an_orca_user_it_cannot_use(self, tmp_path):
        for value in ("no-such-user-here", ME):
            with pytest.raises(SettingError, match="PENGUIN_SLICE_ORCA_USER"):
                create_app(tmp_path / "work", start_sweeper=False, environ={slicer.ORCA_USER_ENV: value})
            assert not (tmp_path / "work").exists()

    def test_the_app_sweeps_its_work_folder_as_orcas_user_at_start(self, tmp_path, monkeypatch):
        swept = []
        monkeypatch.setattr("penguin_slice.web.check_orca_user", lambda user: None)
        monkeypatch.setattr("penguin_slice.web.sweep_after_orca", lambda folder, user: swept.append((folder, user)))
        create_app(tmp_path / "work", start_sweeper=False, environ={slicer.ORCA_USER_ENV: ME})
        assert swept == [((tmp_path / "work").resolve(), slicer.orca_user({slicer.ORCA_USER_ENV: ME}))]


class TestTheCommand:
    def test_orca_is_started_as_its_user_with_no_other_group_and_its_umask(self, tmp_path, monkeypatch):
        # "The command the slice service builds names the user": Popen's arguments.
        install_fake_orca(tmp_path, monkeypatch, "ok")
        monkeypatch.setenv(slicer.ORCA_USER_ENV, ME)
        user = slicer.orca_user()
        seen, swept = [], []

        def popen(cmd, **kwargs):
            seen.append(kwargs)
            raise PermissionError(1, "Operation not permitted")
        monkeypatch.setattr(slicer.subprocess, "Popen", popen)
        monkeypatch.setattr(slicer, "sweep_after_orca", lambda folder, who, kill_left: swept.append(kill_left))
        with pytest.raises(SliceError) as caught:
            slicer.slice_stl(slicer.SAMPLE_STL, tmp_path / "out")
        (kwargs,) = seen
        assert (kwargs["user"], kwargs["group"], kwargs["extra_groups"], kwargs["umask"]) == \
            (user.uid, user.gid, [], 0o007)
        assert kwargs["start_new_session"] is True and kwargs["preexec_fn"] is slicer._child_setup
        assert caught.value.error_code == "slice.orca_unstartable"
        assert f"(starting Orca as the user {ME})" in caught.value.details
        assert swept == [True]                       # alone: the processes left are killed too

    def test_without_an_orca_user_orca_is_started_as_the_service(self, tmp_path, monkeypatch):
        install_fake_orca(tmp_path, monkeypatch, "ok")
        seen = []

        def popen(cmd, **kwargs):
            seen.append(kwargs)
            raise PermissionError(1, "Operation not permitted")
        monkeypatch.setattr(slicer.subprocess, "Popen", popen)
        with pytest.raises(SliceError):
            slicer.slice_stl(slicer.SAMPLE_STL, tmp_path / "out")
        assert not {"user", "group", "extra_groups", "umask"} & set(seen[0])

    @pytest.mark.skipif(os.geteuid() == 0, reason="root may switch users")
    def test_a_switch_the_service_may_not_make_is_slice_orca_unstartable(self, tmp_path, monkeypatch):
        # The real Popen, asked for a user this unprivileged process cannot become.
        try:
            nobody = pwd.getpwnam("nobody")
        except KeyError:
            pytest.skip("no user nobody")
        install_fake_orca(tmp_path, monkeypatch, "ok")
        monkeypatch.setenv(slicer.ORCA_USER_ENV, nobody.pw_name)
        # Not a member of nobody's group, this process could not even share the folder with
        # it (slice.scratch_unwritable); the check at start refuses that. Past it, the switch.
        monkeypatch.setattr(slicer, "share_with_orca", lambda *a: None)
        with pytest.raises(SliceError) as caught:
            slicer.slice_stl(slicer.SAMPLE_STL, tmp_path / "out")
        assert caught.value.error_code == "slice.orca_unstartable"
        assert "PermissionError" in caught.value.details

    def test_a_second_orca_running_keeps_the_others_processes(self, tmp_path, monkeypatch):
        # With two Orcas at once, the one that ends first must not kill the other's processes.
        install_fake_orca(tmp_path, monkeypatch, "ok")
        monkeypatch.setenv(slicer.ORCA_USER_ENV, ME)
        swept, first_in, release = [], threading.Event(), threading.Event()

        def run_process(cmd, **kwargs):
            if not first_in.is_set():
                first_in.set()
                assert release.wait(10)
            return OrcaExit(returncode=1, output="")
        monkeypatch.setattr(slicer, "run_process", run_process)
        monkeypatch.setattr(slicer, "sweep_after_orca", lambda folder, who, kill_left: swept.append(
            (Path(folder).name, kill_left)))
        first =threading.Thread(target=slicer._run_orca, args=(["x"], tmp_path / "a", tmp_path / "a" / "x", 10))
        first.start()
        assert first_in.wait(10)
        slicer._run_orca(["x"], tmp_path / "b", tmp_path / "b" / "x", 10)
        release.set()
        first.join(10)
        assert swept == [("b", False), ("a", True)]


class TestWhatIsShared:
    def test_the_output_folder_its_inputs_and_the_folders_above_them(self, tmp_path):
        work = tmp_path / "work"
        job = work / "slice-1" / "out" / "scratch"
        output = job / "slice"
        output.mkdir(parents=True)
        model = job / "plate.3mf"
        model.write_text("m")
        for path in (work, work / "slice-1", work / "slice-1" / "out", job, output):
            path.chmod(0o700)
        model.chmod(0o600)
        other = work / "slice-2"
        other.mkdir(mode=0o700)
        me = OrcaUser("orca", os.getuid() + 1, os.getgid())
        slicer.share_with_orca(output, [model, Path("/etc/hostname")], me)

        def mode(path):
            return stat.S_IMODE(path.stat().st_mode)
        assert mode(output) == 0o2770
        assert mode(model) == 0o640
        assert [mode(p) for p in (job, work / "slice-1" / "out", work / "slice-1", work)] == [0o710] * 4
        assert mode(other) == 0o700                        # another slice job's folder: not shared

    def test_what_is_shared_becomes_orcas_group_and_a_missing_input_is_passed_over(self, tmp_path, monkeypatch):
        output = tmp_path / "slice"
        output.mkdir()
        given = []
        monkeypatch.setattr(slicer.os, "chown", lambda path, uid, gid: given.append((Path(path).name, uid, gid)))
        slicer.share_with_orca(output, [tmp_path / "not-there.3mf"], OrcaUser("orca", 4242, os.getgid() + 1))
        assert ("slice", -1, os.getgid() + 1) in given and ("not-there.3mf", -1, os.getgid() + 1) not in given

    def test_orcas_folders_are_its_groups_and_its_tmpdir_is_its_own(self, tmp_path):
        env = slicer.orca_env(tmp_path, shared=True)
        for name in ("home", "xdg-config", "xdg-runtime", "tmp"):
            assert stat.S_IMODE((tmp_path / name).stat().st_mode) == 0o2770, name
        assert env["TMPDIR"] == str(tmp_path / "tmp")

    def test_alone_orcas_folders_are_as_before(self, tmp_path, monkeypatch):
        monkeypatch.setenv("TMPDIR", "/var/tmp")
        env = slicer.orca_env(tmp_path)
        assert stat.S_IMODE((tmp_path / "xdg-runtime").stat().st_mode) == 0o700
        assert env["TMPDIR"] == "/var/tmp" and not (tmp_path / "tmp").exists()

    def test_the_progress_pipe_is_the_groups_to_write(self, tmp_path, monkeypatch):
        install_fake_orca(tmp_path, monkeypatch, "ok")
        monkeypatch.setenv(slicer.ORCA_USER_ENV, ME)
        modes = []

        def run_process(cmd, progress_fifo, **kwargs):
            modes.append(stat.S_IMODE(os.stat(progress_fifo).st_mode))
            return OrcaExit(returncode=1, output="")
        monkeypatch.setattr(slicer, "run_process", run_process)
        monkeypatch.setattr(slicer, "share_with_orca", lambda *a: None)
        monkeypatch.setattr(slicer, "sweep_after_orca", lambda *a, **k: None)
        slicer._run_orca(["x"], tmp_path / "out", tmp_path / "out" / "x", 10)
        assert modes == [0o660]


class TestTheSweep:
    def test_the_sweep_runs_as_orcas_user_and_kills_only_when_asked(self, tmp_path):
        calls = []

        def run(argv, **kwargs):
            calls.append((argv, kwargs))
            return subprocess.CompletedProcess(argv, 0)
        assert slicer.sweep_after_orca(tmp_path, OTHER, kill_left=True, run=run) == 0
        assert slicer.sweep_after_orca(tmp_path, OTHER, kill_left=False, run=run) == 0
        (kill_argv, kwargs), (keep_argv, _) = calls
        assert kill_argv[:3] == list(slicer.ORCA_SWEEP[:3]) and kill_argv[-2:] == ["kill", str(tmp_path)]
        assert keep_argv[-2:] == ["keep", str(tmp_path)]
        assert (kwargs["user"], kwargs["group"], kwargs["extra_groups"], kwargs["umask"]) == (OTHER.uid, OTHER.gid,
                                                                                            [], 0o007)
        assert kwargs["timeout"] == slicer.ORCA_SWEEP_TIMEOUT_S

    def test_a_sweep_that_cannot_run_changes_nothing(self, tmp_path):
        def fails(argv, **kwargs):
            raise subprocess.TimeoutExpired(argv, 60)
        assert slicer.sweep_after_orca(tmp_path, OTHER, run=fails) is None

    def test_the_sweeps_shell_makes_everything_the_groups(self, tmp_path):
        # The sweep's own command, run here as this user without the kill: a folder and a
        # file Orca locked down become the group's to read, write and remove.
        locked = tmp_path / "datadir"
        locked.mkdir()
        (locked / "cache").write_text("x")
        (locked / "cache").chmod(0o600)
        locked.chmod(0o700)
        subprocess.run([*slicer.ORCA_SWEEP, "keep", str(tmp_path)], check=True, timeout=10)
        assert stat.S_IMODE(locked.stat().st_mode) & 0o070 == 0o070
        assert stat.S_IMODE((locked / "cache").stat().st_mode) & 0o060 == 0o060
