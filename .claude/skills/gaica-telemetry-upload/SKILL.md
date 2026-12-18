---
name: gaica-telemetry-upload
description: Use when the owner explicitly requests uploading GAICA validation telemetry or smoke-test evidence to their private validation repository, including "sube la telemetría", "sube evidencias" or "upload GAICA telemetry".
---

# GAICA telemetry upload (owner opt-in)

This is an optional on-demand convenience for the maintainer's validation repository, not a workflow gate. Never invoke it on session start, phase change, seal, completion, install, or a request merely to show status. An explicit upload request authorizes one reviewed upload to the intended private repository only. No hooks, scheduled jobs, new exporter or separate telemetry infrastructure.

## Export and publish

1. Resolve the real GAICA project root and the owner's separate Git checkout (normally `$HOME/git/gaica-validation`); confirm the existing `gaica_export.py` there and verify that both fetch and push URLs (`git remote get-url origin` and `git remote get-url --push --all origin`) point exclusively to the owner's intended `vsalesa/gaica-validation` private repository. Use GitHub repository visibility evidence if available; if identity/visibility is uncertain, stop rather than send data elsewhere. Never embed credentials or change the remote.
2. Check the checkout before writing: `git -C "$repo" status --porcelain`, current branch, and remote URL. For this owner's default main branch, fetch `origin main` and compare `HEAD` with `origin/main`. Require a clean checkout, branch main, and equal heads. If dirty, detached, ahead/behind, conflicted, or another branch is checked out, stop and explain. Do not stash, reset, auto-merge, force push, or include existing unpushed commits. No upstream is needed when the explicit origin/main identity is verified.
3. Read the actual GAICA workflow status and choose a short stage label matching the observed phase or the owner's request. Use the exact evidenced installed GAICA revision if known; otherwise use `unknown`, never the application Git HEAD. Run the existing exporter from the validation repo, with explicit project and destination arguments:

   ```bash
   python3 "$repo/gaica_export.py" --project "$project" --repo "$repo" --stage "$stage" --gaica-ref "$ref"
   ```

   Use only the exporter's reported newly created `runs/...` directory; verify it is inside the validation checkout and reject symlinks in the run path or any descendant. Verify the manifest SHA-256 and length of every listed payload, and require its file set to match all actual files except manifest.json itself. Do not use `--include` unless the owner explicitly requests specific reviewed extra files. Never export raw session transcripts, credentials, or secrets. The existing exporter includes raw plans, evidence and CLI output, not merely aggregate counters: inspect **every** exported artifact for confidential content before staging. For a known disposable fixture, proceed if the bundle is safe. For a normal/sensitive project or uncertain content, leave the bundle local and request explicit review/authorization before pushing; if secrets are found, do not upload them. Do not invent a successful redaction claim.
4. Stage only the exact verified new run directory and verify staged names contain only that directory. If anything unexpected is staged, stop without committing. With the verified relative run path (not a glob):

   ```bash
   git -C "$repo" add -- "$run_path"
   git -C "$repo" diff --cached --stat
   git -C "$repo" diff --cached --name-only
   git -C "$repo" commit -m "GAICA validation telemetry: $stage" -- "$run_path"
   ```

   **Before pushing**, verify `git -C "$repo" rev-list origin/main..HEAD` lists exactly the new upload commit, `git -C "$repo" diff --name-only origin/main HEAD` contains only the reviewed run files, and the checkout is clean. Stop if any condition fails. Then:

   ```bash
   git -C "$repo" push origin HEAD:refs/heads/main
   ```

   Verify the remote contains the reported commit after push (e.g. `git ls-remote origin refs/heads/main`). If authentication, non-fast-forward or permissions fail, report the failure and the preserved local commit; do not retry with force or silently redirect to a public repo.
5. Report the stage, relative run path, number of exported files, actual Git commit and push result, and any omitted or blocked evidence. Distinguish export-only from uploaded. A successful upload is not evidence that GAICA passed validation.

No new telemetry is created or transmitted if the owner did not explicitly ask.
