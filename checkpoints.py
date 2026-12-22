"""Append and verify billcode checkpoint revisions in a private local store."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import uuid

SCHEMA = "billcode.checkpoint/v1"
FIELDS = {"schema", "workstream_id", "revision", "parent_sha256", "recorded_at",
          "owner", "workspace", "objective", "state", "decisions", "evidence",
          "next_action", "blockers", "approval_boundary"}


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def valid_id(value):
    if not isinstance(value, str) or str(uuid.UUID(value)) != value:
        raise ValueError("Expected a canonical workstream UUID")
    return value


def validate(entry):
    if not isinstance(entry, dict) or set(entry) != FIELDS or entry["schema"] != SCHEMA:
        raise ValueError("Invalid checkpoint schema or fields")
    valid_id(entry["workstream_id"])
    revision = entry["revision"]
    if type(revision) is not int or not 1 <= revision <= 999999:
        raise ValueError("Invalid revision")
    parent = entry["parent_sha256"]
    if revision == 1:
        if parent is not None:
            raise ValueError("Initial revision must have a null parent")
    elif not isinstance(parent, str) or not re.fullmatch(r"[0-9a-f]{64}", parent):
        raise ValueError("A non-initial revision requires a parent digest")
    list_fields = {"decisions", "evidence", "blockers"}
    for key in FIELDS - {"revision", "parent_sha256"} - list_fields:
        if not isinstance(entry[key], str) or not entry[key].strip():
            raise ValueError(f"Expected nonempty text for {key}")
    for key in list_fields:
        if not isinstance(entry[key], list) or not all(
                isinstance(item, str) and item.strip() for item in entry[key]):
            raise ValueError(f"Expected a list of nonempty strings for {key}")
    if len(canonical(entry)) > 64 * 1024:
        raise ValueError("Checkpoint exceeds the 64 KiB budget")
    return entry


def revision_path(root, revision):
    return root / f"{revision:06}.json"


def entries(root, workstream_id):
    chain = []
    for index, path in enumerate(sorted(root.glob("*.json")), 1):
        entry = validate(json.loads(path.read_bytes()))
        prior = digest(chain[-1]) if chain else None
        if (path != revision_path(root, index) or entry["revision"] != index
                or entry["workstream_id"] != workstream_id or entry["parent_sha256"] != prior):
            raise ValueError("Stored history has a gap, wrong workstream, or broken parent link")
        chain.append(entry)
    return chain


def append(store, entry):
    validate(entry)
    workstream = entry["workstream_id"]
    folder = store / workstream
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    chain = entries(folder, workstream)
    revision = entry["revision"]
    target = revision_path(folder, revision)
    if revision <= len(chain):
        if chain[revision - 1] == entry:
            return "duplicate"
        raise ValueError("Conflicting revision already exists. Preserve both inputs for review.")
    prior = digest(chain[-1]) if chain else None
    if revision != len(chain) + 1 or entry["parent_sha256"] != prior:
        raise ValueError("Revision or parent does not match the current checkpoint")

    with tempfile.NamedTemporaryFile(dir=folder, prefix=".entry-", delete=False) as stream:
        staged = Path(stream.name)
        try:
            stream.write(canonical(entry) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
            try:
                os.link(staged, target)
            except FileExistsError:
                if json.loads(target.read_bytes()) == entry:
                    return "duplicate"
                raise ValueError("Concurrent revision conflict. Preserve both inputs for review.") from None
            return "appended"
        finally:
            staged.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", type=Path,
                        default=Path(__file__).resolve().parent / "state/checkpoints")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("append").add_argument("file", type=Path)
    sub.add_parser("current").add_argument("workstream_id")
    args = parser.parse_args()
    try:
        if args.command == "append":
            entry = json.loads(args.file.read_bytes())
            status = append(args.store, entry)
            print(json.dumps({"status": status, "revision": entry["revision"], "sha256": digest(entry)}))
        else:
            workstream = valid_id(args.workstream_id)
            chain = entries(args.store / workstream, workstream)
            if not chain:
                raise ValueError("No revisions recorded")
            print(json.dumps({"checkpoint": chain[-1], "sha256": digest(chain[-1])}, indent=2))
    except (ValueError, OSError, KeyError) as error:
        parser.exit(1, f"Checkpoint failed: {error}\n")


if __name__ == "__main__":
    main()
