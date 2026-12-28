"""Every supplier revision comes from the one manifest."""

import re
import subprocess
from pathlib import Path

import pytest

from abigail import everyday, installer, interactive, optional, suppliers
from abigail.tirzah_pin import TIRZAH_PIN

ROOT = Path(__file__).resolve().parents[1]
LIVE = ("src", "scripts", "tests", "fixture", ".github", "INSTALL.md", "README.md", "AGENTS.md", "BUILD-NEXT.md", "docs")


def test_runtime_revisions_are_the_manifest():
    used = {"tirzah": TIRZAH_PIN, "keturah": interactive.KETURAH, "mahalath": optional.MAHALATH,
            "milcah": optional.MILCAH, "deborah": optional.DEBORAH, "jethro": optional.JETHRO}
    assert used == {name: suppliers.revision(name) for name in suppliers.RUNTIME}
    assert all(re.fullmatch(r"[0-9a-f]{40}", suppliers.revision(name)) for name in suppliers.MANIFEST)


def test_no_live_file_repeats_a_supplier_revision():
    pins = {suppliers.revision(name) for name in suppliers.MANIFEST}
    manifest = ROOT / "src" / "abigail" / "data" / "suppliers.json"
    repeated = []
    for top in LIVE:
        base = ROOT / top
        for path in [base] if base.is_file() else base.rglob("*"):
            if path == manifest or not path.is_file() or path.suffix in {".pyc"} or "history" in path.parts:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            repeated += [str(path.relative_to(ROOT)) for pin in pins if pin in text]
    assert repeated == []


def test_fetch_refuses_another_revision_and_edited_source(tmp_path, monkeypatch):
    upstream = tmp_path / "upstream"
    (upstream / "src").mkdir(parents=True)
    (upstream / "src" / "a.py").write_text("x = 1\n")
    run = lambda *a: subprocess.run(["git", "-C", str(upstream), *a], check=True, capture_output=True, text=True)  # noqa: E731
    run("init", "-q")
    run("add", ".")
    run("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "one")
    head = run("rev-parse", "HEAD").stdout.strip()
    monkeypatch.setattr(suppliers, "MANIFEST", {"thing": {"repository": "x/y", "revision": head}})
    monkeypatch.setattr(suppliers, "url", lambda name: str(upstream))
    checkout = installer.fetch("thing", tmp_path / "got" / "thing")
    assert installer.git("-C", checkout, "rev-parse", "HEAD") == head
    assert installer.fetch("thing", checkout) == checkout
    (checkout / "src" / "a.py").write_text("x = 2\n")
    with pytest.raises(ValueError, match="clean"):
        installer.fetch("thing", checkout)
    monkeypatch.setattr(suppliers, "MANIFEST", {"thing": {"repository": "x/y", "revision": "0" * 40}})
    with pytest.raises(ValueError, match="new destination"):
        installer.fetch("thing", checkout)


def test_only_a_supplier_that_may_be_missing_can_be(tmp_path, monkeypatch):
    def fetch(name, checkout):
        if name in unreachable:
            raise subprocess.CalledProcessError(128, "git")
        return checkout

    monkeypatch.setattr(installer, "fetch", fetch)
    unreachable = {"jethro"}
    found = installer.fetch_all(suppliers.RUNTIME, lambda name: tmp_path / name)
    assert set(found) == set(suppliers.RUNTIME) - {"jethro"}
    unreachable = {"tirzah"}
    with pytest.raises(ValueError, match="tirzah could not be fetched"):
        installer.fetch_all(suppliers.RUNTIME, lambda name: tmp_path / name)


def test_a_refused_fetch_says_why_and_what_to_do(tmp_path, monkeypatch):
    def refuse(name, checkout):
        raise subprocess.CalledProcessError(128, "git", stderr="remote: x\nfatal: could not read Username for 'https://github.com'\n")

    missing = {}
    monkeypatch.setattr(installer, "fetch", lambda name, path: refuse(name, path) if name == "jethro" else path)
    installer.fetch_all(suppliers.RUNTIME, lambda name: tmp_path / name, missing)
    assert "gh auth setup-git" in missing["jethro"] and "could not read Username" in missing["jethro"]


def test_an_update_that_would_lose_sight_of_tasks_changes_nothing(tmp_path, monkeypatch):
    mind = interactive.LocalMind(tmp_path / "mind")
    (mind.home / "tasks").mkdir(parents=True)
    (mind.home / "tasks" / "records.jsonl").write_text("")
    mind.profile.write_text("{}")

    def fetch_all(names, place, missing):
        missing["jethro"] = "not found."
        return {}

    monkeypatch.setattr(installer, "fetch_all", fetch_all)
    with pytest.raises(ValueError, match="has tasks.*Nothing was changed"):
        everyday.setup(mind)
    assert mind.profile.read_text() == "{}"


def test_the_revision_of_a_checkout_is_read_as_git_gives_it(tmp_path):
    """It is asked each time that a mind is opened. On Windows a process for each cost more than the work itself."""
    import subprocess

    def git(*words, at=tmp_path / "one"):
        return subprocess.check_output(["git", "-C", str(at), "-c", "user.name=t", "-c", "user.email=t@example.org", *words], text=True, stderr=subprocess.PIPE).strip()

    (tmp_path / "one").mkdir()
    git("init", "-q", "-b", "main")
    git("commit", "-q", "--allow-empty", "-m", "first")
    for step in (["commit", "-q", "--allow-empty", "-m", "second"], ["checkout", "-q", "--detach", "HEAD~1"], ["checkout", "-q", "main"]):
        git(*step)
        assert suppliers._checked_out(tmp_path / "one") == suppliers.at(tmp_path / "one") == git("rev-parse", "HEAD")
    git("worktree", "add", "-q", "--detach", str(tmp_path / "two"))
    assert suppliers._checked_out(tmp_path / "two") == git("rev-parse", "HEAD", at=tmp_path / "two")
    git("pack-refs", "--all")
    assert suppliers._checked_out(tmp_path / "one") is None and suppliers.at(tmp_path / "one") == git("rev-parse", "HEAD")
