# useful-skills

Reusable skills for Codex and Claude Code: App Store releases, three
independent reviewers, two independent consultants, a TLA+-style flow model
checker and a parallel-agent workflow runner.

[`app-store-release`](app-store-release/SKILL.md) prepares iOS version/build
bumps, pushes Fastlane metadata, archives and uploads with Xcode, attaches
the processed build in App Store Connect, and submits the version for review.
Use generic notes only for simple fixes, security updates, and performance improvements.
The skill verifies the release setting before submission. It discovers each project's own
configuration and credentials. Invoke `$app-store-release` in Codex or
`/app-store-release` in Claude Code.

[`tla`](tla/SKILL.md) model-checks a user flow or stateful feature
TLA+-style with a small exhaustive Node checker (`tla/bin/mc.mjs`), no Java.
Write a tiny spec of the real code paths, explore every reachable state, and
map a counterexample trace back to code. Invoke `/tla` in Claude Code or
`$tla` in Codex; it needs Node.

[`wf`](wf/SKILL.md) runs the current task as a Workflow of up to N parallel
Claude Opus 5.5 agents (default 5) when the task warrants it, then runs
`/astra-review` on the result. Invoke `/wf`, `/wf <N>` or `/wf <N> <task>`.
It needs the Claude Code Workflow tool, so it is Claude Code only.

For code reviews, work in your chosen
session model to plan, implement, and test, then invoke a reviewer when ready.
The calling session handles fixes and tests; each independent reviewer stays read-only.

| Skill | Reviewer | Default effort |
|---|---|---|
| [`sol-review`](sol-review/SKILL.md) | `gpt-6.2-sol` via Codex | xhigh |
| [`astra-review`](astra-review/SKILL.md) | `gpt-6.3-astra` via Codex | high |
| [`fable-review`](fable-review/SKILL.md) | `fable` via Claude Code | high |

For a second model's perspective, use Fable review after Astra work, Astra
review after Fable work, or Sol review after Opus work. Explicit effort
requests override the default: for example, work in Astra high and request
`fable-review at xhigh`, or work in Fable high and request
`astra-review at medium`. The caller's model and effort remain unchanged.

Each skill runs an autonomous review–fix–test loop by default. The calling
session investigates every finding, fixes valid in-scope issues, records concrete
counterevidence for discards, runs relevant checks, and requests fresh reviews
until every in-scope finding is resolved. Unrelated findings are recorded as
out of scope with evidence. No confirmation is needed between routine
iterations. An explicit findings-only, no-edits, or single-pass request takes
precedence. Genuine access or authorization blockers are reported as incomplete.

Reviewers run in fresh read-only sessions and report findings only; they never
apply fixes or publish anything. The shell helpers below perform one review
per invocation; the skill's calling session drives the loop. Code review covers
the cumulative requested delta, including staged changes and new files, while
preserving any valid pre-task baseline and explicit hunk exclusions. Never
create a task baseline after its edits have begun. Use `--audit` for whole-repository source reviews.
Evidence review can check supplied claims even with no code changes. Reviewers
read existing test results; the caller runs tests and experiments.

## Consultations

For a second opinion on a plan, strategy or design, invoke a consultant
before the work starts.

| Skill | Consultant | Default effort |
|---|---|---|
| [`astra-consult`](astra-consult/SKILL.md) | `gpt-6.3-astra` via Codex | xhigh |
| [`fable-consult`](fable-consult/SKILL.md) | `fable` via Claude Code | xhigh |

The calling session writes a brief: goal, constraints, facts with sources,
plan, rejected options and questions. The consultant reads the brief and the
repository in a fresh read-only session. It reports a verdict, wrong
assumptions, likely failure causes, alternatives and missing steps. The
calling session checks each point against the source, revises the plan and
shows the changes. The user decides; the skill starts no work.

One round is the default. There is no loop until clean, because a plan has no
clean state. With `--blind` the brief holds no plan and the consultant writes
its own, which reduces anchoring on the first plan. In a Fable session,
`fable-consult` gives a fresh context but the same model; `astra-consult`
gives a different model.

## Install or update

