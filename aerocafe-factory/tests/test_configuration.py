"""Configuration order proof: synthetic dotenv and intercepted transport only."""
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import sys

import pytest
import factory


@pytest.mark.parametrize("inherited_model,dotenv_model,expected", [
    (None, "synthetic/dotenv-model", "synthetic/dotenv-model"),
    ("synthetic/environment-model", "synthetic/dotenv-model", "synthetic/environment-model"),
    (None, None, "google/gemini-2.5-flash"),
])
def test_cli_resolves_model_after_explicit_synthetic_config_load(
    monkeypatch, tmp_path, inherited_model, dotenv_model, expected,
):
    # Never import from a folder containing the real .env or read its values.
    root = tmp_path / "synthetic-factory"
    root.mkdir()
    (root / "factory.py").write_bytes(Path(factory.__file__).read_bytes())
    lines = ["OPENROUTER_API_KEY=synthetic-not-a-credential", "AERO_CONFIG_SENTINEL=loaded"]
    if dotenv_model is not None:
        lines.append("OPENROUTER_MODEL=" + dotenv_model)
    (root / ".env").write_text("\n".join(lines) + "\n")
    (root / "BRAND.md").write_text("Synthetic brief; no rendering or provider work.")
    for name in ("OPENROUTER_API_KEY", "OPENROUTER_MODEL", "AERO_CONFIG_SENTINEL"):
        monkeypatch.delenv(name, raising=False)
    if inherited_model is not None:
        monkeypatch.setenv("OPENROUTER_MODEL", inherited_model)

    module_spec = importlib.util.spec_from_file_location("synthetic_factory_config_probe", root / "factory.py")
    isolated = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(isolated)
    assert "OPENROUTER_API_KEY" not in os.environ
    assert "AERO_CONFIG_SENTINEL" not in os.environ
    captured_models = []
    network_attempts = []

    def refuse_network(*args, **kwargs):
        network_attempts.append(True)
        raise AssertionError("Network is prohibited in this fixture")

    def synthetic_transport(request, **kwargs):
        captured_models.append(json.loads(request.data)["model"])
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": '{"name":"Synthetic","logo":{}}'}}]}).encode())

    def stop_before_logo_or_render(_spec):
        raise SystemExit("synthetic config probe complete")

    monkeypatch.setattr(socket.socket, "connect", refuse_network)
    monkeypatch.setattr(isolated.urllib.request, "urlopen", synthetic_transport)
    monkeypatch.setattr(isolated, "generate_logo", stop_before_logo_or_render)
    monkeypatch.setattr(sys, "argv", ["factory.py"])
    with pytest.raises(SystemExit, match="synthetic config probe complete"):
        isolated.main()
    assert os.environ["AERO_CONFIG_SENTINEL"] == "loaded"
    assert captured_models == [expected]
    assert network_attempts == []
    assert not (root / "output").exists()
