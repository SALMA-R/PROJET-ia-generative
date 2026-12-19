"""Audit des fichiers suivis et de l'historique Git, sans secrets en sortie."""

import argparse
import json
import re
import subprocess
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

PATTERNS = [
    re.compile(rb"gh[pousr]_[A-Za-z0-9]{30,}"),
    re.compile(rb"github_pat_[A-Za-z0-9_]{40,}"),
    re.compile(rb"\b[0-9]{8,12}:[A-Za-z0-9_-]{30,}\b"),
    re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
]


def git(*args):
    return subprocess.check_output(["git", *args])


def private_path(name):
    path = name.replace("\\", "/").strip('"').lower()
    return (
        path.startswith(
            (
                ".venv/",
                "data/private/",
                "data/professor/",
                "data/volumes/",
                "data/raw/uploads/",
                "models/",
                "logs/",
                "artifacts/",
                "mlruns/",
            )
        )
        and not path.endswith(".gitkeep")
        or path
        in {
            ".env",
            "configs/demo-users.json",
            "configs/telegram-bindings.json",
            "artifacts/demo-credentials.json",
            ".streamlit/secrets.toml",
        }
        or path.endswith((".db", ".sqlite", ".sqlite3", ".pem", ".key"))
        or (path.startswith(".env.") and path != ".env.example")
        or path.endswith((".safetensors", ".gguf", ".pt", ".pth", ".onnx", ".ckpt", ".tflite"))
        or "/__pycache__/" in path
        or path.startswith("projet ia generative/")
    )


def run(target=None):
    known = []
    credentials = Path("artifacts/demo-credentials.json")
    if credentials.exists():
        values = json.loads(credentials.read_text(encoding="utf-8-sig"))
        known += [v.encode() for v in values.values() if isinstance(v, str) and len(v) > 20]
    env = Path(".env")
    if env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            key, _, value = line.partition("=")
            if re.search(r"_(TOKEN|PASSWORD|SECRET_KEY|ACCESS_KEY)$", key):
                value = value.strip().strip("\"'")
                if len(value) > 16:
                    known.append(value.encode())
    issues = []
    tracked = git("ls-files", "-z").decode("utf-8").split("\0")
    for name in filter(None, tracked):
        if private_path(name):
            issues.append({"scope": "tracked_path", "path": name})
    entries = git("rev-list", "--objects", "--all").decode("utf-8").splitlines()
    objects = {}
    for entry in entries:
        oid, _, name = entry.partition(" ")
        objects.setdefault(oid, name)
    # Contrôler aussi les contenus effectivement indexés, même différents du worktree.
    index_entries = git("ls-files", "--stage", "-z").decode("utf-8").split("\0")
    for entry in filter(None, index_entries):
        info, name = entry.split("\t", 1)
        mode, oid, _ = info.split()
        if mode == "160000":
            issues.append({"scope": "nested_gitlink_in_index", "path": name})
            continue
        objects.setdefault(oid, name)
    inspected = 0
    for oid, name in objects.items():
        if git("cat-file", "-t", oid).strip() != b"blob":
            continue
        inspected += 1
        if private_path(name):
            issues.append({"scope": "history_private_path", "path": name})
        size = int(git("cat-file", "-s", oid))
        if size >= 95 * 1024 * 1024:
            issues.append({"scope": "large_history_blob", "path": name, "bytes": size})
        blob = git("cat-file", "blob", oid)
        if any(secret in blob for secret in known) or any(p.search(blob) for p in PATTERNS):
            issues.append({"scope": "history_secret", "path": name, "object": oid[:12]})
    # Inclure aussi les modifications non commises, les notebooks et captures binaires.
    added = git("ls-files", "--others", "--exclude-standard", "-z").decode("utf-8").split("\0")
    for name in filter(None, [*tracked, *added]):
        file = Path(name)
        if not file.is_file():
            continue
        if file.stat().st_size >= 95 * 1024 * 1024:
            issues.append({"scope": "large_worktree_file", "path": name})
        if file.stat().st_size > 25 * 1024 * 1024:
            continue
        blob = file.read_bytes()
        if any(secret in blob for secret in known) or any(p.search(blob) for p in PATTERNS):
            issues.append({"scope": "worktree_secret", "path": name})
    day = datetime.now(ZoneInfo("Africa/Casablanca")).date()
    result = {
        "date": day.isoformat(),
        "history_and_index_blobs_inspected": inspected,
        "tracked_files": len(list(filter(None, tracked))),
        "issues": issues,
        "scope": "reachable_git_history_index_and_public_worktree_known_tokens_and_key_patterns",
        "limitations": "Heuristiques ciblées ; ne garantit pas l'absence de tout secret inconnu.",
    }
    target = target or Path(f"docs/checks/publication-audit-{day:%Y%m%d}.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if issues else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    raise SystemExit(run(args.output))