Keep this repository together and run:

```sh
python3 scripts/install.py
```

On Windows use `python scripts/install.py` (or `py -3`). The installer links
all skills into both `~/.claude/skills` and `~/.codex/skills`, using
symlinks on macOS/Linux and directory junctions on Windows. Rerun after
`git pull --ff-only`. It removes retired links owned by this repository
(`low`, `high`, `scientific`, `hard`, `codex-review`, `codex-implement`,
`opus-codex`, `fable-codex`) and refuses to overwrite unrelated skills.

For custom destinations, repeat `--skills-dir DIR`. Start a new session to
refresh skill discovery. Invoke `/sol-review`, `/astra-review`,
`/fable-review`, `/astra-consult`, `/fable-consult`, `/tla` or `/wf` in Claude Code; use `$sol-review`,
`$astra-review`, `$fable-review`, `$astra-consult`, `$fable-consult` or `$tla` in Codex. Each review or consult skill requires Bash, Git, and its model's
CLI installed and logged in. Astra requires Codex CLI 0.177.3 or later. On Windows use Git Bash for the review helpers.

The repository is the canonical source; both installed paths point to it.
Edit here (or through either link), then commit and `git push`. On another
machine, run `git pull --ff-only` and `python3 scripts/install.py`. Existing
links see pulled changes immediately; the installer adds any new skills.
App Store archives/uploads require macOS with Xcode and the project's signing
and App Store Connect access.

## Helper usage

```sh
bash astra-review/review.sh --paths "src/app.ts tests/app.test.ts" "Scope and test results" /path/to/repo
bash fable-review/review.sh --effort high --range BASE..HEAD "Committed task scope" /path/to/repo
bash fable-review/review.sh --audit "Review current skills against their documented contracts" /path/to/repo
bash astra-review/review.sh --evidence /path/to/audit.txt "Check these conclusions" /path/to/repo
bash astra-consult/consult.sh /path/to/brief.txt /path/to/repo
bash fable-consult/consult.sh --blind --effort high /path/to/brief.txt /path/to/repo
```

`consult.sh` takes a brief file in place of a scope. It gathers no delta and
prints the consultant's report. It accepts `--blind`, `--effort` and
`--context-repo`, and rejects the review modes. It needs a Git repository;
for a plan with no repository, pass a new empty one.

`--evidence` reviews supplied claims and evidence without requiring a diff.
To review code and audit conclusions together, use delta mode and include
both in the scope. `--paths` accepts whitespace-separated pathspecs; for
filenames containing spaces, omit it and specify exact files in the scope.
Use `--baseline` only for a full, safe pre-task snapshot. The helper rejects
`--baseline` with `--paths` because legacy snapshots cannot reliably separate files.

All three reviewers may inspect relevant supporting code across repositories.
Use repeatable `--context-repo /path/to/related-repo` options to supply reference
repositories without reviewing their changes. This works in every mode,
including committed ranges. Positional repository arguments remain review
targets; `--paths` limits findings/diffs, not supporting context reads.

Staged and unstaged patches are kept separately, even when they cancel in the
working copy. Empty working-tree selections and committed ranges return
`NO_CHANGES`. The base of `--range` must be an ancestor of its head; for a
branch, pass the merge base. Git collection errors stop before the reviewer is called.

Fable embeds untracked text up to 128 KiB per file and 512 KiB per repository.
Untracked symlinks include their link target without following it. Binary,
unreadable, non-regular, or oversized untracked entries receive `OMITTED`
markers and a final
`WARNING:` declaring the review incomplete. Binary changes in staged patches, unstaged patches,
and committed ranges receive the same marker in Fable.
Astra and Sol inspect Git directly. Their wrappers do not mark binary omissions. Embedded deltas over 2 MiB fail
with an error asking for a narrower scope. `REVIEW_DRY_RUN=1` previews the
prompt and recipe; `DRY_RUN:` is never a completed review.

## Checks

These run against temporary repositories and fake CLIs without model quota:

```sh
bash tests/test.sh
python3 -m unittest discover -s tests -p 'test_*.py'
```

## License

[MIT](LICENSE)
