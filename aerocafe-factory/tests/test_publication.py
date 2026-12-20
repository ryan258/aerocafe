"""Offline preservation regressions; every path/provider is synthetic."""
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest
import factory


@pytest.fixture
def spec():
    return {
        "name": "Synthetic Brand", "tagline": "A fixture", "mission": "Test preservation",
        "vision": "Keep useful work", "audience": "Tests", "positioning": "Offline fixture",
        "personality": ["clear"], "values": [{"name": "Care", "desc": "Preserve bytes"}],
        "palette": [{"hex": "#ffffff", "role": "background", "name": "White", "usage": "background"},
                    {"hex": "#000000", "role": "primary", "name": "Black", "usage": "text"},
                    {"hex": "#000000", "role": "accent", "name": "Ink", "usage": "links"}],
        "typography": {"heading": {"family": "Arial", "rationale": "Fixture"},
                       "body": {"family": "Arial", "rationale": "Fixture"}, "scale": []},
        "voice": {"summary": "Clear", "do": [], "dont": [], "sample": "Sample"},
        "logo": {"svg": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><rect width="1" height="1"/></svg>',
                 "concept": "A square", "usage_do": [], "usage_dont": []},
        "imagery": "None", "applications": [],
        "microsite": {"headline": "Fixture", "subhead": "Offline",
                      "sections": [{"title": "One", "body": "Body"}],
                      "cta_href": "#one", "cta_text": "Read"},
    }


def previous_output(monkeypatch, tmp_path):
    root = tmp_path / "output"
    old = root / "synthetic-brand"
    old.mkdir(parents=True)
    (old / "brand.json").write_text('{"previous": true}')
    (old / "index.html").write_text("previous useful suite")
    monkeypatch.setattr(factory, "OUT", root)
    return old, {p.name: p.read_bytes() for p in old.iterdir()}


def test_render_leaves_existing_slug_unchanged(monkeypatch, tmp_path, spec):
    old, before = previous_output(monkeypatch, tmp_path)
    candidate, _, _ = factory.render(spec)
    assert candidate != old
    assert candidate.parent.name == ".attempts"
    assert {p.name: p.read_bytes() for p in old.iterdir()} == before
    assert json.loads((candidate / "brand.json").read_text())["name"] == spec["name"]


@pytest.mark.parametrize("gate_passes,judge_passes", [(False, False), (True, False)])
def test_failed_attempt_never_replaces_previous_suite(monkeypatch, tmp_path, spec, gate_passes, judge_passes):
    old, before = previous_output(monkeypatch, tmp_path)
    brief = tmp_path / "brief.md"
    brief.write_text("Synthetic brief")
    monkeypatch.setattr(factory, "MAX_ATTEMPTS", 1)
    monkeypatch.setattr(factory, "_load_dotenv", lambda: None)
    monkeypatch.setattr(factory, "generate_brand", lambda *args: spec)
    monkeypatch.setattr(factory, "generate_logo", lambda *args: spec["logo"]["svg"])
    monkeypatch.setattr(factory, "run_tests", lambda *args: (gate_passes, "synthetic gate"))
    monkeypatch.setattr(factory, "judge", lambda *args: (judge_passes, "synthetic rejection"))
    monkeypatch.setattr(sys, "argv", ["factory.py", str(brief)])
    assert factory.main() == 1
    assert {p.name: p.read_bytes() for p in old.iterdir()} == before
    assert len(list((factory.OUT / ".attempts").iterdir())) == 1


def test_success_publishes_a_new_directory_without_replacing_old(monkeypatch, tmp_path, spec):
    old, before = previous_output(monkeypatch, tmp_path)
    candidate, _, _ = factory.render(spec)
    accepted = factory._publish_candidate(candidate, spec["name"])
    assert accepted != old and accepted.parent == factory.OUT
    assert not candidate.exists()
    assert (accepted / "index.html").is_file()
    assert {p.name: p.read_bytes() for p in old.iterdir()} == before


def test_publish_failure_keeps_candidate_and_previous_output(monkeypatch, tmp_path, spec):
    old, before = previous_output(monkeypatch, tmp_path)
    candidate, _, _ = factory.render(spec)
    def fail(*args):
        raise OSError("synthetic disk refusal")
    monkeypatch.setattr(factory.os, "replace", fail)
    with pytest.raises(OSError, match="synthetic disk refusal"):
        factory._publish_candidate(candidate, spec["name"])
    assert candidate.is_dir()
    assert {p.name: p.read_bytes() for p in old.iterdir()} == before
    assert sorted(p.name for p in factory.OUT.iterdir()) == [".attempts", "synthetic-brand"]


def test_import_does_not_load_local_provider_configuration(tmp_path):
    isolated = tmp_path / "import-only"
    isolated.mkdir()
    (isolated / "factory.py").write_bytes(Path(factory.__file__).read_bytes())
    (isolated / ".env").write_text("AEROCAFE_SYNTHETIC_IMPORT_SENTINEL=loaded\n")
    env = dict(os.environ)
    env.pop("AEROCAFE_SYNTHETIC_IMPORT_SENTINEL", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    result = subprocess.run([sys.executable, "-B", "-c", "import os, factory; assert 'AEROCAFE_SYNTHETIC_IMPORT_SENTINEL' not in os.environ"],
                            cwd=isolated, env=env, text=True, capture_output=True)
    assert result.returncode == 0, result.stderr
