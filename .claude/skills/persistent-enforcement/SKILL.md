---
name: persistent-enforcement
description: Use when sessions resume, context compacts, instructions are forgotten, a model changes, memory conflicts occur, or rework is interrupted.
---

# Persistent policy and execution recovery

Recover the selected configuration (skills, patterns, tools), skill-discovery ledger and approved report path/digest; do not carry a previous task approval into a new architectural task. Read .claude/engineering/routes.json, approved decision, relevant ADRs, policy and current gate state before any new edit. The repository is authoritative; memory is advisory until promoted by a human.

Record task objective, acceptance criteria, selected routes, decisions, files, test commands, previous results, known debt, current phase and unresolved findings using the task-state template. Use .hms-state/ for local transient state; maintain approved decisions and project docs in version control.

On restart/compaction: compare current files with last evidence, re-run affected validation, resume unresolved corrective task, and re-inject concise applicable rules. Never trust a stale pass or conversation summary. If policies conflict, stop and request a decision.

Optional hook adapter supplies short context reminders and persists gate/rework state per session. It cannot guarantee that memory is read or that every tool obeys. External CI and protected policy reviews are essential. Do not modify policy/gate files to satisfy the gate.

With strict workflow enabled, run `python3 .claude/engineering/workflow.py status` before resuming; the active task, frozen candidate matrix, ordered plan and last command receipts supersede conversational memory. Do not initiate a new task to evade a failed slice.
