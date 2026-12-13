"""Manage only a marked, user-owned Phone Server PostgreSQL cluster on macOS."""

import os
import plistlib
import re
import shutil
import socket
import subprocess as sp
import sys
import time
from pathlib import Path

os.umask(0o077)
HERE = Path(__file__).resolve().parent
HOME = Path.home()
ROOT = HOME / "Library/Application Support/PhoneServer"
DATA = Path(os.getenv("PGDATA", ROOT / "data")).expanduser()
LOG = Path(os.getenv("DB_LOG_DIR", ROOT / "logs")).expanduser()
BIN = Path(os.getenv("PG_BIN", "/Library/PostgreSQL/19/bin"))
PORT = int(os.getenv("PGPORT", "5433"))
LABEL = os.getenv("DB_SERVICE", "phone-server-postgresql")
DEV = os.getenv("DB_DEV", "phone_server_dev")
TEST = os.getenv("DB_TEST", "phone_server_test")
PLIST = HOME / "Library/LaunchAgents" / (LABEL + ".plist")
DOMAIN = f"gui/{os.getuid()}"
JOB = f"{DOMAIN}/{LABEL}"
MARK = DATA / "phone-server.id"
ENV = {k: v for k, v in os.environ.items() if not k.startswith("PG")}
ENV.update(LC_ALL="C", PGCONNECT_TIMEOUT="5")


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def run(*args, check=True):
    return sp.run(args, env=ENV, text=True, stdout=sp.PIPE, check=check)


def private(path):
    require(path.is_absolute() and path.resolve() == path and
            not path.is_relative_to(HERE.parents[1]) and path != HOME,
            f"Unsafe path: {path}")
    if path.exists():
        require(path.is_dir() and path.stat().st_uid == os.getuid()
                and not path.stat().st_mode & 0o077, f"Expected private owned directory: {path}")


def available():
    with socket.socket() as probe:
        try:
            # Match PostgreSQL on restart when old connections remain in TIME_WAIT.
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            probe.bind(("127.0.0.1", PORT))
            probe.listen()
        except OSError:
            sys.exit(f"Port {PORT} unavailable. No process was stopped.")


def system_id():
    info = run(BIN / "pg_controldata", DATA).stdout
    match = re.search(r"Database system identifier:\s+(\d+)", info)
    require(match, "Could not read PostgreSQL system identifier")
    return match[1]


def initialize():
    available()
    DATA.mkdir(parents=True, exist_ok=True)
    run(BIN / "initdb", "-D", DATA, "--encoding=UTF8", "--locale=C",
        "--auth-local=peer", "--auth-host=scram-sha-256")
    with (DATA / "postgresql.conf").open("a") as conf:
        conf.write((HERE / "postgresql.conf.in").read_text().format(
            port=PORT, socket_dir=str(DATA).replace("'", "''")))
    shutil.copyfile(HERE / "pg_hba.conf", DATA / "pg_hba.conf")
    MARK.write_text(system_id() + "\n")


def setting(key):
    return run(BIN / "postgres", "-D", DATA, "-C", key).stdout.strip()


def agent():
    # Seven rotating weekday files. PostgreSQL owns log rotation.
    args = [str(BIN / "postgres"), "-D", str(DATA)]
    for option in ("cluster_name=phone-server", "logging_collector=on",
                   f"log_directory={LOG}", "log_filename=postgres-%a.log",
                   "log_rotation_age=1d", "log_rotation_size=0", "log_truncate_on_rotation=on"):
        args.extend(["-c", option])
    return dict(Label=LABEL, ProgramArguments=args, RunAtLoad=True, KeepAlive=False)


def job():
    result = sp.run(["launchctl", "print", JOB], capture_output=True, text=True)
    if result.returncode:
        return False, None
    lines = [line.strip() for line in result.stdout.splitlines()]
    require(f"path = {PLIST}" in lines and str(DATA) in lines, "Foreign launchd job")
    pid = next((line[6:] for line in lines if line.startswith("pid = ")), None)
    return True, pid


