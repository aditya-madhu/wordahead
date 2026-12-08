"""Document preparation and split auditing."""

import hashlib
import json
import re
from pathlib import Path
from collections import Counter

WORD = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)*")
BREAK = re.compile(r"[.!?\n]+")
POLICY = "ascii-english-v1: lowercase; internal apostrophe; hyphen separates; .!? and newline reset"
TRANS = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"'})


def tidy(text):
    text = text.translate(TRANS).replace("\r\n", "\n").replace("\r", "\n")
    # Join print line wraps within paragraphs. Keep a paragraph boundary.
    return "\n".join(
        " ".join(p.split()) for p in re.split(r"\n\s*\n", text.strip()) if p.strip()
    )


def body(text, required):
    markers = [
        list(
            re.finditer(
                rf"^\*{{3}}\s*{kind} OF (?:THE|THIS) PROJECT GUTENBERG[^\n]*",
                text,
                re.I | re.M,
            )
        )
        for kind in ("START", "END")
    ]
    start, end = markers
    if len(start) == len(end) == 1 and start[0].end() < end[0].start():
        return tidy(text[start[0].end() : end[0].start()])
    if required or start or end:
        raise ValueError("ambiguous Gutenberg markers; review this edition")
    return tidy(text)


def words(text):
    return WORD.findall(text.translate(TRANS).lower())


def digest(data):
    return hashlib.sha256(data).hexdigest()


class AmbiguousCorpus(ValueError):
    def __init__(self, issues):
        self.issues = issues
        super().__init__("; ".join(f"{i['id']}: {i['reason']}" for i in issues))


def prepare(path):
    path = Path(path)
    spec = json.loads(path.read_text(encoding="utf8"))
    docs = []
    owners = {}
    seen = set()
    issues = []
    for item in spec["works"]:
        for field in ("id", "author", "title", "url", "date", "work", "path", "split"):
            if not item.get(field):
                raise ValueError(f"missing {field}")
        split = item["split"]
        if split not in {"train", "dev", "test"}:
            raise ValueError("invalid split")
        raw = (path.parent / item["path"]).read_bytes()
        if item.get("sha256", digest(raw)) != digest(raw):
            raise ValueError(f"source checksum changed: {item['id']}")
        try:
            content = body(raw.decode("utf-8-sig"), not spec["fixture"])
        except ValueError as exc:
            issues.append(dict(id=item["id"], reason=str(exc)))
            continue
        signature = digest(" ".join(words(content)).encode())
        keys = [
            ("work", item["work"].casefold()),
            ("text", signature),
            ("title", item["author"].casefold(), item["title"].casefold()),
        ]
        if not spec["fixture"]:
            keys.append(("author", item["author"].casefold()))
        for key in keys:
            if owners.setdefault(key, split) != split:
                raise ValueError(f"split leakage: {key}")
        if signature in seen:
            continue
        seen.add(signature)
        docs.append(dict(item, text=content, content_sha=signature))
    if issues:
        raise AmbiguousCorpus(issues)
    voc = {}
    stats = {}
    for split in ("train", "dev", "test"):
        subset = [d for d in docs if d["split"] == split]
        counts = Counter(w for d in subset for w in words(d["text"]))
        if not counts:
            raise ValueError(f"empty {split} split")
        voc[split] = set(counts)
        stats[split] = dict(
            documents=len(subset),
            words=counts.total(),
            vocabulary=len(counts),
            training_token_coverage=sum(
                n for w, n in counts.items() if w in voc["train"]
            )
            / counts.total(),
        )
    return dict(
        name=spec["name"],
        fixture=spec["fixture"],
        manifest_sha=digest(path.read_bytes()),
        docs=docs,
        stats=stats,
        ambiguous=issues,
        normalization=POLICY,
    )
