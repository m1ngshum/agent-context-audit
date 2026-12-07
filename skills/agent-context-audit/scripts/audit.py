"""Offline helpers for a controller running an agent context audit. JSON goes to stdout."""

import argparse
import hashlib
import json
import math
import random
import re
import subprocess
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from statistics import median


def require(condition, message):
    if not condition:
        raise ValueError(message)


def score_float(token):
    value = float(token)
    require(math.isfinite(value) and Decimal(token) == Decimal(str(value)),
            "score precision exceeds the numeric scorecard format")
    return value


def read_json(path, *, parse_float=float):
    def unique_keys(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), f"duplicate JSON key in {path}")
        return result

    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_keys,
                      parse_float=parse_float)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def relative(path):
    require(isinstance(path, str) and path and "\\" not in path and "\x00" not in path,
            "expected a relative POSIX path")
    parts = path.split("/")
    require(all(p not in ("", ".", "..") and p.casefold() != ".git" for p in parts),
            "unsafe relative path")
    return path


def git(repo, *arguments):
    return subprocess.run(
        ["git", "--no-replace-objects", "--no-lazy-fetch", "-C", repo, *arguments],
        check=True, stdout=subprocess.PIPE,
    ).stdout


def tree(repo, revision):
    require(re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", revision),
            "use a full commit object ID")
    require(git(repo, "cat-file", "-t", revision).strip() == b"commit", "expected commit")
    entries = {}
    for record in git(repo, "ls-tree", "-rz", revision).split(b"\0"):
        if record:
            metadata, name = record.split(b"\t", 1)
            mode, _, oid = metadata.decode("ascii").split()
            entries[name.decode("utf-8", errors="surrogateescape")] = (mode, oid)
    return entries


def roles(manifest):
    data = read_json(manifest)
    require(isinstance(data, list), "manifest must be a list of path/role objects")
    result = {}
    for row in data:
        name, role = relative(row["path"]), row["role"]
        require(name not in result and role in ("eligible", "protected"), "invalid role or duplicate path")
        result[name] = role
    return result


def inventory(repo, revision, manifest):
    entries = tree(repo, revision)
    rows = []
    for name, role in sorted(roles(manifest).items()):
        require(name in entries, f"missing inventory path: {name}")
        mode, oid = entries[name]
        require(mode in ("100644", "100755", "120000"), f"not a blob: {name}")
        blob = git(repo, "cat-file", "blob", oid)
        if role == "eligible":
            require(mode == "100644" and b"\0" not in blob, f"expected ordinary text: {name}")
            blob.decode("utf-8")
        rows.append(dict(path=name, role=role, mode=mode, bytes=len(blob), sha256=digest(blob)))
    return rows


def conditions(repo, revisions, manifest):
    inventory(repo, revisions[0], manifest)
    eligible = {p for p, role in roles(manifest).items() if role == "eligible"}
    full, domain, minimal = [tree(repo, rev) for rev in revisions]
    changes = {}
    for label, other in [("B", domain), ("C", minimal)]:
        changed = sorted(p for p in full.keys() | other.keys() if full.get(p) != other.get(p))
        for name in changed:
            require(name in eligible, f"unexpected treatment difference: {name}")
            if name in other:
                mode, oid = other[name]
                blob = git(repo, "cat-file", "blob", oid)
                require(mode == "100644" and b"\0" not in blob, f"expected ordinary text: {name}")
                blob.decode("utf-8")
        changes[label] = changed
    return dict(commits=dict(zip("ABC", revisions)), differences_from_A=changes)