def sql(db, statement):
    return run(BIN / "psql", "-XAtw", "-v", "ON_ERROR_STOP=1", "-d", db,
               "-c", statement).stdout.strip()


def ready():
    _, pid = job()
    if not pid or not (DATA / "postmaster.pid").exists():
        return False
    lines = (DATA / "postmaster.pid").read_text().splitlines()
    require(len(lines) >= 4 and lines[:2] == [pid, str(DATA)] and lines[3] == str(PORT),
            "PID, data or port mismatch")
    if run(BIN / "pg_isready", "-q", "-h", "127.0.0.1", "-d", "postgres", check=False).returncode:
        return False
    actual = sql("postgres", """SELECT system_identifier, current_setting('data_directory'),
        current_setting('port'), current_setting('listen_addresses'), current_setting('cluster_name')
        FROM pg_control_system()""")
    require(actual == f"{MARK.read_text().strip()}|{DATA}|{PORT}|127.0.0.1|phone-server",
            "Unexpected running instance")
    return True


def start():
    if ready():
        return
    require(not (DATA / "postmaster.pid").exists(), "Unmanaged or starting PostgreSQL")
    available()
    if job()[0]:
        run("launchctl", "kickstart", JOB)
    else:
        run("launchctl", "bootstrap", DOMAIN, PLIST)
    for _ in range(60):
        time.sleep(.25)
        if ready():
            return
    sys.exit(f"PostgreSQL did not become ready. Check {LOG}")


def stop():
    if not job()[1] and not (DATA / "postmaster.pid").exists():
        return
    require(ready(), "Refusing to stop an unidentified instance")
    run(BIN / "pg_ctl", "-D", DATA, "stop", "-m", "fast", "-w")


def provision():
    role = sql("postgres", """SELECT rolcanlogin AND NOT (rolsuper OR rolcreatedb OR
        rolcreaterole OR rolreplication OR rolbypassrls) AND rolpassword IS NOT NULL AND rolpassword LIKE 'SCRAM-SHA-256$%'
        FROM pg_authid WHERE rolname='phone_server'""")
    if not role:
        sp.run([BIN / "createuser", "-P", "-S", "-D", "-R", "phone_server"], env=ENV, check=True)
        require(sql("postgres", "SELECT rolpassword LIKE 'SCRAM-SHA-256$%' FROM pg_authid "
                    "WHERE rolname='phone_server'") == "t", "SCRAM password required")
    else:
        require(role == "t", "Unexpected phone_server role privileges or password")
    for name in (DEV, TEST):
        owner = sql("postgres", f"SELECT pg_get_userbyid(datdba), pg_encoding_to_char(encoding) "
                    f"FROM pg_database WHERE datname='{name}'")
        if not owner:
            run(BIN / "createdb", "-O", "phone_server", name)
            sql("postgres", f'REVOKE ALL ON DATABASE "{name}" FROM PUBLIC')
        else:
            require(owner == "phone_server|UTF8", f"Unexpected owner or encoding for {name}")


def archive(action):
    name = os.getenv("DB_NAME", DEV)
    require(name in (DEV, TEST), "Unknown source database")
    path = Path(os.environ.get("DB_ARCHIVE", ROOT / f"{name}-{time.time_ns()}.dump")).expanduser()
    private(path.parent)
    require(not path.is_relative_to(DATA), "Keep archives outside PGDATA")
    if action == "backup":
        with path.open("xb") as out:
            sp.run([BIN / "pg_dump", "-Fc", "-d", name], env=ENV, stdout=out, check=True)
        print(path)
        return
    target = os.getenv("RESTORE_DB", "")
    require("DB_ARCHIVE" in os.environ and path.is_file() and not path.is_symlink()
            and re.fullmatch(r"phone_server_restore_[a-z0-9_]{1,40}", target)
            and target not in (DEV, TEST), "Specify DB_ARCHIVE and a fresh phone_server_restore_* DB")
    run(BIN / "pg_restore", "--list", path)
    run(BIN / "createdb", "-O", "phone_server", target)
    sql("postgres", f'REVOKE ALL ON DATABASE "{target}" FROM PUBLIC')
    run(BIN / "pg_restore", "--single-transaction", "--no-owner", "--no-acl",
        "--role=phone_server", "-d", target, path)
    print("Restored", target)


