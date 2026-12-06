"""Inventory installed distribution licences; metadata alone is not legal clearance."""
import importlib.metadata as md
import json
from pathlib import Path
rows=[]
for dist in md.distributions():
    m=dist.metadata
    if m["Name"].lower() in {"pip","setuptools","wheel","xplora-automated-eda","xplora"}:
        continue
    rows.append({"name":m["Name"],"version":dist.version,"license_expression":m.get("License-Expression"),"license":m.get("License"),"classifiers":[x for x in m.get_all("Classifier",[]) if x.startswith("License")],"license_files":[str(f) for f in dist.files or [] if "license" in str(f).lower()]})
Path("dependency-licenses.json").write_text(json.dumps(sorted(rows,key=lambda x:x["name"].lower()),indent=2),encoding="utf-8")
print(json.dumps([{"name":x["name"],"version":x["version"],"expression":x["license_expression"],"classifiers":x["classifiers"]} for x in rows]))
