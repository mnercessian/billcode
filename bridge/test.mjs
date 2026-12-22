import { execFile } from "node:child_process";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { promisify } from "node:util";

const run = promisify(execFile);
const journal = await mkdtemp(join(tmpdir(), "billcode-bridge-"));
try {
  const source = await readFile(new URL("./bridge.js", import.meta.url), "utf8");
  const test = eval(await readFile(new URL("./test-bridge.js", import.meta.url), "utf8"));
  const result = await test({
    source,
    journal,
    execCommand: async ({ cmd }) => {
      try {
        const { stdout } = await run("/bin/bash", ["-c", cmd]);
        return { exit_code: 0, output: stdout };
      } catch (error) {
        if (typeof error.code !== "number") throw error;
        return { exit_code: error.code, output: error.stdout + error.stderr };
      }
    },
  });
  console.log(JSON.stringify(result, null, 2));
} finally {
  await rm(journal, { force: true, recursive: true });
}
