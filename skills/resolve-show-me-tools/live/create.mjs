import { writeFile, mkdir } from "node:fs/promises";
import { homedir } from "node:os";
import { join } from "node:path";
const origin = new URL(process.argv[2]);
if (
  origin.protocol !== "https:" &&
  !["localhost", "127.0.0.1"].includes(origin.hostname)
)
  throw Error("HTTPS required");
const key = process.env.CREATE_KEY;
if (!key) throw Error("Set CREATE_KEY");
const r = await fetch(origin.origin + "/api/new", {
  method: "POST",
  headers: { Authorization: "Bearer " + key },
  redirect: "error",
});
if (!r.ok) throw Error(String(r.status));
const { id, secret } = await r.json();
const directory = join(homedir(), ".local", "state", "show-me-live");
await mkdir(directory, { recursive: true, mode: 0o700 });
const path = join(directory, "presenter-" + id + ".json");
await writeFile(path, JSON.stringify({ origin: origin.origin, id, secret }), {
  flag: "wx",
  mode: 0o600,
});
console.log("발표자 연결 파일", path);