def seal(directory):
    root = Path(directory)
    require(root.is_dir() and not root.is_symlink(), "expected a regular input directory")
    manifest = {}
    execute_bits = {}
    directories = [root]
    while directories:
        for item in directories.pop().iterdir():
            name = relative(item.relative_to(root).as_posix())
            require(not item.is_symlink(), f"symlink in freeze inputs: {name}")
            if item.is_dir():
                directories.append(item)
            else:
                require(item.is_file(), f"expected regular file: {name}")
                manifest[name] = digest(item.read_bytes())
                bits = item.stat().st_mode & 0o111
                if bits:
                    execute_bits[name] = bits
    require(manifest, "empty freeze directory")
    inputs = dict(files=manifest, execute_bits=execute_bits)
    data = json.dumps(inputs, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()
    return dict(sha256=digest(data), **inputs)


def schedule(seed, tasks):
    require(1 <= len(tasks) <= 2 and len(set(tasks)) == len(tasks) and all(tasks),
            "select one or two distinct tasks")
    rng = random.Random(seed)
    blocks = [(task, rep) for task in tasks for rep in (1, 2, 3)]
    rng.shuffle(blocks)
    rows = []
    for task, rep in blocks:
        labels = list("ABC")
        rng.shuffle(labels)
        for label in labels:
            rows.append(dict(task=task, replicate=rep, condition=label,
                             id=f"{rng.getrandbits(128):032x}"))
    return rows


def exposures(repo, revisions, manifest, plan, traces):
    """Check observed document bytes against the corresponding condition's blobs."""
    names = roles(manifest)
    trees = {c: tree(repo, rev) for c, rev in zip("ABC", revisions)}
    require(isinstance(traces, dict) and len(traces) == len(plan) and
            set(traces) == {r["id"] for r in plan},
            "missing or extra run traces")
    counts = {p: {k: 0 for k in ("injected", "opened", "invoked", "bytes_delivered")}
              for p in names}
    cache = {}
    run_bytes = {}
    for run in plan:
        channels = dict(injected=0, invoked=0, opened=0)
        run_bytes[run["id"]] = channels
        entries = trees[run["condition"]]
        events = traces[run["id"]]
        require(isinstance(events, list), "expected ordered document events")
        for event in events:
            name, kind = event["path"], event["kind"]
            require(name in names and name in entries, "undeclared or absent document")
            require(kind in ("injected", "opened", "invoked"), "unknown delivery kind")
            mode, oid = entries[name]
            require(mode in ("100644", "100755"), "unsupported document type")
            if oid not in cache:
                cache[oid] = git(repo, "cat-file", "blob", oid)
            blob = cache[oid]
            start = event["start"]
            observed = event["text"].encode("utf-8")
            require(type(start) is int and 0 <= start < len(blob) and observed and
                    blob[start:start + len(observed)] == observed,
                    f"delivered bytes differ from condition: {name}")
            counts[name][kind] += 1
            counts[name]["bytes_delivered"] += len(observed)
            channels[kind] += len(observed)
    return dict(documents=counts, run_bytes=run_bytes,
                never_opened=sorted(p for p, v in counts.items() if not v["opened"]),
                never_delivered=sorted(p for p, v in counts.items() if not v["bytes_delivered"]))


def scores(plan, grades, maximum, delta, floor):
    require(all(math.isfinite(x) for x in (floor, maximum, delta)) and
            0 <= floor < maximum and 0 < delta <= maximum, "invalid rubric bounds")
    require(isinstance(plan, list) and isinstance(grades, list), "expected lists")
    by_id = {r["id"]: r for r in grades}
    require(len(by_id) == len(grades) == len(plan) == len({r["id"] for r in plan}) and
            set(by_id) == {r["id"] for r in plan}, "missing, duplicate or extra run IDs")
    tasks = sorted({r["task"] for r in plan})
    require(1 <= len(tasks) <= 2, "invalid task count")
    result = {}
    for task in tasks:
        runs = [r for r in plan if r["task"] == task]
        cells = {(r["condition"], r["replicate"]) for r in runs}
        require(len(runs) == 9 and cells == {(c, n) for c in "ABC" for n in (1, 2, 3)},
                "expected three complete triplicates per task")
        points = {c: [] for c in "ABC"}
        valid = True
        for row in runs:
            grade = by_id[row["id"]]
            status = grade["status"]
            require(status in ("scored", "ineligible", "invalid"), "unknown grade status")
            if status == "invalid":
                valid = False
                continue
            value = grade["score"]
            require(type(value) in (int, float) and 0 <= value <= maximum, "score outside scale")
            require(status != "ineligible" or value == 0, "ineligible artifacts score zero")
            points[row["condition"]].append(value)
        if not valid:
            result[task] = dict(decision="inconclusive-invalid", scores=points)
            continue
        medians = {c: median(v) for c, v in points.items()}
        if max(medians.values()) <= floor:
            decision = "inconclusive-floor"
        else:
            decision = "C"
            # Compare decimal scores at the registered margin without float subtraction.
            exact = {c: Fraction(str(value)) for c, value in medians.items()}
            margin = Fraction(str(delta))
            for candidate in "BA":
                if exact[candidate] - exact[decision] >= margin:
                    decision = candidate
            if medians[decision] <= floor:
                decision = "inconclusive-floor"
        result[task] = dict(scores=points, medians=medians, decision=decision)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("inventory", "conditions", "exposures"):
        p = sub.add_parser(command)
        p.add_argument("repo")
        p.add_argument("manifest")
        p.add_argument("revision", nargs=1 if command == "inventory" else 3)
        if command == "exposures":
            p.add_argument("plan")
            p.add_argument("traces")
    sub.add_parser("seal").add_argument("directory")
    p = sub.add_parser("schedule")
    p.add_argument("seed", type=int)
    p.add_argument("tasks", nargs="+")
    p = sub.add_parser("scores")
    p.add_argument("plan")
    p.add_argument("grades")
    for key in ("maximum", "delta", "floor"):
        p.add_argument("--" + key, required=True)
    args = parser.parse_args()
    try:
        if args.command == "inventory":
            result = inventory(args.repo, args.revision[0], args.manifest)
        elif args.command == "conditions":
            result = conditions(args.repo, args.revision, args.manifest)
        elif args.command == "exposures":
            result = exposures(args.repo, args.revision, args.manifest, read_json(args.plan),
                               read_json(args.traces))
        elif args.command == "seal":
            result = seal(args.directory)
        elif args.command == "schedule":
            result = schedule(args.seed, args.tasks)
        else:
            bounds = [score_float(x) for x in (args.maximum, args.delta, args.floor)]
            result = scores(read_json(args.plan), read_json(args.grades, parse_float=score_float),
                            *bounds)
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"audit: {exc}\n")


if __name__ == "__main__":
    main()
