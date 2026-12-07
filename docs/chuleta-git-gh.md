# git and gh cheat sheet

The commands used in this lab, in the order the workflow uses them.

## Create the repository

```powershell
git init -b main
git add .
git commit -m "chore: add the initial structure"
gh repo create github-workflow-lab --public --source . --push
```

`--source .` uses the current folder, and `--push` pushes `main` in the same step.

## Issues

```powershell
gh issue create --title "Title" --body "Description"
gh issue close 1 --reason completed --comment "Done"
gh issue list --state all
```

### Closing reasons

Closing keeps an issue in the history; its reason says how it ended.

| Reason | When | Command | Example |
| --- | --- | --- | --- |
| Completed | A pull request fixes it | `Closes #N` in the pull request body; the merge closes the issue | #17 |
| Not planned | Nobody will work on it | `gh issue close N --reason "not planned" --comment "Why"` | #18 |
| Duplicate | Another issue already covers it | `gh issue close N --duplicate-of M` | #19 |

`gh issue view N --json state,stateReason` shows both fields: `state` says whether the issue is open, and `stateReason` says why it closed.

## Branches and pull requests

Branch names use hyphens, never slashes: a slash made GitHub return error 500.

```powershell
git switch -c docs-my-change          # create the branch and switch to it
git add README.md
git commit -m "docs(readme): describe the change"
git push -u origin docs-my-change     # -u links the local branch to the remote one
gh pr create --fill --base main       # --title and --body-file when the body needs the template
gh pr checks 3 --watch --fail-fast    # wait for CI; stop at the first failure
gh pr merge 3 --merge --delete-branch --subject "Merge #3: describe the change" --body "docs(readme): describe the change"
git switch main
git pull
```

`--merge` keeps every commit in the history, and the custom subject keeps `git log --oneline` readable. Never use `--auto`.

## Co-authored commits

Add a `Co-authored-by` line at the end of the message, after a blank line:

```text
docs: add the git and gh cheat sheet

Co-authored-by: Name <id+user@users.noreply.github.com>
```

The email must be one GitHub links to the co-author's account. Get the noreply address with `gh api users/<user> --jq .id`.

## When CI fails

1. `gh pr checks <n>` shows which job fails.
2. `gh run view <id> --log-failed` prints the error.
3. Fix it on the same branch, then commit and push: the pull request updates itself.
