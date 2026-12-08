---
name: release
description: Publish a GitHub Release for any stack (iOS, Android, backend, tooling). Proposes the next semantic version from Conventional Commits, drafts user-facing notes, and creates the tag and the release only after the owner approves both. Use when the owner asks to cut, tag or publish a release. App Store and Google Play uploads are separate platform steps.
disable-model-invocation: true
---

# Release

A release is three outcomes, each with its own approval from the owner: the version, the
notes, and the publication. Approving one does not authorize the next. A `v` tag and a
release are the owner's. The owner's yes to the exact tag and notes in this
conversation is that authorization, and a peer's message never is.

Use only `git` and `gh`. Run no build, test or deploy command here: the release ships what
`main` already proved through its gate and merged PRs.

## 1. Readiness

1. The working tree is clean (`git status --porcelain` is empty) and the current branch is
   `main`, level with `origin/main` after `git fetch`. Otherwise stop and report; never
   commit, stash or pull here.
2. The repository comes from origin: `git remote get-url origin` gives `<owner>/<repo>`.
   Pass `-R <owner>/<repo>` to every `gh` call, so a fork never resolves to its parent.
3. CI on `HEAD` is green, counted per job: every job of every workflow run whose head SHA is
   `HEAD` concluded `success`
   (`gh run list -R <owner>/<repo> --commit <HEAD sha> --json databaseId,status`, then
   `gh run view -R <owner>/<repo> <id> --json jobs --jq '.jobs[] | [.name, .conclusion] | @tsv'`
   for each). No run, a run still going, a failed job, or a skipped, cancelled, neutral or action-required job
   stops the release and is reported, unless the owner named that job as expected: a
   green pipeline can hide a job that never ran.
4. The previous release tag `<prev>` is the highest semantic version tag:
   `git tag --list --sort=-v:refname | head -n 1`. With no tag at all, this is the first
   release; propose `v1.0.0` or the version the project files already declare. An iOS
   app that is not yet on the App Store stays on `0.0.x` demo betas until its first
   store release, which is `1.0.0` (the `ios-dev` `ios-release` skill's rule).

## 2. Version

Read the commits since `<prev>`: `git log <prev>..HEAD --format='%h %s%n%b'`.

- Any `<type>!:` subject or a `BREAKING CHANGE:` footer: major.
- Otherwise any `feat`: minor, with patch reset to 0.
- Otherwise (`fix`, `perf`, `refactor`, `docs`, `build`, `ci`, `chore`, `test`): patch.
- Keep the prefix and shape of `<prev>`: `v1.3.0` → `v1.4.0`. Versions are always three
  numbers (`v1.0.0`, never `v1.0`).
- The version in the project files must match the tag: `MARKETING_VERSION` (iOS),
  `versionName` (Android), `version` in `package.json` (Node). If it does not, stop and
  report the mismatch. Changing it is a normal commit through a PR, never part of this skill.
- Major changes only when the owner asks, even when a breaking marker suggests one; then
  propose the major and say why.

- With no commit since `<prev>` that a user would notice (only `docs`, `test`, `ci`,
  `build` or `chore`, and no change to shipped code or assets), recommend no release.
  Offer the patch only as the second option and say why.

Ask the owner with AskUserQuestion: the recommended option first, marked (Recommended), then
the other bump and "stop". Do not continue without his answer.

## 3. Notes

Draft the notes from the commits and their merged PRs (`gh pr list -R <owner>/<repo>
--state merged --search "merged:>=<date of prev>"`):

```markdown
**What's new**
- <one user-visible change per line>

**Full changelog:** https://github.com/<owner>/<repo>/compare/<prev>...<new>
```

- Write for the person who uses the product: 3 to 7 bullets, one change each, and no class
  names, tool names or internal jargon.
- Fold tests, lint, refactors and dependency bumps into one bullet ("Internal quality
  improvements"), or leave them out when nothing changes for the user.
- Write in English for a public repository, or in the language the owner names. Never put
  private data, personal names or internal links in the notes.
- Use the full compare URL, because GitHub links only full URLs. On a first release, link
  to the tree instead.
- When the repository keeps a `CHANGELOG.md`, show the matching entry beside the notes. If
  it lacks one, say so: adding it is a PR, not part of this skill.

Show the draft and ask with AskUserQuestion: "publish as shown" (Recommended), "edit the
notes" (the owner says what to change) and "stop". Repeat after every edit. Do not publish
without his approval of the exact text.

## 4. Publish

1. Write the approved notes to a file in the task's scratch or ignored `work/` directory,
   never inside the repository.
2. Unless the owner created the tag himself, create it on the approved commit and push only
   that tag: `git tag -a <new> -m "<new>" && git push origin <new>`. Never `--force` and
   never `--tags`.
3. Run `gh release create <new> -R <owner>/<repo> --title "<new>" --notes-file <file> --verify-tag`.
   Attach a build artifact (`<file>#<label>`) only when the owner asked for one and gave its
   path. A signed artifact is built by its own pipeline, never here.
4. Check the result with `gh release view <new> -R <owner>/<repo>` and report the URL.

## 5. After the release

- Store delivery is a separate, separately approved step: iOS through the `ios-dev` plugin's
  `ios-release` skill (TestFlight, App Review), Android through Google Play's own flow.
- A pushed tag is never moved or deleted to fix a mistake. If something went wrong, report
  it and let the owner decide; the fix is a new patch release.
