"""WA Lookup API example: single, batch, bulk.

Usage:
  export WALOOKUP_API_KEY=sk_your_api_key
  MODE=single python3 client.py

Environment: MODE (single, batch, bulk), SERVICE_TYPE, IDENTIFIER, IDENTIFIERS (comma
separated), FILE, COUNTRY, TASK_ID (resume polling), API_BASE_URL.
Only the Python standard library is used.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid

BASE = os.environ.get("API_BASE_URL", "https://api.walookup.com").rstrip("/")
KEY = os.environ.get("WALOOKUP_API_KEY", "")
MODE = os.environ.get("MODE", "single")
DEFAULT_SERVICE = {"single": "ws_profile", "batch": "ws_profile", "bulk": "ws_profile_batch"}


def call(method, path, body=None, form=None, timeout=330):
    headers = {"X-API-Key": KEY}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    if form is not None:
        boundary = uuid.uuid4().hex
        parts = []
        for name, value in form:  # order matters: country must come before file
            if isinstance(value, tuple):
                filename, content = value
                parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{filename}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode() + content + b"\r\n")
            else:
                parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
        data = b"".join(parts) + f"--{boundary}--\r\n".encode()
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as err:
        payload = json.load(err)
        raise SystemExit(f"HTTP {err.code}: code={payload.get('code')} msg={payload.get('msg')}")


def main():
    if not KEY:
        sys.exit("Set WALOOKUP_API_KEY first.")
    if MODE not in DEFAULT_SERVICE:
        sys.exit(f"MODE must be one of: {', '.join(DEFAULT_SERVICE)}")
    service = os.environ.get("SERVICE_TYPE", DEFAULT_SERVICE[MODE])
    if MODE == "single":
        result = call("POST", "/api/v1/check", {"service_type": service, "identifier": os.environ.get("IDENTIFIER", "+12025550101")}, timeout=60)
    elif MODE == "batch":
        ids = os.environ.get("IDENTIFIERS", "+12025550101,+12025550102,+12025550103").split(",")
        result = call("POST", "/api/v1/batch-check", {"service_type": service, "identifiers": ids})
    elif MODE == "image":
        path = os.environ.get("FILE", "portrait.jpg")
        with open(path, "rb") as fh:
            result = call("POST", "/api/v1/image/profile", form=[("service_type", service), ("file", (os.path.basename(path), fh.read()))], timeout=60)
    else:
        task_id = os.environ.get("TASK_ID")
        if not task_id:
            path = os.environ.get("FILE", "../numbers.txt")
            form = [("service_type", service)]
            country = os.environ.get("COUNTRY", "US")
            if country:
                form.append(("country", country))
            with open(path, "rb") as fh:
                form.append(("file", (os.path.basename(path), fh.read())))
            task = call("POST", "/api/v1/bulk-tasks", form=form)
            task_id = task["data"]["id"]
            print("task id:", task_id, file=sys.stderr)
        while True:
            result = call("GET", f"/api/v1/bulk-tasks/{task_id}", timeout=60)
            status = result["data"]["status"]
            print("status:", status, file=sys.stderr)
            if status != "processing":
                break
            time.sleep(30)  # poll no more often than every 30 seconds
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
