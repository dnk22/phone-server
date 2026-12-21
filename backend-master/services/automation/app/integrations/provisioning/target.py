import re
import subprocess
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from app.core.config import get_settings

from .artifacts import APKS, CACHE, INSTALLER, KEY, digest, operator, run


class Gate(Exception):
    """Only fixed operator instructions may cross this boundary."""


class Target:
    def __init__(self, serial, physical, device_id):
        settings = get_settings()
        protected_serials = {
            value.strip()
            for value in settings.PROTECTED_DEVICE_SERIALS.split(",")
            if value.strip()
        }
        protected_ids = {
            value.strip()
            for value in settings.PROTECTED_DEVICE_IDS.split(",")
            if value.strip()
        }
        if (
            not re.fullmatch(r"[A-Za-z0-9_-]{4,80}", serial)
            or serial != physical
            or serial in protected_serials
            or device_id in protected_ids
        ):
            raise Gate("Protected or unsupported identity")
        self.serial = serial
        self.device_id = device_id
        self.adb = get_settings().ADB_PATH
        self.known = CACHE / (device_id + ".host")
        self.check()

    def cmd(self, *args, **kwargs):
        return run(self.adb, "-s", self.serial, *args, **kwargs)

    def check(self):
        rows = run(self.adb, "devices", "-l").splitlines()
        matches = [r.split() for r in rows if r.split()[:1] == [self.serial]]
        if (
            len(matches) != 1
            or matches[0][1] != "device"
            or not any(x.startswith("usb:") for x in matches[0])
            or self.cmd("shell", "getprop", "ro.serialno") != self.serial
        ):
            raise Gate("Reconnect the selected phone over USB and authorize debugging")
        fingerprint = self.cmd("shell", "getprop", "ro.build.fingerprint")
        self.model = self.cmd("shell", "getprop", "ro.product.model")[:64] or "Android"
        self.binding = digest((self.serial + "/" + fingerprint).encode())

    def preflight(self):
        sdk = int(self.cmd("shell", "getprop", "ro.build.version.sdk"))
        abi = self.cmd("shell", "getprop", "ro.product.cpu.abi")
        free = int(self.cmd("shell", "df", "-k", "/data").splitlines()[-1].split()[-3])
        power = re.search(r"level: (\d+)", self.cmd("shell", "dumpsys", "battery"))
        if sdk < 24 or abi not in ("arm64-v8a", "armeabi-v7a", "x86", "x86_64"):
            raise Gate("Unsupported Android or CPU architecture")
        if free < 2 * 1024**2 or power and int(power[1]) < 20:
            raise Gate("Provide 2 GiB free storage and at least 20% battery")

    def installed(self, name):
        package = name.split("_")[0]
        packages = self.cmd("shell", "pm", "list", "packages", package).splitlines()
        if "package:" + package not in packages:
            return False
        path = self.cmd("shell", "pm", "path", package).removeprefix("package:")
        if not re.fullmatch(r"/data/app/[A-Za-z0-9._=/+~-]+/base.apk", path):
            raise Gate("Review nonstandard APK installation")
        if self.cmd("shell", "sha256sum", path, timeout=45).split()[0] != APKS[name]:
            raise Gate(
                "Installed Termux distribution differs. Review locally without uninstalling"
            )
        return True

    def runtime(self, install):
        missing = [apk for apk in APKS if not self.installed(apk)]
        if missing and not install:
            raise Gate("Missing required APK. Review the existing installation")
        for apk in missing:
            self.check()
            try:
                result = self.cmd("install", "--no-streaming", CACHE / apk, timeout=100)
            except subprocess.CalledProcessError:
                raise Gate(
                    "USB install declined. Review the Android install prompt and retry"
                ) from None
            if "Success" not in result or not self.installed(apk):
                raise Gate("Finish Android package installation on this phone")
        return bool(missing)

    def assist(self):
        script = (
            (INSTALLER / "assist.sh")
            .read_text()
            .replace("@OPERATOR@", operator())
            .encode()
        )
        name = "phone-" + digest(script)[:12] + ".sh"
        self.check()
        with TemporaryDirectory() as directory:
            path = Path(directory) / name
            path.write_bytes(script)
            self.cmd("push", path, "/sdcard/Download/" + name)
        return (
            "Open Termux, Boot and Widget once. In Termux run termux-setup-storage and grant "
            "access locally. For a fresh profile only, run this command to prepare key-only SSH "
            "and packages. Continue after it prints the fingerprint.\n"
            f"cp /sdcard/Download/{name} ~/phone-setup.sh && "
            f"echo '{digest(script)}  phone-setup.sh' | (cd ~ && sha256sum -c - && bash phone-setup.sh)"
        )

    def first_launch(self):
        for pkg in ("com.termux", "com.termux.boot", "com.termux.widget"):
            dump = self.cmd("shell", "dumpsys", "package", pkg)
            if not re.search(r"User 0:.*notLaunched=false", dump):
                raise Gate(
                    "Launch Termux, Termux:Boot and Termux:Widget once on the phone"
                )

    @contextmanager
    def forward(self, port):
        self.check()
        local = str(int(self.cmd("forward", "tcp:0", f"tcp:{port}")))
        try:
            yield local
        finally:
            try:
                self.cmd("forward", "--remove", "tcp:" + local)
            except (OSError, subprocess.SubprocessError):
                pass

    def pin(self, fingerprint):
        with self.forward(18023) as port:
            try:
                key = run(
                    "ssh-keyscan", "-T", "4", "-t", "ed25519", "-p", port, "127.0.0.1"
                )
            except subprocess.CalledProcessError:
                raise Gate(self.assist()) from None
        records = [
            line.split()
            for line in key.splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]
        if (
            len(records) != 1
            or len(records[0]) != 3
            or records[0][0] != f"[127.0.0.1]:{port}"
        ):
            raise Gate("Invalid SSH host key")
        key = " ".join(records[0][1:])
        if not re.fullmatch(r"ssh-ed25519 [a-zA-Z0-9+/=]+", key):
            raise Gate("Invalid SSH host key")
        record = self.device_id + " " + key + "\n"
        observed = run("ssh-keygen", "-lf", "-", data=record.encode()).split()[1]
        if self.known.exists():
            if self.known.read_text() != record:
                raise Gate("SSH host key changed. Verify locally")
        elif observed != fingerprint:
            raise Gate(
                "Compare this SSH fingerprint with Termux. Continue only if identical. "
                "Confirm adoption of the disabled stock sshd service. " + observed
            )
        else:
            with self.known.open("x") as f:
                f.write(record)

    def ssh(self, port, command, data=None):
        if not self.known.is_file():
            raise Gate("No verified SSH recovery key for this device")
        # OpenSSH parses -o values as ssh_config syntax even when passed as
        # one subprocess argument. Quote paths containing spaces on macOS.
        known_hosts = str(self.known).replace("\\", "\\\\").replace('"', '\\"')
        with self.forward(port) as local:
            return run(
                "ssh",
                "-F",
                "/dev/null",
                "-i",
                KEY,
                "-oIdentitiesOnly=yes",
                "-oBatchMode=yes",
                "-oConnectTimeout=5",
                "-oStrictHostKeyChecking=yes",
                "-oHostKeyAlias=" + self.device_id,
                f'-oUserKnownHostsFile="{known_hosts}"',
                "-oGlobalKnownHostsFile=/dev/null",
                "-p",
                local,
                "127.0.0.1",
                command,
                data=data,
                timeout=150,
            )
