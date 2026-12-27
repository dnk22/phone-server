import { rm } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { build } from "esbuild";

const projectDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const sharedContract = resolve(
  projectDir,
  "../../../../shared/contracts/screen-stream/index.ts",
);

await rm(resolve(projectDir, "dist"), { recursive: true, force: true });
await build({
  entryPoints: [resolve(projectDir, "src/server.ts")],
  outfile: resolve(projectDir, "dist/server.js"),
  alias: { "@shared/screen-stream": sharedContract },
  bundle: true,
  external: ["ws"],
  format: "esm",
  platform: "node",
  target: "node22",
});
