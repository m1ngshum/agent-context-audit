# Agent context audit

A Codex skill for deciding which repository instructions to keep, turn into checks, or remove. A static audit traces each claim to its source and verifies that a proposed check catches the intended failure. A controlled experiment measures how full, domain-only, and minimal instructions affect one or two real tasks.

## Install

From a macOS or Linux shell, clone the repository and link the skill into your [Codex user skills directory](https://developers.openai.com/codex/skills/).

```sh
git clone https://github.com/m1ngshum/agent-context-audit.git
cd agent-context-audit
mkdir -p "$HOME/.agents/skills"
ln -s "$PWD/skills/agent-context-audit" "$HOME/.agents/skills/"
```

Keep the clone in place while using the link. The offline helpers require Python 3 and a Git installation that accepts `git --no-lazy-fetch --version`. They use the Python standard library.

## Use

Start a fresh Codex chat in the repository you want to audit. For a first pass, try this request.

> Use $agent-context-audit to inventory our agent instructions. Show each claim's source lines, which rules already have checks, and which decisions still depend on judgment. Leave the repository unchanged.

For a measured pruning decision, follow the [experiment protocol](skills/agent-context-audit/references/experiment.md). Budget nine fresh builder sessions per task, plus independent judging and behavioral checks. You supply the runner, isolation, judge and task-specific checks. Keep target repositories, transcripts and judge mappings in a separate private workspace.

## Verify

```sh
python3 -m unittest discover -s tests -v
```

The tests use disposable fixtures and simulated scores and run offline without model credentials.

## License

The skill, documentation, scripts and tests are distributed under the [MIT License](LICENSE).
