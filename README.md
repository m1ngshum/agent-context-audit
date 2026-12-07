# Agent context audit

A reusable Codex skill for deciding which repository instructions to keep, which to enforce in code, and which to remove. It combines a source inventory and mutation checks with a blinded comparison of full, domain-only, and minimal instructions.

## Install

Clone this private repository with an account that has read access. From the clone, install the skill for your user:

```sh
mkdir -p ~/.agents/skills
ln -s "$(pwd)/skills/agent-context-audit" ~/.agents/skills/agent-context-audit
```

Invoke `$agent-context-audit` in a fresh Codex chat in the repository you want to audit. For example:

> Use $agent-context-audit to audit this repository's agent instructions. Inventory claims, move enforceable rules into the existing checks, and run a blinded ablation before pruning the rest.

The [skill](skills/agent-context-audit/SKILL.md) describes the workflow and its executable helpers. Select an authorized model runner and an independent judge when performing a live study. The repository tests use synthetic fixtures and require no model credentials.

## Verify

```sh
python3 -m unittest discover -s tests -v
```

Keep target repositories, transcripts, judge mappings and other study evidence in a separate private workspace. This repository distributes the skill and its synthetic regression tests.
