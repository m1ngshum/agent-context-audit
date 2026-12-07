"""Propose committed audit paths. Every candidate starts protected until reviewed."""
import argparse
import json
import sys
from pathlib import PurePosixPath

if __name__ == "__main__":
    # A project-local skill must leave its installation untouched during discovery.
    sys.dont_write_bytecode = True

from audit import tree


def candidate_reason(name):
    path = PurePosixPath(name.casefold())
    parts = path.parts
    if "skills" in parts or "skill.md" == path.name:
        return "skill or skill resource"
    if (parts[0] in {".cursor", ".windsurf", ".clinerules", ".roo"} or
            parts[:2] in {(".github", "instructions"), (".github", "prompts"),
                          (".github", "agents"), (".claude", "rules"), (".codex", "rules")} or
            path.name in {".cursorrules", ".windsurfrules", ".clinerules", ".rules"}):
        return "agent configuration or rule"
    if path.suffix in {".md", ".mdx", ".mdc", ".markdown", ".rst", ".adoc", ".txt"}:
        return "document"
    if path.name in {"readme", "license", "copying", "notice", "codeowners", "agents", "architecture"}:
        return "document or independent consumer"
    return None


def discover(repo, revision):
    result = []
    for name, (mode, _) in sorted(tree(repo, revision).items()):
        reason = candidate_reason(name)
        if reason and mode != "160000":
            result.append({"path": name, "role": "protected", "reason": reason})
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo")
    parser.add_argument("revision", help="full baseline commit ID")
    args = parser.parse_args()
    print(json.dumps(discover(args.repo, args.revision), indent=2))
