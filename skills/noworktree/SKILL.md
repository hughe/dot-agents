---
name: noworktree
description: Work in the current Git checkout and show the finished changes in Skepsis. Use when the user invokes noworktree, says nowt, or asks for this checkout with a Skepsis review.
---

Work in the current checkout without creating a linked worktree. Follow the user's branch instructions and create any needed topic branch here. Preserve existing local changes.

When the changes and applicable checks are ready, open them in Skepsis from this checkout. Use the branch point or the requested comparison base and include the working copy so uncommitted changes are visible.

```sh
skepsis --git --from <base-commit>
```

If the repository documents a Skepsis command that routes review comments to the current session, use that form. Share the full local review URL, including the token fragment, and leave the review open.
