# billcode workspace instructions

Start with README.md and the specific document for the part you are changing.
Use this checkout for development. Use a neutral temporary directory for
tests with file-editing agents. Keep live address books, journals, model
weights, transcripts, tokens, and host configuration out of Git.

Use Python 3.12 or later for setup and checkpoint operations. Use
`node bridge/test.mjs` to verify bridge logic locally. Its fake app never
sends a native message. Run `bash -n offline/workstation/run.sh` for launcher
syntax and use the README for an end-to-end runtime smoke test.

Before starting a router, check that loopback port 18080 is free. Leave
existing instances alone. Downloads are explicit through `setup.py`.
Keep the router on loopback. A live bridge dispatch needs the owner's
authorization, verified exact recipient bindings, and separate pickup
verification. Ask before creating access, changing trust, or publishing a
new endpoint. Validate with neutral inputs and describe what actually ran.
