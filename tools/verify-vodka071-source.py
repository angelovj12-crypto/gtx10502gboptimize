import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath


def verify(source, ledger, expected_tree):
    data = json.loads(ledger.read_text(encoding="utf-8-sig"))
    if data.get("source_tree") != expected_tree:
        raise ValueError(f"source tree recorded as {data.get('source_tree')!r}, expected {expected_tree}")
    entries = data.get("source_files_sha256")
    if not isinstance(entries, dict) or not entries:
        raise ValueError("ledger has no source manifest; regenerate with the updated preparation script")
    errors = []
    for name, expected in entries.items():
        relative = PurePosixPath(name)
        if relative.is_absolute() or not relative.parts or ".." in relative.parts or "\\" in name or ":" in name:
            raise ValueError(f"invalid manifest path: {name}")
        path = source.joinpath(*relative.parts)
        if not path.is_file() or path.is_symlink():
            errors.append(f"missing or nonregular file: {name}")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            errors.append(f"content differs: {name}")
    if errors:
        raise ValueError("\n".join(errors))
    return len(entries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--expected-tree", required=True)
    args = parser.parse_args()
    try:
        count = verify(args.source, args.ledger, args.expected_tree)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Source verification failed:\n{error}\n")
    print(f"Verified {count} tracked source files for tree {args.expected_tree}")
