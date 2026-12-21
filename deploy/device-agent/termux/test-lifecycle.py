"""Disposable Termux filesystem test. Real venv and scripts, no live service calls."""

import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


def check(tmp):
    here = Path(__file__).resolve().parent
    stage = here.parents[2]
    prefix = tmp / "usr"
    home = tmp / "home"
    root = home / "server"
    service = prefix / "var/service"
    tools = prefix / "bin"
    tools.mkdir(parents=True)
    # Override service interaction only inside the disposable test tree.
    for name, command in {
        "uname": "echo aarch64",
        "flock": "exit 0",
        "sv": 'printf "%s\\n" "$*" >> "$HOME/sv-calls"; echo "run: test"',
        "sshd": "cat $HOME/server/sshd_config",
        "service-daemon": "exit 1",
        "termux-wake-lock": "exit 1",
    }.items():
        path = tools / name
        path.write_text(f"#!{shutil.which('bash')}\n{command}\n")
        path.chmod(0o700)
    logger = prefix / "share/termux-services/svlogger"
    logger.parent.mkdir(parents=True)
    logger.symlink_to(tools / "sv")
    target = tmp / "deploy/device-agent/termux"
    shutil.copytree(here, target)
    (tmp / "device-agent").symlink_to(stage / "device-agent")
    wheel_dir = Path(os.environ.get("PHONE_PROVISION_DIR", stage))
    for wheel in wheel_dir.glob("websockets-*.whl"):
        (tmp / wheel.name).symlink_to(wheel)
    script = target / "install.sh"
    script.write_text(
        script.read_text().replace("/data/data/com.termux/files/usr", str(prefix))
    )
    if os.uname().sysname == "Darwin":
        for source in (script, target / "rollback.sh"):
            source.write_text(
                source.read_text().replace(
                    'mv -Tf "$root/agent.next" "$root/agent"',
                    """python -c 'import os,sys; os.replace(*sys.argv[1:])' "$root/agent.next" "$root/agent" """,
                )
            )
    (target / "bootstrap.sh").write_text("exit 0\n")
    (root / "state").mkdir(parents=True)
    (root / "state/identity.json").write_text("sentinel")
    (root / "sshd_config").write_text(
        "port 18022\npasswordauthentication no\nkbdinteractiveauthentication no\n"
        "permitrootlogin no\npubkeyauthentication yes\n"
    )
    (root / "status.sh").write_text("original")
    (service / "sshd").mkdir(parents=True)
    (service / "sshd/run").write_text("disabled stock sshd")
    (service / "sshd/down").touch()
    (home / "apps").mkdir()
    (home / "apps/data").write_text("keep")
    env = dict(
        os.environ,
        PREFIX=str(prefix),
        HOME=str(home),
        SERVER_HOME=str(root),
        PATH=str(tools) + ":" + os.environ["PATH"],
        PLUGINS_VERIFIED="yes",
        SSH_PORT="18022",
        MASTER_URL="https://example.org",
        AGENT_NAME="Test",
        ADOPT_DISABLED_SSH="yes",
    )

    def run(name):
        subprocess.run(["bash", target / name], env=env, check=True)

    run("install.sh")
    manifest = (root / "state/install.manifest").read_bytes()
    assert "-w 8 up sshd" in (home / "sv-calls").read_text().splitlines()
    assert not (service / "sshd/down").exists()
    backup = Path(manifest.decode().splitlines()[0])
    assert (backup / "sshd.down").is_file()
    managed_sshd = (service / "sshd/run").read_text()
    assert "server/sshd_config" in managed_sshd
    run("update.sh")
    assert manifest == (root / "state/install.manifest").read_bytes()
    assert (home / "sv-calls").read_text().splitlines().count("-w 8 up sshd") == 1
    original = (root / "agent").resolve()
    (home / "bin/server-status").unlink()
    run("install.sh")
    assert (home / "bin/server-status").is_file()
    assert (root / "agent").resolve() == original
    # Build a second distinct release solely in the temporary fixture.
    (tmp / "device-agent").unlink()
    shutil.copytree(
        stage / "device-agent",
        tmp / "device-agent",
        ignore=shutil.ignore_patterns(".venv", "__pycache__", "*.pyc"),
    )
    with (tmp / "device-agent/app/__init__.py").open("a") as f:
        f.write("\n# disposable update\n")
    run("update.sh")
    assert (root / "agent").resolve() != original
    run("rollback.sh")
    assert (root / "agent").resolve() == original
    run("uninstall.sh")
    assert not (service / "device-agent").exists()
    assert (root / "status.sh").read_text() == "original"
    assert (root / "state/identity.json").read_text() == "sentinel"
    assert (service / "sshd/run").read_text() == managed_sshd
    assert (home / "apps/data").read_text() == "keep"
    print("Disposable lifecycle OK")


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        check(Path(directory))
