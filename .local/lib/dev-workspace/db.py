import json
import os
import re
import subprocess as sp
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

def docker(*args):
    return sp.check_output(["docker", *args], text=True, stderr=sp.DEVNULL, timeout=15).strip()

def main():
    fields = {}
    for line in (Path(sys.argv[1])/".env").read_text().splitlines():
        key, _, value = line.partition("=")
        if key.strip() in ("DB_URL", "DB_USERNAME", "DB_PASSWORD"):
            value = value.strip()
            if value[:1] in ("'", '"') and value.endswith(value[0]):
                value = value[1:-1]
            fields[key.strip()] = value
    url = urlsplit(fields["DB_URL"].removeprefix("jdbc:"))
    if (url.scheme not in ("postgresql", "postgres") or url.hostname not in ("localhost","127.0.0.1")
            or not re.fullmatch(r"/[\w.-]+", url.path) or url.query or url.username):
        sys.exit("Нужен локальный URL PostgreSQL без дополнительных параметров.")
    port = str(url.port or 5432)
    env = dict(os.environ, PGHOST="127.0.0.1", PGPORT=port, PGDATABASE=url.path[1:],
               PGUSER=fields["DB_USERNAME"], PGCONNECT_TIMEOUT="3")
    for key in ("PGPASSWORD", "PGHOSTADDR", "PGSERVICE", "PGSERVICEFILE"):
        env.pop(key, None)
    password = fields["DB_PASSWORD"]
    endpoint = os.getenv("DOCKER_HOST") or docker("context", "inspect", "--format", "{{.Endpoints.docker.Host}}")
    if not endpoint.startswith("unix://") or (os.getenv("DOCKER_CONTEXT") and os.getenv("DOCKER_HOST")):
        sys.exit("Ожидается локальный Docker.")
    docker("info", "--format", "{{.ServerVersion}}")
    matches = []
    for line in docker("ps","-a","--no-trunc","--format","{{.ID}} {{.Image}} {{.State}}").splitlines():
        cid, image, status = line.split()
        if not re.search(r"(^|/)postgres(?:[:@]|$)", image):
            continue
        ports = json.loads(docker("inspect","--format","{{json .HostConfig.PortBindings}}",cid)) or {}
        if any(p["HostPort"] == port and p["HostIp"] in ("","0.0.0.0","127.0.0.1")
               for p in ports.get("5432/tcp") or []):
            matches.append((cid,status))
    if len(matches) != 1:
        sys.exit("Нет однозначного контейнера PostgreSQL для порта проекта.")
    cid, status = matches[0]
    if status == "exited":
        docker("start",cid)
    elif status != "running":
        sys.exit("Состояние контейнера не допускает автоматический запуск.")
    for _ in range(30):
        if sp.run(["pg_isready","-q","-t","1"], env=env).returncode == 0:
            # libpq reads this private RAM-backed file. No password in argv or env.
            fd = os.memfd_create("pgpass", flags=0)
            os.fchmod(fd, 0o600)
            escaped = password.replace("\\", "\\\\").replace(":", "\\:")
            os.write(fd, ("*:*:*:*:" + escaped + "\n").encode())
            os.lseek(fd, 0, os.SEEK_SET)
            env["PGPASSFILE"] = f"/proc/self/fd/{fd}"
            os.execvpe("psql", ["psql", "-X", "-w"], env)
        time.sleep(1)
    sys.exit("PostgreSQL не готов.")

try:
    main()
except (OSError, ValueError, KeyError, sp.SubprocessError):
    sys.exit("Проверьте Docker, настройки .env и доступность клиента PostgreSQL.")
