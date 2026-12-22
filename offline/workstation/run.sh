#!/bin/bash
# Run the verified local router or a Pi session using fresh local state.
set -euo pipefail
umask 077

bundle="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
project="$(cd "$bundle/../.." && pwd -P)"
server="$project/offline/runtime/llama-b13368/llama-server"
pi="$bundle/runtime/pi"
model="$project/models/gemma-4-E4B-it-Q4_0.gguf"
alias="${BILLCODE_MODEL:-gemma-fast}"
port="${BILLCODE_PORT:-18080}"
if ! [[ "$port" =~ ^[1-9][0-9]{3,4}$ ]] || (( port < 1024 || port > 65535 )); then
    printf '%s\n' 'BILLCODE_PORT must be between 1024 and 65535.' >&2
    exit 2
fi

case "${1:-}" in
    serve|serve-multi|chat|review|code) mode="$1"; shift ;;
    *)
        printf '%s\n' 'Usage: run.sh serve | serve-multi | chat [prompt] | review [prompt] | code [prompt]' >&2
        exit 2
        ;;
esac
if [[ "$mode" == serve* && $# -ne 0 ]]; then
    printf '%s\n' 'Server modes take no arguments' >&2
    exit 2
fi

scratch="$(mktemp -d /tmp/billcode-offline.XXXXXX)"
trap 'rm -rf -- "$scratch"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
mkdir "$scratch/home" "$scratch/profile" "$scratch/cache"

if [[ "$mode" == serve* ]]; then
    [[ -x "$server" && -r "$model" ]] || {
        printf '%s\n' 'Run python3 setup.py from the repository root first.' >&2
        exit 1
    }
    preset_args=()
    if [[ "$mode" == serve ]]; then
        preset_args=(gemma-fast)
    fi
    python3 -I -B "$bundle/router-presets.py" "$project/models" \
        "$bundle/multi-presets.json" "${preset_args[@]}" > "$scratch/models.ini"
    /usr/bin/env -i PATH=/opt/homebrew/bin:/usr/bin:/bin HOME="$scratch/home" \
        TMPDIR="$scratch" LLAMA_CACHE="$scratch/cache" \
        "$server" --models-preset "$scratch/models.ini" --models-max 1 \
        --host 127.0.0.1 --port "$port" --offline \
        --cors-origins "http://127.0.0.1:$port" --no-agent --no-ui-mcp-proxy
    exit
fi

[[ -x "$pi" ]] || {
    printf '%s\n' 'Expected the project-local Pi runtime beside this launcher' >&2
    exit 1
}
python3 -I -B - "$bundle/models.json" "$scratch/profile/models.json" "$alias" "$port" <<'PY'
import json
import sys
with open(sys.argv[1]) as file:
    config = json.load(file)
provider = config["providers"]["billcode-local"]
if not any(model["id"] == sys.argv[3] for model in provider["models"]):
    raise SystemExit("Unknown local model alias: " + sys.argv[3])
provider["baseUrl"] = f"http://127.0.0.1:{sys.argv[4]}/v1"
with open(sys.argv[2], "w") as file:
    json.dump(config, file)
PY
case "$mode" in
    chat) tool_options=(--no-tools) ;;
    review) tool_options=(--tools read) ;;
    code) tool_options=(--tools read,edit) ;;
esac
if [[ $# -gt 0 ]]; then
    if [[ $# -ne 1 || "$1" == [-@]* ]]; then
        printf '%s\n' 'Pass one quoted prompt that does not start with - or @' >&2
        exit 2
    fi
    set -- --print "$1"
fi

/usr/bin/env -i PATH=/usr/bin:/bin:/usr/sbin:/sbin HOME="$scratch/home" TMPDIR="$scratch" \
    "$pi" --agent-dir "$scratch/profile" --offline --no-session --no-approve \
    --no-extensions --no-mcp --no-skills --no-context-files --no-prompt-templates \
    --model "billcode-local/$alias" "${tool_options[@]}" "$@"
