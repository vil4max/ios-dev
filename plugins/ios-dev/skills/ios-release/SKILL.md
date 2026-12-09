---
name: ios-release
description: "Ships an iOS app to TestFlight or the App Store: version and build numbers, signing, Fastlane, upload and App Review. Use when preparing a release, bumping MARKETING_VERSION or the build number, or uploading a build."
disable-model-invocation: true
---

# iOS Release

Use the project's existing release pipeline. Preparation, local verification,
TestFlight upload, App Review submission and production publication are distinct
outcomes. Permission for one does not authorize the next. Do not install Fastlane,
change signing, add credentials or configure a new delivery pipeline implicitly.

The version, the `v` tag and the GitHub Release come from `/ios-dev:release`.
This skill covers only the store side: TestFlight and App Review.

## Inputs and readiness

Read project release instructions and identify the source revision, version/build,
artifact, environment, requested stage, required evidence and direct authorization.
List unresolved acceptance decisions and explicitly permitted deviations. If a
required capability is uncertain, probe it read-only before relying on it.

**Versioning (owner rule):** `MARKETING_VERSION` is always three numbers,
`MAJOR.MINOR.PATCH` (`1.0.0`, never `1.0`), in every target and configuration
of every app; tags repeat it (`tf-1.0.0-1`, `v1.0.0`) and `tf-check.sh`
blocks anything else. A feature release raises `MINOR` and resets `PATCH` to
0; a fix-only release raises `PATCH`; `MAJOR` changes only when the owner asks.
An app never released on the App Store ships demo betas `0.0.1`, `0.0.2`, ...
(each TestFlight beta of a new build raises `PATCH`; `feat` and `fix` make no
difference before the first release) and becomes `1.0.0` with its first App Store
release. Read whether the app is already on the App Store
from App Store Connect or the project's release notes, never from the version
number alone; when unknown, ask the owner.
When `MARKETING_VERSION` changes, reset
`CURRENT_PROJECT_VERSION` to **1**. Within the same marketing version, use a build
number higher than those already uploaded. Check the actual upload state rather
than inferring it from a local counter.

Use the project's own documented release commands. The tag check (the app's
`ci_scripts/tf-check.sh`; a reference copy is in the plugin repository's `ci/`)
validates a TestFlight tag against the commit; it uploads and submits nothing. Do
not assume every project has the same commands, and do not install or update
tooling to compensate.

## Prepare and verify

1. Identify the project-specific build, signing, metadata, screenshots and release
   notes requirements. Check current Apple documentation (Apple's Xcode
   plugin or the Apple Developer site) when a platform or App Store rule affects the
   decision; do not rely on fixed
   review-duration estimates or generic release examples.
2. Run `ios-verify --base <the last release tag>` (lint covers what changed since
   that release; plain `ios-verify` when there is no tag) and the project's other
   required checks on the actual candidate commit, and keep the workspace clean
   while they run. Do not weaken a check to get a pass, and do not reformat the app
   on the candidate commit: legacy code the release did not touch is not part of
   its gate, and a formatting pass is its own earlier, reviewed commit.
3. Where the project requires a candidate acceptance record, resolve it and verify
   identity, mandatory rows, actual check results and open manual/device gates. If a required
   record is absent, report the missing requirement rather than inventing a pass.
   Do not prescribe a universal record schema or implement an app-specific gate here.
4. Inspect required CI steps at the candidate SHA. A green workflow containing an
   advisory or skipped step does not establish that step's acceptance.
5. Verify live UI using the app's release scenarios and manifests. Isolated
   screenshots can omit root navigation, safe areas and controls. Keep simulator,
   physical-device, CarPlay and accessibility evidence distinct. Unresolved manual
   checks may allow TestFlight only when the project's stage contract permits it;
   they do not automatically permit submission.

## Compare all App Store Connect metadata

Required before every App Review submission, a fix-only one included. App Store
Connect carries every field over from the previous version, so a claim that went
stale releases ago stays published unless this step reads it. Read each field
against what this build does, not against the last submission:

- **App Review notes:** data sources and hosts, what is downloaded or sent, the
  flows and what each surface does, timings (refresh, staleness), sign-in and the
  demo account (it still signs in), and what is new in this version.
- **App Privacy answers** against every `PrivacyInfo.xcprivacy` in the app and its
  extensions, and the project's analytics or data documentation: every collected
  data type and its purpose, linking and tracking. A data type the build starts
  collecting goes into App Privacy before that build is submitted.
- **Listing, in every localization:** description, keywords, promotional text and
  subtitle.
- **URLs:** Support, Marketing and Privacy Policy; each one opens and is current.
- **Review contact** and the sign-in required setting.

Fix what drifted, and update the project's own copy of these fields (its release
or store documentation) in the same release. Report a table: each field compared,
its result (unchanged, changed, not checked and why) and the change made. A public
change, such as the privacy label or listing text, needs the owner's yes in that
app's session before it is saved; review notes and the review contact are not
public. A field that cannot be read stays `not checked` and blocks the submission
until the owner reads it.

## Authorized delivery

Run only the established command for the authorized stage. Preserve the mapping
from source revision to tag/build/artifact; a later status commit is not the
source of an earlier build. Recheck the candidate immediately before handoff:
rerun `ios-verify --base <the last release tag>` on that commit.

Inspect the actual service result. A prepared metadata package does not prove
App Store Connect saved it; a queued build is not an available TestFlight build;
submission is not publication. Distinguish direct API evidence from an owner's
notification. If browser automation is unavailable, give the concrete manual
handoff and leave persistence unverified. Do not bypass host safety restrictions.

Before a production action, establish the project's observation and recovery
method. Consider feature disablement or a forward fix where rollback is not
supported; an older binary does not necessarily undo persistent data changes.
Do not promise platform capabilities without checking them.

## TestFlight by tag

Every app uses the tag-gated model (reference templates: `ci/` of the plugin's
source repository): a push to `main` requests no build; an annotated
`tf-MAJOR.MINOR.PATCH-BUILD` tag on a verified commit moves the `testflight`
branch that Xcode Cloud archives; a `vMAJOR.MINOR.PATCH` tag only marks the
submitted commit.

- An agent may create and push the `tf-` tag, and only after `tf-check.sh`
  prints `Ready` for a commit already on `origin/main`, and `ios-verify result --committed`
  exits 0 on a checkout of that commit: the last full gate passed on exactly that tree
  (a gate older than an edit, a branch switch or a `reset --soft` does not count). The `v` tag and the App
  Review submission stay with the owner. A project `AGENTS.md` that still says
  only the owner tags is stale; follow it until its owning session updates it.
- The release-prep commit is the head of its own push, or it never gets a tests
  run of its own and cannot be tagged.
- The annotation is the round's What to Test: observable pass/fail checks plus
  what was not verified.
- The tag requests a build; it is not evidence of one. Report the workflow run
  that moved `testflight`, then the build's actual state in App Store Connect,
  or say that it was not observed.

## Outcome and stop conditions

Report the completed stage, exact candidate/build identity, checks actually run,
remaining acceptance, external-state evidence and next authorized action. After
publication, verify the intended version and original user scenario through the
project's observation procedure; if not possible, report that gap.

Stop dependent delivery on missing authorization, candidate mismatch, failed
required checks or unresolved stage-blocking acceptance. Continue independent
preparation within scope. Apply the existing bounded repair loop to in-scope
failures; no repeated upload, automatic public release or new credentials merely
to escape a blocker.

## Resources

- `references/release-notes-guidelines.md` — App Store "What's New" wording:
  output shape, filtering and language guidance for the changelog flow.
