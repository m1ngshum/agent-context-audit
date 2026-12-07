# Inventory and conversion

## Establish the boundary

Run the examples from a fresh private evidence directory outside the audited repository. Set `skill` to the installed skill directory and `repo` to the absolute path of the target Git repository. Use the requested baseline revision. The example below pins its current commit.

```sh
base=$(git -C "$repo" rev-parse HEAD)
mkdir freeze
python3 "$skill/scripts/discover.py" "$repo" "$base" > freeze/paths.json
```

Discovery marks every candidate protected, including fixtures and skill assets. Add custom loader paths and opt in only reviewed committed text for treatment. Record independently checked overlays outside the committed path manifest.

Record repository identity, full base commit, runtime and instruction precedence, workspace scope, audiences and available permissions. List tracked names from that commit with `git ls-tree -r --name-only -z <base>`. Enumerate root and nested instructions, provider aliases and wrappers, editor rules (including globs and frontmatter), skill descriptors and their linked references, scripts/assets serving as prompts, prompt templates, generated or embedded instructions, and contributor or operator docs agents are routed to. Follow includes and configuration in both directions. Check how the actual host injects ancestors, user-level rules and skill metadata. Record relevant external sources separately by approved logical name, digest and scope. Request a scoped export if access is needed. Avoid scanning home directories or unrelated projects.

Reconcile the file list with loader configuration, links, tracked dotfiles and the user's project boundaries. Record exclusions and unreadable/generated sources. A filename glob alone cannot establish coverage. List file role, discovery route, scope, independent consumers and whether it is injected, advertised or on demand. Separate public product guides and invoked product skills from contributor-only advice. Keep fixtures, licenses, historical evidence, user-visible copy, executable templates, operational procedures and mixed-purpose material protected unless independent consumer impact has been assessed and a change is specifically in scope.

Edit `freeze/paths.json` as a JSON array such as `[{"path":"AGENTS.md","role":"eligible"},{"path":"docs/usage.md","role":"protected"}]`. Use exact repository-relative paths. Eligibility means text that may vary between experimental conditions. For mixed files, protect the whole file or design a separately verified span-level treatment. The helper supports whole-file masks. It reads committed blobs, records symlink target bytes without dereferencing them, and accepts eligible ordinary UTF-8 files only.

```sh
python3 "$skill/scripts/audit.py" inventory "$repo" freeze/paths.json "$base" > inventory.json
```

Inventory dirty sources separately. Use scoped `git status --porcelain=v1 -z --untracked-files=all` and compare HEAD, index and working copy for relevant paths, including staged deletion, rename and untracked local rule files. Record layer, exact bytes, digest and line references per distinct version. For symlinks record the link itself. Avoid following external paths. Preserve every user edit in place. Build candidates and experiments from a distinct clean checkout at a named commit. A user-requested overlay experiment needs its own reviewed, frozen input revision.

## Build a claim ledger

Read the full inventoried contents at the pinned layer. Split compound instructions into atomic claims even when they share a line. Include examples, tables, fences, frontmatter, generated fragments and implicitly loaded rules. Link a multiline claim to its inclusive one-based line range. Record non-instructional spans explicitly so uncovered sections cannot vanish in a parser. Give claims stable IDs and reconcile every meaningful source span with a claim, reference-only row or reason for exclusion.

Use one row per claim with `id, layer/revision, path, start_line, end_line, claim, class, authority/evidence, consumer, disposition, verification`.

| Class | Evidence and action |
|---|---|
| Restates code, types, config or another rule | Cite the authoritative file, exact revision/lines or duplicate claim ID. Verify semantics including defaults, failure paths and audience access. Remove a redundant copy when the authority remains discoverable. |
| Mechanically enforceable | State the predicate and normal enforcement entry point. Reuse existing checks when they reject the relevant violation. Add a focused check when authorized, verify its witness, then prune surplus prose. |
| Irreducible judgment | State the decision it changes and a plausible failure if omitted. Preserve exact candidate wording and task relevance for the experiment. |
| Independent reference or non-instruction | Name the reader or contract. Preserve it or justify any independently authorized change. |

An unverified classification stays provisional. Search results, mentions of tests and filenames alone cannot establish semantic duplication or enforcement. Record unconverted enforceable claims, their blockers and next action.

## Witness a conversion

In a disposable clean work area, record base/check revisions, command, environment and expected diagnostic. Run the normal check on valid input and require success. Change only the target property using a synthetic mutation. Require failure at the intended assertion with the intended diagnostic. Restore the exact original bytes, rerun the same check and verify success and restored tree identity. Keep statuses, relevant output digests and minimal redacted evidence. A setup failure, missing executable or unconditional failure invalidates the witness. If enforcement requires an external system, distinguish local synthetic coverage from live enforcement.

Make the check and necessary product-independent wiring common to A/B/C before registering treatments. Record any implementation changes separately from text-only differences. Protect runnable examples, loader metadata that controls discovery, public contracts and product/fixture behavior. Verify both the ordinary entry point and affected independent consumers after pruning.
