"""Observe package-index status. A missing project does not reserve its name."""
import json
import sys
import urllib.error
import urllib.request

name, version, repo = sys.argv[1:]
results = {}
for host in ("pypi.org", "test.pypi.org"):
    try:
        with urllib.request.urlopen(f"https://{host}/pypi/{name}/json", timeout=15) as response:
            data = json.load(response)
        urls = data.get("info", {}).get("project_urls") or {}
        results[host] = {"status": "existing project", "version_exists": version in data.get("releases", {}),
                         "reported_repository_match": repo in urls.values(), "project_urls": urls}
    except urllib.error.HTTPError as error:
        results[host] = {"status": "not found (not reserved)" if error.code == 404 else "unknown",
                         "http_status": error.code}
    except (OSError, ValueError) as error:
        results[host] = {"status": "unknown", "reason": str(error)}
print(json.dumps(results, indent=2))
with open("index-observations.json", "w", encoding="utf-8") as stream:
    json.dump(results, stream, indent=2)
