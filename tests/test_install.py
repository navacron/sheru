"""install.sh, the one-command installer, and the version it installs (proposal 02).

The quick tests run offline. The full install downloads Sheru's dependencies, so it runs only
with SHERU_INSTALL_TEST=1, as CI does.
"""

import os
import shutil
import subprocess
import tomllib
from importlib.metadata import version
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
INSTALL = ROOT / "install.sh"
PACKAGES = ["sheru-ai", "sheru-agent", "sheru-coding", "sheru-cli"]


def bash(script: str, env: dict | None = None, path: str | None = None):
    environment = {"PATH": path or os.environ["PATH"], "HOME": os.environ["HOME"], **(env or {})}
    return subprocess.run(
        ["/bin/bash", "-c", script], capture_output=True, text=True, env=environment
    )


def test_every_package_has_one_version():
    versions = {
        name: tomllib.loads((ROOT / "packages" / name / "pyproject.toml").read_text())["project"][
            "version"
        ]
        for name in PACKAGES
    }
    assert len(set(versions.values())) == 1, versions
    assert version("sheru-cli") == versions["sheru-cli"]  # what sheru --version prints


def test_the_installer_parses_under_the_bash_macos_ships():
    assert subprocess.run(["/bin/bash", "-n", str(INSTALL)]).returncode == 0
    assert INSTALL.read_bytes().count(b"\r") == 0  # Unix line endings


def test_the_newest_release_tag_is_chosen(tmp_path):
    # A fake git that lists tags, so no network is needed.
    fake = tmp_path / "git"
    fake.write_text(
        "#!/bin/sh\nprintf 'a\\trefs/tags/v0.9.0\\nb\\trefs/tags/v0.10.0\\n"
        "c\\trefs/tags/v0.11.0-rc1\\nd\\trefs/tags/v0.2.0\\n'\n"
    )
    fake.chmod(0o755)
    result = bash(
        f". {INSTALL}; latest_tag",
        env={"SHERU_INSTALL_SOURCED": "1"},
        path=f"{tmp_path}:/usr/bin:/bin",
    )
    assert result.stdout.strip() == "v0.10.0"


def test_native_windows_is_refused_with_advice(tmp_path):
    fake = tmp_path / "uname"
    fake.write_text("#!/bin/sh\necho MINGW64_NT-10.0\n")
    fake.chmod(0o755)
    result = bash(f"/bin/bash {INSTALL}", path=f"{tmp_path}:/usr/bin:/bin")
    assert result.returncode == 1
    assert "WSL 2" in result.stderr


def test_another_programs_sheru_is_not_replaced(tmp_path):
    other = tmp_path / "other"
    other.mkdir()
    (other / "sheru").write_text("#!/bin/sh\necho other\n")
    (other / "sheru").chmod(0o755)
    uv = shutil.which("uv")
    assert uv
    result = bash(
        f". {INSTALL}; check_collision",
        env={
            "SHERU_INSTALL_SOURCED": "1",
            "UV_TOOL_DIR": str(tmp_path / "tools"),
            "UV_TOOL_BIN_DIR": str(tmp_path / "bin"),
        },
        path=f"{other}:{Path(uv).parent}:/usr/bin:/bin",
    )
    assert result.returncode == 1
    assert "a different sheru command" in result.stderr


@pytest.mark.skipif(not os.environ.get("SHERU_INSTALL_TEST"), reason="downloads packages")
def test_install_run_elsewhere_reinstall_and_uninstall(tmp_path):
    """Install this checkout's HEAD, run it from another folder, install again, uninstall."""
    uv = shutil.which("uv")
    assert uv
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.strip()
    bin_dir = tmp_path / "bin"
    env = {
        "SHERU_REPO": f"file://{ROOT}",
        "SHERU_VERSION": head,
        "UV_TOOL_DIR": str(tmp_path / "tools"),
        "UV_TOOL_BIN_DIR": str(bin_dir),
    }
    path = f"{bin_dir}:{Path(uv).parent}:/usr/bin:/bin:/usr/sbin:/sbin"
    first = bash(f"/bin/bash {INSTALL}", env=env, path=path)
    assert first.returncode == 0, first.stderr
    assert f"Installed sheru {version('sheru-cli')}" in first.stdout

    project = tmp_path / "project"
    project.mkdir()
    ran = subprocess.run(
        [str(bin_dir / "sheru"), "--help"], cwd=project, capture_output=True, text=True
    )
    assert ran.returncode == 0 and "Start a coding agent" in ran.stdout

    again = bash(f"/bin/bash {INSTALL}", env=env, path=path)
    assert again.returncode == 0, again.stderr
    assert "already installed" in again.stdout

    gone = bash("uv tool uninstall sheru-cli", env=env, path=path)
    assert gone.returncode == 0, gone.stderr
    assert not (bin_dir / "sheru").exists()
