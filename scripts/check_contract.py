"""Offline consistency checks for this repository's contract files. Sends no API request."""
from pathlib import Path
import json
import sys

import yaml
from openapi_spec_validator import validate

ROOT = Path(__file__).resolve().parents[1]


def main():
    manifest = json.loads((ROOT / "product.json").read_text())
    spec = yaml.safe_load((ROOT / "openapi.yaml").read_text())
    validate(spec)
    readme = (ROOT / "README.md").read_text()
    llms = (ROOT / "llms.txt").read_text()
    servers = [s["url"].rstrip("/") for s in spec["servers"]]
    assert manifest["base_url"].rstrip("/") in servers, "base URL differs between product.json and openapi.yaml"
    for name, ep in manifest["endpoints"].items():
        assert ep["method"].lower() in spec["paths"].get(ep["path"], {}), f"endpoint missing from openapi.yaml: {name}"
    codes = [p["code"] for p in manifest["products"]]
    declared = spec["x-products"]
    assert [p["code"] for p in declared] == codes, "product list differs between product.json and openapi.yaml"
    for product, entry in zip(manifest["products"], declared):
        assert product == entry, f"product facts differ: {product['code']}"
        for text, label in ((readme, "README.md"), (llms, "llms.txt")):
            assert f"`{product['code']}`" in text, f"{label} does not mention {product['code']}"
        if product.get("bulk"):
            row = product["bulk"]
            needle = f"| `{product['code']}` | {row['min_items']:,}–{row['max_items']:,} | {row['min_billable']:,} |" if "min_items" in row \
                else f"| `{product['code']}` | {row['bulk_minimum']:,} |"
            assert needle in readme, f"README.md limits row differs: {product['code']}"
    for client in sorted((ROOT / "examples").glob("*/*")):
        if client.suffix in {".py", ".js", ".go", ".java", ".cs", ".php", ".sh"}:
            assert manifest["base_url"] in client.read_text(), f"{client.relative_to(ROOT)} does not use the documented base URL"
    print(f"Contract checks passed for {len(codes)} product(s).")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as err:
        sys.exit(f"Contract check failed: {err}")
