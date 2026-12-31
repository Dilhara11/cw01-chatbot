"""Day 5: final check before upload.   Run: uv run python checks/day5_check.py
Add --skip-fresh to skip the fresh-clone test while you fix links.
"""
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common import REPORT, ROOT, Checker, find_contacts, verified_contacts

c = Checker(5)


def run(*cmd, cwd=ROOT, timeout=600, env=None):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)
        return r.returncode, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)


c.section("Git")
code, top = run("git", "rev-parse", "--show-toplevel")
if not c.ok(code == 0 and Path(top) == ROOT, "this folder is its own Git repository", "run: git init"):
    c.finish()
c.ok(run("git", "status", "--porcelain")[1] == "", "everything is committed", "commit your changes")
code, url = run("git", "remote", "get-url", "origin")
c.ok(code == 0, "a GitHub remote is set")
local = run("git", "rev-parse", "HEAD")[1]
remote = run("git", "ls-remote", "origin", "HEAD", timeout=30)[1].split() if code == 0 else []
c.ok(local in remote, "your latest commit is on GitHub", "run: git push")

c.section("Private data in the repository")
secret = re.compile(r"(?i)(?:api[_-]?key|password|secret|token)\s*[=:]\s*['\"][^'\"]{6,}|ghp_\w{20,}|-----BEGIN [A-Z ]*PRIVATE")
allowed, leaks = verified_contacts(), {}
for name in run("git", "ls-files")[1].splitlines():
    p = ROOT / name
    if p.suffix not in {".py", ".md", ".txt", ".toml", ".json", ".csv", ".owl", ".yml", ".yaml", ".env"}:
        continue
    text = p.read_text(encoding="utf-8", errors="ignore")
    found = find_contacts(text) - allowed if p.parent.name != "checks" else set()
    if secret.search(text) or p.suffix == ".env":
        found.add("possible secret")
    if found:
        leaks[name] = sorted(found)[:3]
c.ok(not leaks, "no secrets, emails or unverified phone numbers", str(leaks))
emails = {e for e in run("git", "log", "--format=%ae%n%ce")[1].splitlines() if "noreply" not in e}
c.warn(not emails, f"your commits show {len(emails)} personal email address(es) publicly")

c.section("Report links (opened without logging in)")


def opens(link):
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(link, method=method, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                if "login" in r.url or "signin" in r.url.lower():
                    return link, "needs a login"
                return link, "ok"
        except urllib.error.HTTPError as e:
            error = str(e.code)
        except Exception as e:
            error = type(e).__name__
    return link, error


if c.ok(REPORT.exists(), "report/report.pdf exists"):
    from pypdf import PdfReader
    pdf = PdfReader(REPORT)
    c.ok(len(pdf.pages) <= 25, f"{len(pdf.pages)} pages (limit is 25)")
    c.ok(REPORT.stat().st_size < 20e6, f"file size is {REPORT.stat().st_size / 1e6:.1f} MB")
    links = {str(a.get_object().get("/A", {}).get("/URI")) for p in pdf.pages for a in p.get("/Annots") or []} - {"None"}
    links = sorted(x for x in links if x.startswith("http"))
    c.ok(any("github" in x or "gitlab" in x for x in links), "the report links to your repository")
    with ThreadPoolExecutor(8) as pool:
        for link, state in pool.map(opens, links):
            if state in ("403", "429"):
                c.warn(False, f"{link} blocks scripts ({state}): open it yourself in a private window")
            else:
                c.ok(state == "ok", f"{link}  ({state})", "fix the link, or make the repository public")

if "--skip-fresh" not in sys.argv and code == 0:
    c.section("Fresh copy from GitHub")
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    with tempfile.TemporaryDirectory() as tmp:
        ok = c.ok(run("git", "clone", "--depth", "1", url, "copy", cwd=tmp)[0] == 0, "repository can be cloned")
        copy = Path(tmp) / "copy"
        if ok:
            code, out = run("uv", "sync", cwd=copy, env=env)
            if c.ok(code == 0, "uv sync installs everything", out[-300:]):
                code, out = run("uv", "run", "python", "checks/day1_check.py", cwd=copy, env=env)
                c.ok(code == 0, "retrieval works in the fresh copy", out[-400:])
c.finish()
