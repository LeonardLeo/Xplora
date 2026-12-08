"""Validate the release archives and record their hashes."""
import email
import hashlib
import json
import sys
import tarfile
import zipfile
from pathlib import Path

name, version, package, assets = sys.argv[1:]
dist = Path("dist")
wheels = list(dist.glob("*.whl"))
sources = list(dist.glob("*.tar.gz"))
assert len(wheels) == len(sources) == 1
wheel, source = wheels[0], sources[0]
with zipfile.ZipFile(wheel) as archive:
    paths = archive.namelist()
    metadata = email.message_from_bytes(archive.read(next(p for p in paths if p.endswith(".dist-info/METADATA"))))
    assert metadata["Name"] == name and metadata["Version"] == version
    assert metadata["License-Expression"] == "Apache-2.0"
    for notice in ("LICENSE", "NOTICE"):
        actual = next(p for p in paths if p.endswith(".dist-info/licenses/" + notice))
        assert archive.read(actual) == Path(notice).read_bytes()
    for asset in ("workspace.js", "workspace.css"):
        assert f"{package}/{assets}/{asset}" in paths
    assert all(p.startswith(package + "/") or ".dist-info/" in p for p in paths)
    assert not any(p.endswith((".so", ".dll", ".dylib", ".whl")) for p in paths)
    with tarfile.open(source, "r:gz") as tar:
        members = {m.name.split("/", 1)[-1]: m for m in tar.getmembers() if m.isfile()}
        for notice in ("LICENSE", "NOTICE"):
            assert tar.extractfile(members[notice]).read() == Path(notice).read_bytes()
        for p in paths:
            if p.startswith(package + "/") and p.endswith((".py", ".js", ".css")):
                assert tar.extractfile(members[p]).read() == archive.read(p), p
    if package == "xplora":
        assert "eda" in metadata.get_all("Provides-Extra", [])
        assert any(r.startswith("xplora-automated-eda") and "eda" in r for r in metadata.get_all("Requires-Dist", []))
manifest = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (wheel, source)}
Path("release-sha256.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print(json.dumps(manifest, indent=2))
