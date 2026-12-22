"""Download and verify the pinned billcode Apple Silicon runtimes and weights."""

import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import tarfile
import tempfile
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
OFFLINE = ROOT / "offline"
WORKSTATION = OFFLINE / "workstation"
RUNTIMES = (
    (
        "ggml-org/llama.cpp", "b13368", "llama-b13368-bin-macos-arm64.tar.gz",
        "615d610946ca893197d29d6fe4fced29db4a65aafc06c6883617902cdf8b066c",
        OFFLINE / "runtime/llama-b13368", "llama-server",
    ),
    (
        "earendil-works/pi", "v1.10.0", "pi-darwin-arm64.tar.gz",
        "f62b267c3f5a47b5cf2c560f883b599f530be1729e5a33b4df4769e9b32b1f8f",
        WORKSTATION / "runtime", "pi",
    ),
)


def verify(path, digest, length=None):
    if length is not None and path.stat().st_size != length:
        raise ValueError(f"Unexpected size: {path}")
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != digest:
        raise ValueError(f"SHA-256 mismatch: {path}")


def fetch(url, path, digest, length=None):
    if path.is_file():
        verify(path, digest, length)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as staging:
        downloaded = Path(staging) / "download"
        print(f"Downloading {path.name}", flush=True)
        subprocess.run(
            ["/usr/bin/curl", "--disable", "--fail", "--location",
             "--proto", "=https", "--proto-redir", "=https",
             "--retry", "2", "--output", str(downloaded), url],
            check=True,
        )
        verify(downloaded, digest, length)
        downloaded.rename(path)


def install_runtime(cache, spec):
    repo, tag, asset, digest, dest, executable = spec
    if (dest / executable).is_file():
        print(f"Using existing {executable} at {dest}")
        return
    archive = cache / asset
    fetch(f"https://github.com/{repo}/releases/download/{tag}/{asset}", archive, digest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as staging:
        folder = Path(staging)
        with tarfile.open(archive, "r:gz") as bundle:
            bundle.extractall(folder, filter="data")
        binaries = [p for p in folder.rglob(executable) if p.is_file() and not p.is_symlink()]
        if len(binaries) != 1:
            raise ValueError(f"Expected one {executable} in {asset}")
        binaries[0].parent.rename(dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="Install all four model presets")
    parser.add_argument("--cache", type=Path, default=ROOT / ".downloads",
                        help="Existing or new directory for runtime archives")
    args = parser.parse_args()
    if (platform.system(), platform.machine()) != ("Darwin", "arm64"):
        parser.error("Runtime setup needs native arm64 Python on Apple Silicon")
    catalog = json.loads((WORKSTATION / "multi-presets.json").read_text())
    try:
        for runtime in RUNTIMES:
            install_runtime(args.cache, runtime)
        for preset in catalog:
            if not args.all and preset["alias"] != "gemma-fast":
                continue
            for artifact in preset["files"]:
                url = (
                    f"https://huggingface.co/{artifact['repo']}/resolve/{artifact['revision']}/"
                    f"{quote(artifact['upstream'], safe='/')}"
                )
                fetch(url, ROOT / "models" / artifact["path"], artifact["sha256"], artifact["bytes"])
    except (OSError, ValueError, tarfile.TarError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Setup failed: {error}\n")
    print("Ready. Start offline/workstation/run.sh " + ("serve-multi" if args.all else "serve"))


if __name__ == "__main__":
    main()
