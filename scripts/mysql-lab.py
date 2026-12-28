"""Windows-only InnoDB drill. Creates a new private instance, never accepts a target database."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import secrets
import subprocess
import tempfile
import threading
import time


def verify(binary, tmp, extra=None):
    server = binary / "mysqld.exe"
    client = binary / "mysql.exe"
    data = tmp / "data"
    channel = "skills_" + secrets.token_hex(16)
    secret = "Aa1!" + secrets.token_hex(24)
    auth = tmp / "client.ini"
    init = tmp / "bootstrap.sql"
    auth.write_text("[client]\npassword=" + secret + "\n", encoding="ascii")
    init.write_text(
        f"CREATE USER 'drill'@'localhost' IDENTIFIED BY '{secret}';\n"
        "GRANT SHUTDOWN ON *.* TO 'drill'@'localhost';\n"
        "CREATE DATABASE drill;\n"
        "GRANT SELECT, INSERT, UPDATE, CREATE ON drill.* TO 'drill'@'localhost';\n", encoding="ascii")
    env = {k: v for k, v in os.environ.items() if k.upper() in {"SYSTEMROOT", "WINDIR"}}
    env.update(TEMP=str(tmp), TMP=str(tmp), MYSQL_TEST_LOGIN_FILE=str(tmp / "unused"))
    opts = dict(cwd=tmp, env=env, creationflags=subprocess.CREATE_NO_WINDOW)
    flags = [server, "--no-defaults", f"--basedir={binary.parent}", f"--datadir={data}",
             f"--tmpdir={tmp}", f"--log-error={tmp / 'instance.log'}", f"--pid-file={tmp / 'instance.pid'}",
             "--skip-networking", "--mysqlx=OFF", "--skip-log-bin", "--secure-file-priv=NULL",
             "--innodb-buffer-pool-size=32M"]
    subprocess.run([*flags, "--initialize"], **opts, check=True, timeout=120, capture_output=True)
    instance = subprocess.Popen([*flags, "--shared-memory", "--shared-memory-base-name=" + channel,
                                 f"--init-file={init}"], **opts, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    session = [client, f"--defaults-file={auth}", "--protocol=MEMORY", "--host=localhost",
               "--shared-memory-base-name=" + channel, "--user=drill", "--batch",
               "--raw", "--skip-column-names", "--connect-timeout=2", "--database=drill"]

    def request(query):
        if instance.poll() is not None:
            raise RuntimeError("isolated server stopped")
        return subprocess.run(session, input=query.encode(), **opts, timeout=15, capture_output=True)

    def sql(query):
        result = request(query)
        if result.returncode:
            raise RuntimeError("local SQL operation failed")
        return result.stdout.decode("utf8").strip()

    ready = False
    try:
        for _ in range(60):
            out = request("SELECT @@datadir, @@skip_networking, VERSION();")
            if not out.returncode:
                actual, network, version = out.stdout.decode().strip().split("\t")
                if Path(actual).resolve() != data.resolve() or network != "1" or not version.startswith("8."):
                    raise RuntimeError("unexpected instance identity")
                ready = True
                break
            time.sleep(0.2)
        if not ready:
            raise RuntimeError("private shared memory not ready")
        sql("CREATE TABLE stock(id INT PRIMARY KEY, qty INT NOT NULL CHECK(qty>=0)) ENGINE=InnoDB;"
            "CREATE TABLE receipt(k INT PRIMARY KEY) ENGINE=InnoDB; INSERT INTO stock VALUES(1,5);")
        gate = threading.Barrier(2, timeout=8)

        def take(key):
            gate.wait()
            return sql("START TRANSACTION; UPDATE stock SET qty=qty-4 WHERE id=1 AND qty>=4;"
                       "SET @n=ROW_COUNT(); INSERT INTO receipt SELECT " + str(key) +
                       " WHERE @n=1; COMMIT; SELECT @n;")

        with ThreadPoolExecutor(2) as pool:
            if sorted(pool.map(take, [10, 20])) != ["0", "1"]:
                raise RuntimeError("conditional update race")
        failed = request("START TRANSACTION; UPDATE stock SET qty=qty-1 WHERE id=1;"
                         "INSERT INTO receipt SELECT k FROM receipt; COMMIT;")
        if not failed.returncode or b"1062" not in failed.stderr:
            raise RuntimeError("expected duplicate receipt rejection")
        snapshot = sql("SELECT qty,(SELECT COUNT(*) FROM receipt) FROM stock;")
        if snapshot != "1\t1":
            raise RuntimeError("unexpected committed state")
        if extra:
            extra(sql, session, env)
    finally:
        try:
            if ready and instance.poll() is None:
                request("SHUTDOWN;")
                instance.wait(timeout=25)
        finally:
            if instance.poll() is None:
                instance.terminate()
                instance.wait(timeout=15)
    if instance.returncode:
        raise RuntimeError("unclean shutdown")
    return version


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mysql-bin", required=True, type=Path, help="trusted Windows MySQL 8.0 bin directory")
    args = parser.parse_args()
    if os.name != "nt":
        parser.error("Windows shared memory transport required")
    with tempfile.TemporaryDirectory(prefix="skills-db-") as directory:
        version = verify(args.mysql_bin.resolve(strict=True), Path(directory).resolve())
    print("PASS MySQL", version, "network disabled, race, duplicate, disconnect rollback, shutdown")
