# Remote workspace and mobile access

## Herdr Desktop and Herdr Mobile

1. Install Herdr Desktop and the matching supported Herdr core for each
   OS from the official links. The tested installation used Desktop 0.1.21
   and core 0.1.23. Use a personal workspace and existing SSH authentication.
   [Desktop](https://herdr.dev/) · [Core](https://herdr.dev/core/)
2. Add your existing SSH host to Desktop. Open a neutral task on that
   host through its core. Use the local core for Mac terminals and the remote
   core for work that needs to outlive the Mac client.
3. Install [Herdr Mobile](https://herdr.dev/mobile/) and add the same
   SSH host using your existing approved private route. Verify the host key
   against a known-good fingerprint before accepting it. Open the exact task.
4. A terminal fixture is included. From the repo root on the Mac, replace
   `your-host` with the verified machine name listed by `hc machine ls`.

```sh
hc run --on your-host --cwd /tmp --bg --no-parent --name billcode-mobile-check \
  -- /usr/bin/timeout --foreground 4h /bin/sh -c "$(cat ./billcode-mobile.sh)"
```

Enter `BILLCODE-MOBILE` from the phone. The fixture prints `MOBILE-OK` and
exits, so the phone may show **Terminal ended**. Independently verify both
the message and exit code using `hc read your-host/<terminal-id>` and
`hc get your-host/<terminal-id>` from the Mac. Verify Wi-Fi to cellular
reconnect and lock-screen notifications separately on your device.

## Mosh terminal option

Mosh starts with SSH and then uses UDP. It can predict local keystrokes and
roam across networks. Herdr Mobile uses SSH; use a Mosh-capable terminal app
for this alternative. Install supported Mosh client and server packages for
your OS if needed. Use only an approved private interface and UDP port. The
tested route used a single fixed UDP port, 60999.

```sh
mosh --bind-server=ssh --port=60999 your-host
# In the remote shell:
hc attach <terminal-id>
```

If core is installed outside the shell PATH, use its absolute path. In a
phone client with Mosh support, force Mosh and set the port range to the
single approved port. Type a neutral marker to verify host pickup. In
automated tests, give the client a sized PTY. Mosh attached to a real Herdr
core terminal from a Mac with a 28×100 PTY. Client UDP reachability and
roaming depend on the device and private route.
[Mosh](https://mosh.org/) · [Moshi connection settings](https://getmoshi.app/docs/connections)

## Antigravity (AGY)

Use your existing approved AGY installation and account. On the host,
use the native login mechanism. The tested AGY CLI supports the following.

```sh
agy login --no-browser
agy login --status
git clone https://github.com/mnercessian/billcode.git
cd billcode
agy
```

If AGY is installed as a user-local executable, use its full path such as
`~/.local/bin/agy`. Open the URL printed by login and enter its authorization
code in the same terminal. Ask AGY to read `AGENTS.md`, review the repo, and
run the isolated bridge simulation. The copied repo contains no AGY session
or account. Test native model turn, resume, and Herdr status separately after
sign-in. Claude Code and Codex CLI likewise use your own native installs
and accounts. Review interactive workspace-trust prompts for the exact
folder you intend to open.
