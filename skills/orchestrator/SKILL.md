---
name: orchestrator
description: >-
  How to run a long multi-step investigation or fix campaign in Gemini /
  Antigravity as an orchestrator. For each task, pick the cheapest subagent and
  model judged capable of it, delegate diagnosis while keeping decisions in the
  main session, protect the session's quota and context budget, measure against
  written predictions, and keep a status record.
---

# Orchestrator

Use this when a task needs several subagents, background runs, or more than one
commit. Without these rules a single session can burn its quota or fill its
context window on heavy-model subagents and stall mid-flight.

## 1. Pick the cheapest subagent and model that can do the job

Set `Model` explicitly on every `invoke_subagent` call so no delegate inherits
a heavy default model by accident. When fanning out over many independent files,
modules, or review angles in code, consider `run_workflow` instead of spawning
one-off subagents by hand.

| task shape | `TypeName` | `Model` | `Workspace` |
| --- | --- | --- | --- |
| "where is X", which file, which flag, list callers | `research` | `flash_lite` or `flash` | `inherit` |
| read-only trace, comparison, report with numbers | `research` | `flash` | `inherit` |
| mechanical edit with a precise spec, run tests, format output | `self` | `flash`, or `flash_lite` for rote work | `inherit` (or `share` / `branch` if parallel) |
| a decision that needs your judgment | do it yourself | current model | — |

- A delegate whose deliverable is a report rarely needs the strongest model;
  you supply the judgment when the report comes back.
- If a trace really needs more capacity, narrow its scope (one folder, one
  function, one day of logs) so it cannot burn hundreds of thousands of tokens.
- If a follow-up continues an existing subagent's work, message it with
  `send_message` using its `conversationId` instead of launching a fresh one.
- Define a reusable role with `define_subagent` when you will invoke the same
  specialized helper repeatedly.
- Watch how much work each delegate does. If one delegate grew too broad or
  slow, split the next task smaller.

## 2. Delegate diagnosis, keep judgment

- Read-only investigation is ideal delegate work (`research`). What to ship,
  how to measure it, the commit, and the status entries stay with you.
- Do not read large tool outputs yourself. Ask the delegate for the conclusion,
  the numbers, and `file:line` references. Do not read a subagent's full
  transcript unless debugging a failure.
- Before delegating, gather the concrete facts yourself with cheap tools (one
  grep, one line of a log) so the brief is precise. A vague brief costs a full
  subagent run.

## 3. Brief for a diagnosis agent

Include, in this order:

1. **Boundaries**: which paths are read-only, and that other runs may be using
   the same tree.
2. **Locations**: the relevant files, inputs, outputs, and the one scratch
   directory the agent may write to (if any).
3. **Observations**: exact values, and any arithmetic already done. Name the
   first divergent item (the first bad row, day or file), not the worst one.
4. **Numbered questions**, each asking for `file:line` and numbers.
5. **Known traps** (stale comments, same-named fields, configs that differ from
   what runs).
6. **Deliverable**: a hypothesis with a predicted effect, not an
   implementation, and a request to mark each step as observed or inferred.

## 4. Protect the session

- Let long runs execute asynchronously (`invoke_subagent`, or `run_command`
  with a short `WaitMsBeforeAsync` and `NotificationTimeoutSeconds`) and end
  your turn to wait for the reactive notification. Never poll with shell
  `sleep` loops; use `schedule` if a timer is genuinely needed.
- Do not edit source in the same working tree while a full test suite runs on
  it. The commit must match the tree the suite validated, so either queue the
  edit or isolate parallel editors with `Workspace: "share"` or `"branch"`.
- If a subagent stops on a rate, quota, or capacity limit, relaunch only the
  unfinished slice on a lighter model (`flash` or `flash_lite`). Do not repeat
  work that already completed.
- Batch independent tool calls into one turn instead of many one-step turns.

## 5. Measure before you believe

- **Write the predicted number before running.** The gap between prediction and
  result is the clue.
- **Change one variable per measurement.** Two changes measured together can
  hide which one mattered.
- **Keep a control** that the change must not affect, and compare its output
  byte for byte (`cmp`), not just the headline metric.
- **Chase the first divergence.** A late collapse is usually the tail of an
  early cascade, and the early case is small enough to check by hand.
- **Grep before you code.** Confirm a flag or path is actually reached. Read the
  code; do not trust the config value alone.
- Record the commit each measurement was taken at.

## 6. Commit discipline

- Review `git diff --cached` before each commit, not just the file list.
- Do not `git add` a file another worker has open.
- One fix per commit, with its test, its measured numbers, and its status entry.
  Keep the suite green before each commit.
- When a conclusion is wrong, amend the record in place and say what it was.
  Note the scope a conclusion covers, not just the verdict.

## 7. Keep two files

Keep these in the workspace (or in the conversation's artifact directory when
they shouldn't be committed to the repo):

- A **status file** (the record): a resume section at the top for a fresh
  context, a scoreboard, then findings newest first with mechanism, fix,
  prediction, and measurement. Update it after every measurement.
- A **strategy file** (the procedure): how to proceed next time, and the
  anti-patterns with the incidents behind them. Update it when a method lesson
  is learned, not when a number changes.

Use `update_steps` and `update_focus` to keep live progress visible, tell the
user in one line what you are about to do, give brief updates while background
work runs, and end each turn with a recap that stands alone.
