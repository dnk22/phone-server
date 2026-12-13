"""Readiness and logical archives for the dedicated local Phone Server cluster."""
import argparse
import getpass
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAC = sys.platform == "darwin"
STATE = Path.home() / ("Library/Application Support/PhoneServer" if MAC else ".local/share/phone-server")
BIN = Path(os.getenv("PG_BIN", "/Applications/Postgres.app/Contents/Versions/19/bin" if MAC else ""))
PORT = os.getenv("PGPORT", "5433")
DEV = os.getenv("DB_DEV", "phone_server_dev")
TEST = os.getenv("DB_TEST", "phone_server_test")


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def connection():
    # Do not inherit PGHOSTADDR, PGSERVICE or other libpq destination overrides.
    env = {k: v for k, v in os.environ.items() if not k.startswith("PG")}
    env.update(PGHOST="127.0.0.1", PGPORT=PORT, PGDATABASE="postgres",
               PGUSER=os.getenv("DB_ADMIN", getpass.getuser()), PGCONNECT_TIMEOUT="5")
    if "PGPASSFILE" in os.environ:
        env["PGPASSFILE"] = os.environ["PGPASSFILE"]
    elif MAC and (STATE / "postgresapp.pgpass").exists():
        env["PGPASSFILE"] = str(STATE / "postgresapp.pgpass")
    return env


def run(tool, *args, output=subprocess.PIPE):
    return subprocess.run([BIN / tool, *args], env=connection(), stdout=output,
                          check=True, text=True).stdout


def sql(query):
    return run("psql", "-XAtw", "-v", "ON_ERROR_STOP=1", "-c", query).strip()


def check():
    require(PORT.isdecimal() and 1024 <= int(PORT) <= 65535 and int(PORT) != 5432,
            "Expected a dedicated port other than 5432")
    require(DEV != TEST and all(re.fullmatch("[a-z][a-z0-9_]{0,62}", name)
                                for name in (DEV, TEST)), "Invalid dev/test database names")
    run("pg_isready", "-q", "-t", "5")
    identity = sql("""SELECT current_setting('cluster_name'), current_setting('listen_addresses'),
                      inet_server_addr(), inet_server_port()""")
    require(identity == f"phone-server|127.0.0.1|127.0.0.1|{PORT}", "Unexpected PostgreSQL cluster")
    count = sql(f"""SELECT count(*) FROM pg_database JOIN pg_roles ON datdba = pg_roles.oid
                    WHERE datname IN ('{DEV}', '{TEST}') AND rolname = 'phone_server'
                    AND rolcanlogin AND NOT (rolsuper OR rolcreatedb OR rolcreaterole)""")
    require(count == "2", "Unexpected database ownership or role privileges")


def archive(action):
    name = os.getenv("DB_NAME", DEV)
    require(name in (DEV, TEST), "Unknown source database")
    if "DB_ARCHIVE" not in os.environ:
        require(action == "backup", "Set DB_ARCHIVE for restore")
        STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = Path(os.getenv("DB_ARCHIVE", STATE / f"{name}-{time.time_ns()}.dump")).expanduser()
    require(path.is_absolute() and path.resolve() == path and not path.is_relative_to(ROOT)
            and path.parent.stat().st_uid == os.getuid() and not path.parent.stat().st_mode & 0o077,
            "Use a private directory outside Git without symlinks")
    data = Path(sql("SHOW data_directory")).resolve()
    require(not path.is_relative_to(data), "Keep archives outside PGDATA")
    if action == "backup":
        with path.open("xb") as out:
            run("pg_dump", "-w", "-Fc", "-d", name, output=out)
        run("pg_restore", "--list", path)
        print(path)
        return
    target = os.getenv("RESTORE_DB", "")
    require(path.is_file() and re.fullmatch("phone_server_restore_[a-z0-9_]{1,40}", target)
            and target not in (DEV, TEST), "Use a trusted dump and fresh phone_server_restore_* DB")
    run("pg_restore", "--list", path)
    run("createdb", "-w", "-O", "phone_server", target)
    sql(f'REVOKE ALL ON DATABASE "{target}" FROM PUBLIC')
    run("pg_restore", "-w", "--single-transaction", "--no-owner", "--no-acl",
        "--role=phone_server", "-d", target, path)
    print("Restored", target)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["status", "backup", "restore"])
    args = parser.parse_args()
    try:
        check()
        if args.action == "status":
            print(f"phone-server ready at 127.0.0.1:{PORT}", sql("SHOW data_directory"),
                  sql("SHOW server_version"))
        else:
            archive(args.action)
    except (OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Database operation failed: {error}")
