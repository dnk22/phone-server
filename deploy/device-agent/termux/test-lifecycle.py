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
        "sv": 'echo "run: test"',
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
    for wheel in stage.glob("websockets-*.whl"):
        (tmp / wheel.name).symlink_to(wheel)
    script = target / "install.sh"
    script.write_text(script.read_text().replace("/data/data/com.termux/files/usr", str(prefix)))
    (target / "bootstrap.sh").write_text("exit 0\n")
    (root / "state").mkdir(parents=True)
    (root / "state/identity.json").write_text("sentinel")
    (root / "sshd_config").write_text(
        "port 18022\npasswordauthentication no\nkbdinteractiveauthentication no\n"
        "permitrootlogin no\npubkeyauthentication yes\n"
    )
    (root / "status.sh").write_text("original")
    (service / "sshd").mkdir(parents=True)
    (service / "sshd/run").write_text("existing server/sshd_config")
    (home / "apps").mkdir()
    (home / "apps/data").write_text("keep")
    env = dict(os.environ, PREFIX=str(prefix), HOME=str(home), SERVER_HOME=str(root),
               PATH=str(tools) + ":" + os.environ["PATH"], PLUGINS_VERIFIED="yes",
               SSH_PORT="18022", MASTER_URL="https://example.org", AGENT_NAME="Test")
    def run(name):
        subprocess.run(["bash", target / name], env=env, check=True)
    run("install.sh")
    manifest = (root / "state/install.manifest").read_bytes()
    run("update.sh")
    assert manifest == (root / "state/install.manifest").read_bytes()
    run("uninstall.sh")
    assert not (service / "device-agent").exists()
    assert (root / "status.sh").read_text() == "original"
    assert (root / "state/identity.json").read_text() == "sentinel"
    assert (service / "sshd/run").read_text() == "existing server/sshd_config"
    assert (home / "apps/data").read_text() == "keep"
    print("Disposable lifecycle OK")


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        check(Path(directory))
