# Agent context audit

[![Listed on AgentSkill.sh](https://img.shields.io/badge/AgentSkill.sh-listed-blue)](https://agentskill.sh/@m1ngshum/agent-context-audit)
[![Latest GitHub release](https://img.shields.io/github/v/release/m1ngshum/agent-context-audit)](https://github.com/m1ngshum/agent-context-audit/releases/latest)
[![Skill checks on main](https://github.com/m1ngshum/agent-context-audit/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/m1ngshum/agent-context-audit/actions/workflows/validate.yml?query=branch%3Amain)

An [Agent Skills](https://agentskills.io/specification) package for deciding which repository instructions to keep, turn into checks, or remove. A static audit traces each claim to its source and verifies that a proposed check catches the intended failure. A controlled experiment measures how full, domain-only, and minimal instructions affect one or two real tasks.

## Install

### Project install

From the project where you want to use the skill, run the [Vercel skills CLI](https://github.com/vercel-labs/skills/tree/v1.10.1). The pinned CLI requires Node.js 22.20 or newer.

```sh
DISABLE_TELEMETRY=1 npx --yes skills@1.10.1 add m1ngshum/agent-context-audit --skill agent-context-audit --agent codex claude-code cursor github-copilot opencode --copy -y
```

The command disables the CLI’s telemetry and its requests to the skills.sh security-audit service. Omit `DISABLE_TELEMETRY=1` if you want the CLI to request and display available audit results. [Installer privacy settings](https://github.com/vercel-labs/skills/blob/v1.10.1/docs/troubleshooting.md#telemetry).

List only the agents you use after `--agent`. The CLI installs the complete skill directory. In a project, Codex, Cursor, GitHub Copilot and OpenCode use `.agents/skills/agent-context-audit/`. Claude Code uses `.claude/skills/agent-context-audit/`. Add `--global` to install for your user instead. To inspect the available skills before installing, replace the arguments after the repository name with `--list`. [CLI installation options](https://github.com/vercel-labs/skills/blob/v1.10.1/docs/commands.md) · [agent directories](https://github.com/vercel-labs/skills/blob/v1.10.1/docs/agents.md).

### Manual install

Copy the entire [skill directory](skills/agent-context-audit/) into a supported agent skills directory. To keep a Codex user installation linked to a clone on macOS or Linux:

```sh
git clone https://github.com/m1ngshum/agent-context-audit.git
cd agent-context-audit
mkdir -p "$HOME/.agents/skills"
ln -s "$PWD/skills/agent-context-audit" "$HOME/.agents/skills/"
```

Keep the clone in place while using the link. The offline helpers require Python 3 and Git with `--no-lazy-fetch` support. They use the Python standard library. The `agents/openai.yaml` file supplies optional Codex UI metadata. Shared instructions, references and helpers live alongside it in the portable skill directory.

## Use

Start a fresh session in the target project. Use `$agent-context-audit` in Codex or `/agent-context-audit` in Claude Code. In other harnesses, select the installed skill by name. For a first pass, try this request.

> Use the agent-context-audit skill to inventory our agent instructions. Show each claim's source lines, which rules already have checks, and which decisions still depend on judgment. Leave the repository unchanged.

For a measured pruning decision, follow the [experiment protocol](skills/agent-context-audit/references/experiment.md). Budget nine fresh builder sessions per task, plus independent judging and behavioral checks. You supply the runner, isolation, judge and task-specific checks. Keep target repositories, transcripts and judge mappings in a separate private workspace.

## Verify

```sh
python3 -m unittest discover -s tests -v
```

The tests use disposable fixtures and simulated scores and run offline without model credentials.

### Updating CI actions

The repository allows only the exact action revisions used by the validation workflow. Before testing an action update, verify the new commit against its upstream release and add that full SHA alongside the current one in **Settings → Actions → General**. Update the workflow pin, let the required `validate` check pass, and merge the PR. After validation passes on `main`, remove the old allowlist entry if no supported workflow still uses it.

## License

The skill, documentation, scripts and tests are distributed under the [MIT License](LICENSE).
