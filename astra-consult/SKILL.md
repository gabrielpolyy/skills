---
name: astra-consult
description: Get an independent second opinion on a plan, strategy or design from an Astra xhigh consultant, then check each point, revise the plan and show the user what changed. Use for /astra-consult or an explicit request to consult Astra.
---

# Astra consult

Ask **gpt-6.3-astra at xhigh** for a second opinion on a plan, strategy or
design. The consultant runs in a fresh read-only session and only reports.
The current session writes the brief, checks the answer and revises the plan.
The user decides. This skill does not authorize the work the plan describes.

1. Write the brief to a task-local text file outside the repository. Include:
   - the goal, and how to measure success;
   - the constraints: time, cost, machines, compatibility, what must not change;
   - the facts, each with its source (file path and line, command output, data);
   - the plan, in ordered steps;
   - the options already rejected, each with its reason;
   - the questions to answer.

   The consultant sees none of this conversation. A thin brief gets generic advice.
   Name the files that matter; the consultant reads them, so do not replace
   them with a summary. State the weak points of the plan; do not hide them.
   The brief leaves this machine, and the consultant can read the whole
   repository you pass. Keep credentials, environment secrets and unrelated
   private data out of the brief. Do not pass a secret-bearing workspace;
   pass an isolated sanitized copy instead.
2. Resolve this skill's physical directory when installed via symlink/junction,
   then run its [consult.sh](consult.sh):

   ```bash
   bash "$skill_dir/consult.sh" "$brief_file" "$target_repo"
   ```

   The wrapper pins codex, gpt-6.3-astra, and xhigh regardless of inherited
   `REVIEW_*` settings. If the user explicitly requests another effort, pass
   `--effort medium`, `--effort high`, or `--effort xhigh` before the brief;
   otherwise use the default. Never substitute another model. Requires Bash,
   Git, and an authenticated `codex` CLI. Keep the repository together: the
   wrapper depends on `../scripts/review.sh`. A run can take several minutes.
   Give the command a timeout of 10 minutes or more, or run it in the
   background.

   The helper needs a Git repository as the consultant's working directory.
   Pass the repository the plan concerns. Add `--context-repo "$related_repo"`
   (repeatable) before the brief for reference repositories. For a plan with
   no repository, pass a new empty one in a temporary directory
   (`git init -q "$empty_dir"`), put all evidence in the brief, and remove
   the directory afterwards.
3. Check that the answer is complete before you use it: it gives a verdict
   (a plan in blind mode) and it answers the questions in the brief. A
   refusal, a cut-off answer or a verdict with no support is an incomplete
   consultation.
4. Sort every point of the answer: adopt, reject or open.
   - Check each factual claim against the source before you adopt it. The
     consultant can be wrong with confidence.
   - Reject a point only with concrete counterevidence, not because it is
     inconvenient.
   - Mark a point open when it depends on a preference, a budget or a risk
     that only the user can decide, or on a fact that you cannot verify.
     Name the missing evidence and what it would change.
5. Revise the plan with the adopted points. Do not start the work.
6. Report to the user: the consultant's verdict, your own recommendation and
   its reason when it differs, the revised plan, each change with its reason,
   each rejected point with its counterevidence, the open decisions, and the
   actual consultant model and effort.

One round is the default. Run another round only when the user asks. For a
round in the default mode, put the earlier round's adopted, rejected and open
points in the new brief. For a blind round, add only new facts and
constraints. Never loop until the consultant has no comments: a plan has no
clean state.

Errors, empty output, `NOT_A_GIT_REPO`, `KILLED:`, `DRY_RUN:` and any
`WARNING:` mean the consultation is incomplete. Diagnose the cause and run it
again. If the same failure repeats, stop and report the exact blocker. Never
present your own opinion as the consultant's.

## Blind plan

A consultant that reads a plan first tends to refine it, not replace it. When
the user asks for a blind or independent plan, or the approach is still open,
write your own plan down first. Then write a brief without the plan, the
rejected options and any question that points at them, and add `--blind`:

```bash
bash "$skill_dir/consult.sh" --blind "$brief_file" "$target_repo"
```

The flag changes only the instructions. The consultant still reads the whole
brief and every repository you pass, so a plan in either one is not hidden.
If a repository already holds the plan or its implementation, in the working
tree or in a commit, pass a copy from before the plan appeared, or use the
default mode. Blind mode reduces anchoring; it does not remove it.

The consultant writes its own plan from the goal, constraints and facts, and
gives no verdict. Compare the two plans yourself. Report where they agree,
where they differ, and which parts of each you recommend. Agreement between
the two plans is weak evidence, not proof.
