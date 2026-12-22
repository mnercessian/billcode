# billcode

An agent workspace for a Mac that can work offline and an SSH host that can
keep work running after the Mac disconnects. Use Llama Chat and Pi on the Mac,
Herdr Desktop and Mobile for remote terminals, and the Codex bridge for
addressed handoffs between two verified native threads.

## Start on a fresh Mac

You need Apple Silicon, native Python 3.12 or later, and disk space for the
selected weights. The default Gemma file is 4.6 GB. All four presets use
about 68 GB of weights and each loads independently. Availability and usage
terms follow the upstream model repositories listed in the [model catalog](offline/workstation/multi-presets.json).

```sh
git clone https://github.com/mnercessian/billcode.git
cd billcode
python3 setup.py
./offline/workstation/run.sh serve
```

Open [Llama Chat](http://127.0.0.1:18080/) and choose `gemma-fast`. The
router stays on loopback. Llama Chat stores conversations in the browser
profile. Use its JSON export and import for portability.

In another terminal, try Pi against the same router.

```sh
./offline/workstation/run.sh chat 'What is 17 plus 8? Reply with only the number.'
```

Use `review` for read access or `code` for read and edit in the calling
workspace. Start in a scratch directory. Pi uses a temporary profile
and none of these modes saves its session. File tools run with the OS
permissions of the current user.

To add Muse, Inkling and Qwen, run `python3 setup.py --all`. Stop the
single-model router and start `./offline/workstation/run.sh serve-multi`.
Select a model in the browser, or prefix the Pi command with
`BILLCODE_MODEL=qwen4`. The first request after switching includes load
time. Set `BILLCODE_PORT` on both commands to use a different free loopback
port. Gemma is the interactive default. Muse was observed filling its
8,192-token context with reasoning before displaying an answer.

## Work from another device

Set up Herdr Desktop, the remote herdr-core, the native phone app, and
Antigravity using the [remote and mobile setup](docs/remote.md). The
optional Mosh path opens a phone terminal on the host and attaches to the
same core task. Native Herdr Mobile uses SSH.

Use the [session bridge](docs/bridge.md) for private address bindings,
message UIDs, correlated receipts, and checkpoint handoffs on supported
Codex app surfaces. Keep each checkout's live address book and journal
private. Run `node bridge/test.mjs` for the isolated simulated app test.

## Hand this repo to an agent

Clone this repo into a dedicated workspace and start your existing agent
there. [AGENTS.md](AGENTS.md) describes the build, local checks, and how to
review the setup without touching a live service. For Antigravity, use the
[host sign-in and launch instructions](docs/remote.md#antigravity-agy).

This repository carries scripts, reproducible artifact references, and
synthetic examples. Each operator supplies their own installed app sessions,
accounts, private route, and exact workspace bindings.
