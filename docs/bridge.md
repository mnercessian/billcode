# Native Codex session bridge

Requires a Codex app runtime exposing `read_thread` and
`send_message_to_thread` in `functions.exec`, a matching `CODEX_THREAD_ID`,
and a private writable journal. The supported route was verified from a Mac
lead to a remote Codex thread. The remote thread could read the Mac metadata
and reply to received requests, but lacked the outbound send tool. Generic
CLI agents such as AGY can run the local simulation and use the checkpoint
file format even when they have no native dispatch tools.

## Register and dispatch

1. Copy `examples/address-book.example.json` to the ignored
   `bridge/address-book.json`. Generate fresh workstream and endpoint UIDs.
   Resolve both native thread and host IDs through the app and confirm the
   exact workspace paths and participant authorization. Every example
   endpoint is synthetic.
2. From the repository root in the authorized Codex agent, load the reviewed
   source and private registry. Use a private journal in a writable
   workspace for persistent receipts. This snippet uses a temporary journal.

```js
const [code, book, dir] = await Promise.all([
  tools.exec_command({cmd: "cat bridge/bridge.js", max_output_tokens: 10000}),
  tools.exec_command({cmd: "cat bridge/address-book.json"}),
  tools.exec_command({cmd: "umask 077 && mktemp -d /tmp/billcode-journal.XXXXXX"}),
]);
if ([code, book, dir].some(result => result.exit_code !== 0)) throw Error("Bridge setup failed");
store("billcode", {code: code.output, registry: JSON.parse(book.output), journal: dir.output.trim()});
```

3. Prepare a coordination message and review it. For a checkpoint set
   `kind: "checkpoint"` and use a payload with `uid`, `revision`,
   `parentRevision`, `objective`, `state`, `evidence`, and `next`.

```js
const {code, registry, journal} = load("billcode");
const bridge = eval(code)({registry, journal});
const prepared = await bridge.prepare({
  from: "mac", to: "host", kind: "coordination",
  payload: "Please confirm receipt and report open blockers for the approved workstream.",
});
store("billcodeMessage", prepared.message.id);
text(prepared);
```

4. With user authorization for this exact recipient and message, call
   `bridge.dispatch(id, {authorizedMessageId: id})` using the saved message
   ID. In a later call reload the bridge the same way and run
   `bridge.observe(id)`. The app's accepted turn ID and the recipient's
   final correlated pickup are separate records. An unknown send needs
   inspection of the exact thread before retrying.

The source retains the original `skydive.bridge.*` wire schema names
for compatibility. The bridge has no background transport or file transfer.

## File checkpoints and isolated tests

```sh
python3 checkpoints.py append examples/checkpoint.example.json
python3 checkpoints.py current 10000000-0000-4000-8000-000000000001
node bridge/test.mjs
```

The checkpoint CLI stores private, hash-linked revisions under ignored
`state/checkpoints`. For a real project, use a fresh UUID and pass `--store`
to choose an existing private location. Increase the revision number and
use the previous digest as `parent_sha256`. Treat checkpoint files like any
other data you share with your agent.
