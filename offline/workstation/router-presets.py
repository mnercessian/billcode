"""Render local router presets for the models accepted by billcode testing."""

import json
from pathlib import Path
import re
import sys


def render(root, catalog):
    output = []
    aliases = set()
    for preset in catalog:
        alias = preset["alias"]
        if not re.fullmatch(r"[a-z0-9-]{1,40}", alias) or alias in aliases:
            raise ValueError("Expected a unique local model alias")
        aliases.add(alias)
        context = preset["context"]
        if type(context) is not int or not 4096 <= context <= 8192:
            raise ValueError("Unexpected context for " + alias)
        files = preset["files"]
        if not files:
            raise ValueError("Missing artifact for " + alias)
        paths = []
        for file in files:
            path = (root / file["path"]).resolve()
            if not path.is_relative_to(root) or not path.is_file() or "\n" in str(path):
                raise ValueError("Missing or invalid local weight: " + str(path))
            if path.stat().st_size != file["bytes"]:
                raise ValueError("Model size changed: " + str(path))
            paths.append(path)
        output.extend([f"[{alias}]", f"model = {paths[0]}", f"ctx-size = {context}",
                       "parallel = 1", "jinja = true", "fit = on", "fit-target = 2048"])
        if preset.get("lazy"):
            output.extend(["load-mode = mmap", "lazy-mode = on",
                           "override-tensor = per_layer_token_embd=CPU"])
        output.append("")
    if "gemma-fast" not in aliases:
        raise ValueError("Expected the verified Gemma preset")
    return "\n".join(output)


if __name__ == "__main__":
    root, index = map(Path, sys.argv[1:3])
    try:
        catalog = json.loads(index.read_text())
        if len(sys.argv) > 3:
            catalog = [item for item in catalog if item["alias"] == sys.argv[3]]
        print(render(root.resolve(), catalog))
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(f"Router configuration failed: {error}") from None
