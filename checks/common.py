"""Shared helpers for the daily checks. You do not run this file."""
import csv
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DOCS = ROOT / "data" / "docs"
CHUNKS = ROOT / "data" / "index" / "chunks.json"
INDEX = ROOT / "data" / "index" / "faiss.index"
CONTACTS = ROOT / "data" / "verified_contacts.csv"
OWL = ROOT / "ontology" / "counselling.owl"
EVAL = ROOT / "eval"
EVIDENCE = ROOT / "evidence"
REPORT = ROOT / "report" / "report.pdf"

AREAS = {"academic", "exam", "wellbeing", "support"}
TYPES = {"institutional", "general"}
FIELDS = ["Title", "Source", "URL", "Accessed", "Type", "Area", "Applies to"]


class Checker:
    """Collects PASS / FAIL / WARN lines and ends with one clear verdict."""

    def __init__(self, day):
        self.day, self.failed, self.warned, self.passed = day, 0, 0, 0
        print(f"\n===== DAY {day} CHECK =====")

    def section(self, title):
        print(f"\n-- {title}")

    def ok(self, condition, message, fix=""):
        if condition:
            self.passed += 1
            print(f"  PASS  {message}")
        else:
            self.failed += 1
            print(f"  FAIL  {message}")
            if fix:
                print(f"        FIX: {fix}")
        return bool(condition)

    def warn(self, condition, message):
        if not condition:
            self.warned += 1
            print(f"  WARN  {message}")

    def finish(self):
        print(f"\n{self.passed} passed, {self.failed} failed, {self.warned} warnings")
        if self.failed:
            print(f"RESULT: DAY {self.day} NOT DONE. Fix the first FAIL, then run this again.")
            sys.exit(1)
        print(f"RESULT: DAY {self.day} DONE. Now tick the manual checks in the plan.")
        sys.exit(0)


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_doc(path):
    """Split a knowledge-base file into its header fields and its body."""
    head, _, body = path.read_text(encoding="utf-8").replace("\r\n", "\n").partition("\n\n")
    meta = {}
    for line in head.splitlines():
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip()] = value.strip()
    return meta, body.strip()


def load_docs():
    return {p.stem: read_doc(p) for p in sorted(DOCS.glob("*.txt"))}


PHONE = re.compile(r"(?<![\d/])(?:\+94|0)(?:[\s-]?\d){9}(?!\d)")
SHORT = re.compile(r"(?<![\d/.-])(1926|1333|1990|119|118)(?![\d/-])")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def norm(contact):
    """0112 635 268, 011-2635268 and +94112635268 all become the same text."""
    contact = contact.strip().lower()
    if "@" in contact:
        return contact
    digits = re.sub(r"\D", "", contact)
    if digits.startswith("94") and len(digits) == 11:
        digits = "0" + digits[2:]
    return digits


def find_contacts(text):
    found = {norm(m.group()) for m in PHONE.finditer(text)}
    found |= {m.group().lower() for m in EMAIL.finditer(text)}
    if re.search(r"call|dial|phone|helpline|hotline|line|sms|text", text, re.I):
        found |= {m.group(1) for m in SHORT.finditer(text)}
    return found


def verified_contacts():
    """Contacts count only if they have a source and a verification date."""
    if not CONTACTS.exists():
        return set()
    with CONTACTS.open(encoding="utf-8-sig", newline="") as f:
        return {norm(r["contact"]) for r in csv.DictReader(f)
                if r.get("contact") and (r.get("source") or "").strip()
                and (r.get("verified_on") or "").strip()}


def image_size(path):
    data = path.read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return w, h
            i += 2 + struct.unpack(">H", data[i + 2:i + 4])[0]
    return (0, 0)


def check_evidence(c, codes):
    c.section("Screenshots")
    for code in codes:
        files = [p for ext in ("png", "jpg", "jpeg")
                 for p in EVIDENCE.glob(f"{code}*.{ext}")
                 if not p.stem[len(code):len(code) + 1].isdigit()]
        good = [p for p in files if image_size(p)[0] >= 600]
        c.ok(good, f"{code} screenshot saved and at least 600 px wide",
             f"save a real screenshot as evidence/{code}_something.png")


def fingerprint():
    """One hash of everything that changes answers. app.py (UI only) is left out."""
    h = hashlib.sha256()
    files = sorted((ROOT / "src").glob("*.py")) + sorted(DOCS.glob("*.txt"))
    for p in files + [CHUNKS, OWL]:
        if p.exists():
            h.update(p.name.encode() + b"\0" + p.read_bytes())
    return h.hexdigest()[:16]
