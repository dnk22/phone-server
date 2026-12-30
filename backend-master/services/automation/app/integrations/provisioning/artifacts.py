import base64
import hashlib
import io
import json
import os
import re
import subprocess
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
HOME = Path.home()
CACHE = Path(
    os.getenv(
        "PHONE_PROVISION_DIR",
        HOME / "Library/Application Support/PhoneServer/provision",
    )
)
KEY = Path(os.getenv("PHONE_OPERATOR_KEY", HOME / ".ssh/id_ed25519"))
CERT = CACHE.parent / "v2/master.crt"
INSTALLER = ROOT / "deploy/device-agent/termux"
SIGNER = "228fb2cfe90831c1499ec3ccaf61e96e8e1ce70766b9474672ce427334d41c42"
APKS = {
    "com.termux_1002.apk": "e6265a57eb5ca363808488e3b01955958bed93bc0c8a0d281849b363b11027ec",
    "com.termux.boot_1000.apk": "6f7cf9b94f539d3efd4af3544ff819947b49395275d8cfa7e5f80de14f3d9cf8",
    "com.termux.widget_1001.apk": "45fb3f56a7248cb8e14b24b478357e340c63d6cfabb87ff5be94b667ad1688d6",
}
WHEEL = "websockets-16.0-py3-none-any.whl"
PIN = "1637db62fad1dc833276dded54215f2c7fa46912301a24bd94d45d46a011ceec"
DISCOVERY_WHEELS = {
    "zeroconf-0.154.1-py3-none-any.whl": "1379c453768a14987db74e541c4468019d961534cb5edbf0f1599da3c8220b93",
    "ifaddr-0.2.0-py3-none-any.whl": "085e0305cfe6f16ab12d72e2024030f5d52674afad6911bb1eee207177b8a748",
}


def run(*args, data=None, timeout=15):
    return (
        subprocess.run(
            args, input=data or b"", capture_output=True, check=True, timeout=timeout
        )
        .stdout.decode()
        .strip()
    )


def digest(data):
    return hashlib.sha256(data).hexdigest()


def operator():
    public = run("ssh-keygen", "-y", "-P", "", "-f", KEY)
    key = " ".join(public.split()[:2])
    if not re.fullmatch(r"ssh-ed25519 [A-Za-z0-9+/=]+", key):
        raise ValueError()
    return key


def release():
    return digest((INSTALLER / "sources.json").read_bytes())


def verify_apks():
    signer = os.getenv(
        "APKSIGNER", HOME / "Library/Android/sdk/build-tools/36.0.0/apksigner"
    )
    for name, expected in APKS.items():
        path = CACHE / name
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != expected:
                raise ValueError()
        if "SHA-256 digest: " + SIGNER not in run(
            signer, "verify", "--print-certs", path, timeout=45
        ):
            raise ValueError()


def bundle(expected, token=None):
    manifest = (INSTALLER / "sources.json").read_bytes()
    if digest(manifest) != expected:
        raise ValueError()
    contents = {}
    for name, pin in json.loads(manifest).items():
        value = (ROOT / name).read_bytes()
        if digest(value) != pin:
            raise ValueError()
        contents[name] = value
    contents[WHEEL] = (CACHE / WHEEL).read_bytes()
    if digest(contents[WHEEL]) != PIN:
        raise ValueError()
    available = [(CACHE / name).is_file() for name in DISCOVERY_WHEELS]
    if all(available):
        for name, expected_hash in DISCOVERY_WHEELS.items():
            value = (CACHE / name).read_bytes()
            if digest(value) != expected_hash:
                raise ValueError("Unreviewed discovery wheel")
            contents[name] = value
    elif any(available):
        raise ValueError("Incomplete optional discovery wheel set")
    if token:
        from app.core.config import get_settings
        profile_path = get_settings().PHONE_MASTER_PROFILE_PATH
        if profile_path:
            p = Path(profile_path)
            if not p.is_absolute() or p.is_symlink() or not p.is_file() or p.stat().st_size > 4096:
                raise ValueError("Invalid approved Master profile")
            profile = json.loads(p.read_bytes())
            if set(profile) != {"version", "master_id", "public_key"} or type(profile["version"]) is not int or profile["version"] != 1:
                raise ValueError("Invalid Master profile")
            key = profile["public_key"]
            if not isinstance(key, str) or not re.fullmatch(r"ssh-ed25519 [A-Za-z0-9+/]+={0,2}", key):
                raise ValueError("Invalid Master public key")
            blob = base64.b64decode(key.split()[1], validate=True)
            if len(blob) != 51 or blob[:19] != b"\x00\x00\x00\x0bssh-ed25519\x00\x00\x00\x20" or profile["master_id"] != "sha256:" + digest(blob):
                raise ValueError("Master profile key mismatch")
            contents["master-profile.json"] = json.dumps(profile).encode()
        contents["operator.pub"] = operator().encode() + b"\n"
        contents["master.crt"] = CERT.read_bytes()
        if not re.fullmatch(
            rb"-----BEGIN CERTIFICATE-----[A-Za-z0-9+/=\r\n]+-----END CERTIFICATE-----\s*",
            contents["master.crt"],
        ):
            raise ValueError()
        contents["enrollment"] = token.encode()
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w") as archive:
        for name, data in contents.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = 0o600
            archive.addfile(info, io.BytesIO(data))
    return stream.getvalue()
