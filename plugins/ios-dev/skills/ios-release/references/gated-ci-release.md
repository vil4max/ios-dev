# Gated CI release: GitHub Actions tests, Xcode Cloud ships

Scheme for an iOS app that tests in GitHub Actions and archives in Xcode Cloud without
signing secrets in the repository. It has carried tagged releases to the `release`
branch and through App Review in production apps.

Record the adopted scheme in the app as an ADR (`docs/decisions/`) plus the release runbook
(`docs/operations/release.md`); the Xcode Cloud settings live outside the repository, so the
ADR carries a table of them.

## Branches

| Branch | Moved by | Condition | Xcode Cloud workflow |
|---|---|---|---|
| `main` | people and agents, through PRs | — | none |
| `testflight` | `promote-testflight` job | `Tests` passed for a push to `main`; fast-forward only | "Internal TestFlight (verified main)" |
| `release` | `scripts/promote-release.sh` | annotated `vMAJOR.MINOR.PATCH` tag, version matches, commit on `main`, its own `Tests` run succeeded; fast-forward only | "App Store candidate (release tag)" |

Nobody pushes, force-pushes, resets, or deletes `testflight` / `release` by hand. Only the
owner (or an agent with explicit per-release owner permission) creates version tags.

## GitHub Actions `tests.yml`

- Pin the toolchain: `DEVELOPER_DIR: /Applications/Xcode_<version>.app/Contents/Developer`,
  `runs-on: macos-<version>`, a named simulator and OS. Boot the simulator in the background
  before building and wait with `xcrun simctl bootstatus "$SIM_UDID" -b` before
  `test-without-building`.
- Signing: prefer ad-hoc `CODE_SIGN_IDENTITY=- DEVELOPMENT_TEAM=`. With
  `CODE_SIGNING_ALLOWED=NO` the test host has no Keychain access and Keychain-backed tests
  fail.
- Concurrency: one group per commit on `main`, cancellation only for pull requests. A release
  tag needs a finished run for its exact commit; `cancel-in-progress` by ref turns it into
  `cancelled`.

```yaml
concurrency:
  group: tests-${{ github.event_name == 'pull_request' && github.ref || github.sha }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}
```

- Final job:

```yaml
  promote-testflight:
    needs: [unit-tests]            # every required job, e.g. snapshot tests and a scan
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    permissions:
      contents: write
    steps:
      - uses: actions/checkout@<pinned sha>
        with:
          fetch-depth: 0
      - run: |
          if git fetch origin testflight 2>/dev/null \
            && git merge-base --is-ancestor "${GITHUB_SHA}" FETCH_HEAD; then
            exit 0
          fi
          git push origin "${GITHUB_SHA}:refs/heads/testflight"
```

A push made with `GITHUB_TOKEN` does start Xcode Cloud (verified); it does not start other
GitHub workflows. Write `${GITHUB_SHA}:refs/…` with braces: in zsh `$VAR:r` is a modifier.

## `release.yml` and `promote-release.sh`

`release.yml` runs on `push: tags: ["v*.*.*"]` and `workflow_dispatch` (input `tag`), with
`permissions: actions: read, contents: write`, `GH_TOKEN: ${{ github.token }}`, and a
non-cancelling `release` concurrency group. The script, in order:

1. Tag matches `^v[0-9]+\.[0-9]+\.[0-9]+$` and is annotated (`git cat-file -t` is `tag`).
2. Exactly one `MARKETING_VERSION` in `project.pbxproj` (or Xcode 27.2's JSON `project.xcproj`) at the tagged commit equals the tag.
   If extensions legitimately differ, narrow the check to the app target; do not drop it.
3. The commit is an ancestor of `main`.
4. The `Tests` workflow run for a push of that exact SHA to `main` succeeded
   (`gh api repos/$GITHUB_REPOSITORY/actions/workflows/tests.yml/runs?head_sha=…&event=push&branch=main`).
   States: `success` → continue; `failure` → fail fast; `pending`, `cancelled`, `missing` →
   wait (default 45 × 60 s), then fail with a specific message. Ancestry of `testflight` alone
   is not enough: a later green commit would promote past a red tagged commit.
5. Guard: the commit is on `testflight`.
6. Fast-forward `release` (`git push origin "${sha}:refs/heads/release"`); if `release`
   already contains it, exit 0.

Tag the commit that was pushed to `main` (for a PR, the merge commit); a commit inside a
multi-commit push has no run of its own.

Test the script before rollout against a local bare remote with the real API: green run with
`testflight` behind, promote, repeat, commit without its own run, version mismatch,
lightweight tag, bad format, and a stubbed `gh` for failed, pending and cancelled.

## Xcode Cloud (App Store Connect → Xcode Cloud → Manage Workflows)

| Workflow | Start condition | Actions | Post-action |
|---|---|---|---|
| Internal TestFlight (verified main) | Branch Changes → exact branch `testflight` (the "Branches" entry, not "beginning with"), auto-cancel on | Archive - iOS, distribution App Store Connect; **no Test action** | TestFlight internal group |
| App Store candidate (release tag) | exact branch `release` | same | same |

- Names say which commits get built; both workflows share upload mechanics, so those do not
  name them. Descriptions name the gating GitHub workflow, the branch, the target, and "Does
  not run tests".
- Rollout order: add GitHub tests and see them green → remove the Xcode Cloud Test action →
  switch the start condition to `testflight` and create the release workflow → merge the
  promotion jobs. Switching after merging would build `main` once more without the gate.
- The "may only exist locally" warning is expected until CI creates the branch.
- The Builds page keeps a `main` group with pre-switch builds; it is not a workflow.
- These are account settings: change them only with explicit owner approval, and update the
  ADR table in the same change.

## Releasing

1. Bump `MARKETING_VERSION` per the project versioning rule; reset the build number for a new
   version (Xcode Cloud assigns the uploaded build number).
2. Merge release notes (`docs/operations/releases/<version>.md`) through a PR; push the
   annotated tag on that merge commit. The script waits for `Tests`.
3. When the "App Store candidate" build finishes and processing completes, in App Store
   Connect: set the version record's version string, What's New per localization, select that
   build (not an earlier "Internal TestFlight" build of the same version), Add for Review →
   Submit for Review. Submission is an irreversible outward action: owner permission first.

## Failure handling

| Symptom | Action |
|---|---|
| `Tests` red on `main` | `testflight` stays put; fix on `main` |
| `promote-testflight` / `release` push rejected | branch has a commit not on `main`; stop, owner decides; never force-push |
| "does not match MARKETING_VERSION" / "annotated" / "not on main" | owner replaces the tag |
| "Tests failed" | fix on `main`, bump PATCH, tag the fixed commit |
| "was cancelled" | `gh run rerun <id>`, then run `Release` manually with the tag |
| no run / timeout | tag the pushed commit, or wait for green and rerun `Release` |

## Agent operation notes

- Before the first push, run the workflow's `xcodebuild` commands locally in `bash` (zsh does
  not word-split `$FLAGS`); delete scratch `build/` output afterwards — SwiftLint scans it.
- App Store Connect in an embedded browser: sign-in is lost when the pane closes or a new tab
  opens, and the agent cannot sign in; screenshots fail while the pane is hidden. Text fields
  may ignore select-all/delete keystrokes: set selection, type, and read the values back
  before Save.
- A Swift `switch` over SDK enums built by two Xcode versions (local vs pinned CI): guard new
  cases with `#if compiler(>=…)` instead of dropping `@unknown default`.
