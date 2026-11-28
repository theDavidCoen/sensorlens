"""0.15.0 page and nginx vhost for tests.

The bytes live in tests/fixtures/, so a shallow clone does not need commit
34e8aa17. If a fixture is missing or does not match its sha256, the helper
tries git and then a single-commit fetch.
"""
import gzip
import hashlib
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, ".."))
INDEX_SHA = "3e79e7c947d35992396415f06f7d43a76e002b62a6278105a2bc4cef9c5cd7e9"
NGINX_SHA = "f56ee96ac82115456d8661ff1a675419b1c668ea168a76c60f2591dcc5211096"
_REV = "34e8aa17"


def _git_show(path):
    spec = _REV + ":" + path
    r = subprocess.run(["git", "-C", REPO, "show", spec], capture_output=True)
    if r.returncode == 0:
        return r.stdout
    subprocess.run(
        ["git", "-C", REPO, "fetch", "--depth", "1", "origin", _REV],
        capture_output=True,
    )
    r = subprocess.run(["git", "-C", REPO, "show", spec], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def index_v9m3():
    """Return the 0.15.0 site/index.html bytes."""
    fixture = os.path.join(HERE, "fixtures", "index-v9m3.html.gz")
    if os.path.isfile(fixture):
        data = gzip.open(fixture, "rb").read()
        if hashlib.sha256(data).hexdigest() == INDEX_SHA:
            return data
    data = _git_show("site/index.html")
    if data and hashlib.sha256(data).hexdigest() == INDEX_SHA:
        return data
    raise RuntimeError("0.15.0 site/index.html is not available")


def nginx_vhost():
    """Return the nginx vhost bytes from the 0.15.0 release."""
    fixture = os.path.join(HERE, "fixtures", "nginx-sensorlens-0.15.0")
    if os.path.isfile(fixture):
        data = open(fixture, "rb").read()
        if hashlib.sha256(data).hexdigest() == NGINX_SHA:
            return data
    data = _git_show("deploy/nginx/sensorlens")
    if data and hashlib.sha256(data).hexdigest() == NGINX_SHA:
        return data
    raise RuntimeError("0.15.0 nginx vhost is not available")
