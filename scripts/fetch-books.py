"""Restore exactly the three recorded GITenberg editions; verify before writing."""

import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

root = Path(__file__).resolve().parents[1] / "data"
for work in json.loads((root / "gutenberg.json").read_text())["works"]:
    target = root / work["path"]
    if target.exists():
        if hashlib.sha256(target.read_bytes()).hexdigest() != work["sha256"]:
            raise SystemExit(
                f"Existing {target} has a different checksum; inspect it first."
            )
        print(f"Verified {work['title']}")
        continue
    url = (
        work["mirror"]
        .replace("github.com/", "raw.githubusercontent.com/")
        .replace("/blob/", "/")
    )
    with urlopen(url, timeout=60) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != work["sha256"]:
        raise SystemExit(f"Edition changed: {work['title']}; see data/gutenberg.json")
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(data)
    print(f"Restored {work['title']}")
