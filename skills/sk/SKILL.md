---
name: sk
description: Open Skepsis (sk) to review the current Git branch against its parent branch through the working copy, with comments sent back to the current Codex conversation. Use when the user asks to show changes in sk or Skepsis.
---

# Skepsis review

Run Skepsis in the worktree containing the change being discussed. If the conversation identifies a topic worktree, use that rather than the primary checkout. Use the `skepsis` executable; `sk` may only be an interactive shell alias.

By default, compare from the current branch's merge base with its **parent branch** through the working copy. Honor an explicit base/range from the user first. Otherwise, use the current branch's PR base (`gh pr view --json baseRefName --jq .baseRefName`). This also handles stacked PRs whose parent is another topic branch. If there is no PR, use a parent established in the conversation or explicit branch-stack metadata. Git's tracking upstream often points to the same topic branch on a remote and must not be treated as its parent. If the parent cannot be determined reliably, ask the user; do not silently substitute `main`.

Prefer the parent branch's remote-tracking ref in the repository owning the PR base (usually `origin/<parent>`); fall back to the local parent branch when that remote-tracking ref is absent. Do not switch branches, rebase, or modify the working tree to launch a review.

From that worktree, when the PR base is available on `origin` (otherwise substitute the resolved parent and its remote):

```sh
review_parent=$(gh pr view --json baseRefName --jq .baseRefName) || exit 1
review_ref="origin/$review_parent"
if ! git rev-parse --verify --quiet "$review_ref^{commit}" >/dev/null; then
  review_ref="$review_parent"
fi
git rev-parse --verify --quiet "$review_ref^{commit}" >/dev/null || exit 1
review_base=$(git merge-base "$review_ref" HEAD) || exit 1
skepsis --git --from "$review_base" --exit-on-close \
  --send 'codex queue --thread "$CODEX_THREAD_ID" --message "$(jq -r .prompt)"'
```

Check that base resolution succeeds before launching. Inspect the changed-file list and confirm it matches the intended review (for a PR, compare with `gh pr view --json files`). Omit `--to` so staged and unstaged edits remain in the diff. Skepsis polls for updates; `--to HEAD` would hide working-copy edits.

Enable `--send` by default. Start inside the current Codex session so `CODEX_THREAD_ID` is inherited, and check that `skepsis`, `codex`, and `jq` are available. Keep the send argument single-quoted: it parses the comment JSON's `prompt` field and queues that text to this conversation when the user clicks **Send**. Replies appear in Codex. **Comment** instead writes a review marker to the source file. If the send dependencies or thread ID are unavailable, explain the missing prerequisite rather than silently opening without Send.

Start Skepsis with `--exit-on-close` in a background terminal session. Leave the session running after returning its link so Skepsis can exit when the last review tab closes. For `exec_command`, use `tty: true` and a short `yield_time_ms` so the command returns a live terminal session ID. Retain that ID to read output or stop this server with Ctrl-C. Prefer this visible terminal over a detached subprocess or nohup daemon. Return the complete printed URL, including `#token=...`, and let Skepsis open the browser by default.

When asked to reopen, check whether this review instance is still serving and reopen its URL, or relaunch if it stopped. When asked to kill or restart, stop only the instance for this worktree, then apply the requested settings. Preserve other Skepsis instances. Stop this review's server when cleaning up its worktree.
