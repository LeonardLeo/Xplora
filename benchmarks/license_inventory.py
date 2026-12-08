"""Collect installed third-party licence metadata and actual notice files for review."""
import hashlib
import importlib.metadata as md
import json
from pathlib import Path

rows = []
notices = Path("dependency-notices")
notices.mkdir(exist_ok=True)
excluded = {"pip", "setuptools", "wheel", "xplora-automated-eda", "xplora"}
for dist in md.distributions():
    meta = dist.metadata
    name = meta["Name"]
    if name.lower() in excluded:
        continue
    record = {"name": name, "version": dist.version,
              "license_expression": meta.get("License-Expression"),
              "license": meta.get("License"),
              "classifiers": [v for v in meta.get_all("Classifier", []) if v.startswith("License")],
              "notice_files": []}
    for source in dist.files or []:
        filename = source.name.lower()
        if not (any(word in filename for word in ("license", "licence", "copyright", "notice", "copying"))
                or "/licenses/" in str(source).lower()):
            continue
        file = dist.locate_file(source)
        if not file.is_file():
            continue
        content = file.read_bytes()
        digest = hashlib.sha256(content).hexdigest()
        target = notices / (digest + ".txt")
        target.write_bytes(content)
        record["notice_files"].append({"source": str(source), "sha256": digest, "archive": str(target)})
    record["review_required"] = not (record["license_expression"] or record["license"] or record["classifiers"]) or not record["notice_files"]
    rows.append(record)
rows.sort(key=lambda row: row["name"].lower())
Path("dependency-licenses.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
print(json.dumps([{"name": row["name"], "version": row["version"], "expression": row["license_expression"],
                   "classifiers": row["classifiers"], "notice_count": len(row["notice_files"]),
                   "review_required": row["review_required"]} for row in rows]))
