# Instructions

This repository builds sandboxes.

Agents working on this repository are running inside a sandbox built by this devcontainer. See @oci-env skill.

Any changes requested are not being requested against THIS environment, but against the declarative provisioning in `src/.devcontainer/`, so that they propogate into EVERY environment.

## Version bumps

After making changes, bump the relevent SemVer (`version` in `examples/src/<example>/devcontainer-template.json`). Making changes to common settings (affecting every tag), sync all the examples to an identical patch version (even if that means some examples skip over versions).

- Bump only the examples whose image the change actually reaches. Trace it through the `FROM runtime AS <target>` stages in `src/.devcontainer/Containerfile` and each example's `"image"` tag. Images with no example (e.g. `devops`) need no bump.
- Patch for fixes, pins and config tweaks. Minor when an image or example gains a tool or capability.
- Put the bump in the same commit as the change it describes.

## Commit / push / branch workflow

When the user says "submit", "commit this", "push it" or similar, they mean the whole thing below, not a local commit. Don't stop partway to ask. Stopping after a local commit has frustrated them before.

1. **One branch per logical change, cut from `main`.** Name it after the change in kebab-case (e.g. `pin-sass`). If the work is uncommitted on `main`, or was committed directly to `main`, move it onto the new branch. When you're done, local `main` should match `origin/main` again. Before you discard anything from `main`, check that it really landed on a branch.
2. **Commit** with the version bump included (see above).
3. **Push** with `git push -u origin <branch>`. **Don't open a PR.** The user opens PRs themselves, so give them the link.
4. **Report** using the template below, with nothing else around it. The user reads this to decide what to merge, so leave out git internals (stash, worktrees, SHAs) and jargon. Build URLs from `git remote get-url origin`.

```markdown
**`<branch>`**: <one-line plain-English summary>
- Changed: <files or areas, briefly>
- Version: <example> <old> → <new> (or "no bump: <why>")
- Branch: https://github.com/<owner>/<repo>/tree/<branch>
- Open PR: https://github.com/<owner>/<repo>/compare/main...<branch>
```

If the user corrects a change while its branch is still unmerged, add a commit to that same branch, push it, and report that branch again in the same format.

### After "merged"

This repo rebase-merges, so merged commits get new IDs on `main`. That makes `git branch -d` refuse with "not fully merged" even though the work is in. That's expected. Clean up without making a fuss about it:

1. `git switch main && git pull --ff-only`, then `git fetch --prune`.
2. For each local branch, confirm its content is on `main` (e.g. `git diff main <branch> -- <files the branch changed>` is empty), then `git branch -D <branch>`. If anything differs, keep the branch and say what differs.
3. Reply in one line, e.g. "`main` is up to date; deleted `pin-sass` and `rust-todotxt` locally."

@README.md
