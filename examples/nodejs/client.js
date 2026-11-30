// WA Lookup API example: single, batch, bulk.
// Node.js 18+ (built-in fetch, FormData, Blob). No dependencies.
//   export WALOOKUP_API_KEY=sk_your_api_key
//   MODE=single node client.js
// Environment: MODE, SERVICE_TYPE, IDENTIFIER, IDENTIFIERS, FILE, COUNTRY, TASK_ID, API_BASE_URL.
import { readFile } from "node:fs/promises";
import { basename } from "node:path";

const BASE = (process.env.API_BASE_URL || "https://api.walookup.com").replace(/\/$/, "");
const KEY = process.env.WALOOKUP_API_KEY || "";
const MODE = process.env.MODE || "single";
const DEFAULT_SERVICE = {single: "ws_profile", batch: "ws_profile", bulk: "ws_profile_batch"};

async function call(method, path, { json, form, timeoutMs = 330_000 } = {}) {
  const headers = { "X-API-Key": KEY };
  let body;
  if (json) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(json);
  } else if (form) {
    body = form;
  }
  const res = await fetch(BASE + path, { method, headers, body, signal: AbortSignal.timeout(timeoutMs) });
  const payload = await res.json();
  if (!res.ok) throw new Error(`HTTP ${res.status}: code=${payload.code} msg=${payload.msg}`);
  return payload;
}

async function fileForm(fields, path) {
  const form = new FormData();
  for (const [name, value] of fields) form.append(name, value); // country before file
  form.append("file", new Blob([await readFile(path)]), basename(path));
  return form;
}

async function main() {
  if (!KEY) throw new Error("Set WALOOKUP_API_KEY first.");
  if (!(MODE in DEFAULT_SERVICE)) throw new Error(`MODE must be one of: ${Object.keys(DEFAULT_SERVICE).join(", ")}`);
  const service = process.env.SERVICE_TYPE || DEFAULT_SERVICE[MODE];
  let result;
  if (MODE === "single") {
    result = await call("POST", "/api/v1/check", { json: { service_type: service, identifier: process.env.IDENTIFIER || "+12025550101" }, timeoutMs: 60_000 });
  } else if (MODE === "batch") {
    const identifiers = (process.env.IDENTIFIERS || "+12025550101,+12025550102,+12025550103").split(",");
    result = await call("POST", "/api/v1/batch-check", { json: { service_type: service, identifiers } });
  } else if (MODE === "image") {
    const form = await fileForm([["service_type", service]], process.env.FILE || "portrait.jpg");
    result = await call("POST", "/api/v1/image/profile", { form, timeoutMs: 60_000 });
  } else {
    let taskId = process.env.TASK_ID;
    if (!taskId) {
      const fields = [["service_type", service]];
      const country = process.env.COUNTRY ?? "US";
      if (country) fields.push(["country", country]);
      const task = await call("POST", "/api/v1/bulk-tasks", { form: await fileForm(fields, process.env.FILE || "../numbers.txt") });
      taskId = task.data.id;
      console.error("task id:", taskId);
    }
    for (;;) {
      result = await call("GET", `/api/v1/bulk-tasks/${taskId}`, { timeoutMs: 60_000 });
      console.error("status:", result.data.status);
      if (result.data.status !== "processing") break;
      await new Promise((r) => setTimeout(r, 30_000)); // poll no more often than every 30 seconds
    }
  }
  console.log(JSON.stringify(result, null, 2));
}

main().catch((err) => {
  console.error(err.message);
  process.exit(1);
});
