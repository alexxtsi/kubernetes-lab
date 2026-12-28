"""Run with python3 check-configmaps.py (requires Helm and PyYAML)."""
from pathlib import Path
import subprocess
import tempfile

import yaml

ROOT = Path(__file__).resolve().parent
CHART = ROOT / "openresty-alex"


def render(chart=CHART, *args):
    output = subprocess.check_output(
        ["helm", "template", "app", str(chart), *map(str, args)], text=True
    )
    return {doc["metadata"]["name"]: doc for doc in yaml.safe_load_all(output) if doc}



# Select by kind as the Ingress and Deployment share a name.
def deployment_annotations(*args):
    output = subprocess.check_output(
        ["helm", "template", "app", str(CHART), "--show-only",
         "templates/deployment.yaml", *map(str, args)], text=True
    )
    return yaml.safe_load(output)["spec"]["template"]["metadata"]["annotations"]


previous = render(ROOT.parent / "03-networking/openresty-alex")
defaults = render()
for suffix in ("conf", "html"):
    name = f"app-openresty-alex-{suffix}"
    assert defaults[name]["data"] == previous[name]["data"], name

args = ("-f", ROOT / "my-values.yaml")
local = render(CHART, *args)
assert "Hello from step 04!" in local["alexs-app-html"]["data"]["index.html"]
assert "50x.html" in local["alexs-app-html"]["data"]
base = deployment_annotations(*args)
with tempfile.TemporaryDirectory() as directory:
    override = Path(directory) / "values.yaml"
    for field, value, changed, unchanged in (
        ("server", local["alexs-app-conf"]["data"]["default.conf"] + "\n# updated\n", "checksum/config", "checksum/html"),
        ("html", {"index.html": "<h1>Updated</h1>\n"}, "checksum/html", "checksum/config"),
    ):
        override.write_text(yaml.safe_dump({"config": {field: value}, "application": {"podAnnotations": {"example": "preserved"}}}))
        updated = deployment_annotations(*args, "-f", override)
        assert updated[changed] != base[changed], changed
        assert updated[unchanged] == base[unchanged], unchanged
        assert updated["example"] == "preserved"

output = subprocess.check_output(
    ["helm", "template", "app", str(CHART), *map(str, args),
     "--show-only", "templates/deployment.yaml"], text=True
)
pod = yaml.safe_load(output)["spec"]["template"]["spec"]
for volume in pod["volumes"]:
    assert volume["configMap"]["name"] in local
assert {mount["name"] for mount in pod["containers"][0]["volumeMounts"]} == {volume["name"] for volume in pod["volumes"]}
print("ConfigMap checks passed.")
