"""Check the actual wheel description before upload: python scripts/check-release-metadata.py dist/*.whl."""

import re
import sys
import email
import zipfile
from pathlib import Path
from urllib.parse import unquote, urlsplit

if len(sys.argv) != 2:
    raise SystemExit("Usage: python scripts/check-release-metadata.py path/to/package.whl")

with zipfile.ZipFile(sys.argv[1]) as wheel:
    metadata_path = next(name for name in wheel.namelist() if name.endswith(".dist-info/METADATA"))
    metadata = email.message_from_bytes(wheel.read(metadata_path))
description = metadata.get_payload()
if not isinstance(description, str):
    raise SystemExit("Wheel has no plain README description")
for stale in (
    "not yet published to pypi",
    "next release under development",
    "last public release",
):
    if stale in description.casefold():
        raise SystemExit("Stale release wording in built README: " + stale)
# A standalone Unreleased section is for pending changes. A numbered
# release must not keep the Unreleased label.
versioned_unreleased = re.compile(r"^#{1,6} +v?\d+\.\d+\.\d+\b[^\n]*\bunreleased\b", re.I | re.M)
changelog = Path(__file__).resolve().parents[1] / "CHANGELOG.md"
for document, content in (("built README", description), ("changelog", changelog.read_text(encoding="utf-8"))):
    match = versioned_unreleased.search(content)
    if match:
        raise SystemExit(f"Stale release heading in {document}: {match.group()}")
prefix = "https://github.com/ola-krutrim/Krutrim-client-python/blob/main/"
links = [match.group(1) for match in re.finditer(r"\[[^\]]+\]\(([^\s)]+)\)", description)]
for link in links:
    if not link.startswith("#") and not urlsplit(link).scheme:
        raise SystemExit("Relative link in built README: " + link)
    if link.startswith(prefix):
        relative = unquote(urlsplit(link[len(prefix) :]).path)
        if not (Path(__file__).resolve().parents[1] / relative).is_file():
            raise SystemExit("Built README links to a missing repository file: " + link)
for guide in ("docs/sandbox-service.md", "docs/sandbox-migration.md"):
    if prefix + guide not in links:
        raise SystemExit("Built README is missing a correct guide link: " + guide)
print("PASS: release wording and built wheel guide links")