def main(action):
    require(sys.platform == "darwin" and os.getuid() != 0, "Use a macOS login account")
    require(BIN.is_absolute() and 1024 <= PORT <= 65535 and PORT != 5432, "Unsafe port or binary path")
    require(re.fullmatch(r"[a-zA-Z0-9.-]*phone-server[a-zA-Z0-9.-]*", LABEL), "Unsafe service label")
    require(DEV != TEST and all(re.fullmatch("[a-z][a-z0-9_]{0,62}", n)
            and n not in ("postgres", "template0", "template1") for n in (DEV, TEST)), "Unsafe database names")
    private(DATA)
    private(LOG)
    require(not LOG.is_relative_to(DATA) and not DATA.is_relative_to(LOG),
            "Separate log and data directories required")
    require(not PLIST.is_symlink(), "Unsafe service path")
    if PLIST.exists():
        require(plistlib.loads(PLIST.read_bytes()) == agent(), "Existing service definition differs")
    elif action != "init" or job()[0]:
        sys.exit("Missing dedicated plist or conflicting service. Check db-init.")
    if action == "init" and (not DATA.exists() or not any(DATA.iterdir())):
        require(not PLIST.exists(), "Service already installed but data missing. Check storage.")
        initialize()
    require(MARK.is_file() and not MARK.is_symlink() and MARK.read_text().strip() == system_id(),
            "Unmarked or unrelated PGDATA, refusing automatic adoption")
    major = (DATA / "PG_VERSION").read_text().strip()
    require(run(BIN / "postgres", "--version").stdout.split()[-1].split(".")[0] == major,
            "PostgreSQL major version mismatch")
    for key, expected in {"port": str(PORT), "listen_addresses": "127.0.0.1",
                          "password_encryption": "scram-sha-256", "data_directory": str(DATA),
                          "hba_file": str(DATA / "pg_hba.conf")}.items():
        require(setting(key) == expected, f"Unexpected {key}")
    rules = [line.split("#")[0].split() for line in (DATA / "pg_hba.conf").read_text().splitlines()]
    require(all(not r or (r[0] == "local" and r[-1] == "peer") or
                (r[0] == "host" and r[-1] == "scram-sha-256") for r in rules), "Unsafe HBA rules")
    sock = Path(setting("unix_socket_directories"))
    private(sock)
    require(sock in (DATA, DATA.parent) and "," not in str(sock), "Unexpected socket location")
    ENV.update(PGHOST=str(sock), PGPORT=str(PORT), PGDATABASE="postgres")
    if action == "init":
        if not ready():
            available()
        LOG.mkdir(parents=True, exist_ok=True)
        if not PLIST.exists():
            PLIST.parent.mkdir(parents=True, exist_ok=True)
            with PLIST.open("xb") as out:
                plistlib.dump(agent(), out)
        start()
        provision()
    elif action in ("start", "stop", "restart"):
        if action != "start":
            stop()
        if action != "stop":
            start()
    elif action in ("backup", "restore"):
        require(ready(), "Database unavailable")
        archive(action)
        return
    loaded, pid = job()
    ok = ready()
    print(f"{LABEL} loaded={loaded} pid={pid} 127.0.0.1:{PORT} PGDATA={DATA} ready={ok}")
    require(not ok if action == "stop" else ok, "Unexpected database state")


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except (OSError, sp.CalledProcessError) as exc:
        sys.exit(str(exc))
