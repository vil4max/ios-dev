# Retro inputs (implement)

Read only when the person asks for the retro to draw on PR review history or session transcripts.

`## Inputs` names each source, its window and what it held; a source that cannot
be read is `not available: <reason>` (no PR, no `gh`, offline, nothing kept),
one that holds nothing is `none in the window: <window>`, never filled in:
- **Human review.** This feature's PR has no human review yet, so read the PRs
  merged since the previous retro: the window starts at the date of the newest
  other `<output>/specs/*/retro.md` (its modification date), or with none at 30
  days before Base's commit date. List them with
  `gh pr list --state merged --limit 1000 --search "merged:>=<date>"`; per PR
  read, each with `gh api --paginate`,
  `repos/{owner}/{repo}/pulls/<n>/comments` (inline review comments),
  `repos/{owner}/{repo}/pulls/<n>/reviews` (review bodies) and
  `repos/{owner}/{repo}/issues/<n>/comments` (conversation), leaving out
  bots. Record the PR numbers.
- **Session transcripts.** Claude Code keeps each session as JSONL in
  `~/.claude/projects/<project>/` (under `$CLAUDE_CONFIG_DIR/projects/` when
  `CLAUDE_CONFIG_DIR` is set), where `<project>` is the working directory's path
  with every non-alphanumeric character replaced by `-`, so each worktree has its
  own folder, and deletes them after 30 days by default (`cleanupPeriodDays`).
  The format is internal and changes between versions: search the files changed
  since Base with `grep` for the owner's corrections and refused or rejected
  steps, and never parse them as a contract. Quote at most one line per hit and
  never a secret.
