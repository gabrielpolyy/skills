---
name: app-store-release
description: Prepare, upload and submit an iOS app update for App Store review, including version and build bumps, Fastlane metadata, signing, build attachment, and review submission. Use for App Store or TestFlight release requests.
---

# App Store release

Read the repository's AGENTS.md/CLAUDE.md, Fastfile, Appfile, Deliverfile, and release scripts. Discover the project/workspace, scheme, bundle ID, team, signing configuration, metadata, and credentials from those sources. Preserve existing workspace changes; use the intended release source. A Git tag/CI trigger may build only committed code, while a local archive includes workspace changes.

## Prepare

- Read `MARKETING_VERSION` and `CURRENT_PROJECT_VERSION` for the app and any extensions. Query App Store Connect for live/editable versions and uploaded builds before choosing increments. Follow the repo's numbering convention; do not assume the local build number is the latest.
- Prefer the configured API key. Common env names are `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_PATH`; repositories may store them in gitignored `fastlane/.env.secret`. Load without printing secrets. Resolve the `.p8` path to an **absolute path** for xcodebuild. Never copy credentials into this skill or tracked files.
- With Bundler/Fastlane, `Spaceship::ConnectAPI::Token.create(key_id:, issuer_id:, filepath:)` authenticates; `App.find(bundle_id)` gets the app. For installed Fastlane 2.230, use `Build.all(app_id: app.id, ...)`, or `get_builds(filter: { app: app.id }, ...).to_models`. Inspect installed method signatures if they differ.
- Increment version/build consistently and run repo-required build and relevant tests. Preserve unrelated metadata.
- Compare the release with the last shipped version. Follow [App Review Guideline 2.3.12](https://developer.apple.com/app-store/review/guidelines/#accurate-metadata).
- Use “Improvements and fixes.” only for simple fixes, security updates, or performance improvements. Keep equivalent local text.
- Describe new features and significant product changes in short, accurate bullets. Use supplied notes when accurate and complete. Omit internal details.
- Update `fastlane/metadata/<locale>/release_notes.txt` or the configured equivalent for each supported locale. Verify the uploaded “What's New” text in each language.

## Create version and push metadata

An API-backed Fastlane `upload_to_app_store`/`deliver` call with explicit `app_version`, `skip_binary_upload: true`, and `skip_screenshots: true` can create the editable version and upload text metadata. Inspect the existing editable version first: Fastlane may rename it. Read its release type, scheduled release date and phased release before this call. Use `AppStoreVersion#fetch_app_store_version_phased_release` for the phased release: the default version query omits it. A `No data` error means there is none; stop on any other error. If the version has a scheduled release date or a phased release that the request does not name, stop before the call. The call can change these settings: `automatic_release: false` sets `MANUAL`, and the default `phased_release: false` deletes a phased release (Fastlane 2.241). Pass `phased_release: true` to keep a requested phased release. Do not overwrite a different pending release without resolving the conflict.

Keep `submit_for_review: false` in this call: the build is not uploaded yet. The default end state of this skill is `Waiting for Review` (see Verify and finish). Stop at the draft only if the user asks for an upload only, a draft, or a TestFlight-only build. The default release type is automatic release after approval: approval publishes the app with no further step. Use manual or scheduled release only if the user asks.

## Archive and upload

Use an archive lane only if it permits the checks before upload and submission. Verify this before running it.

Before a local archive, identify the exact release files.

1. Run `git status --short --untracked-files=all` at the repository root.
2. Inspect staged and unstaged changes and each new file. Exclude secrets, credentials, local settings, and unrelated changes. Never print secret values.
3. Use a separate clean checkout for unrelated changes, partially staged changes, staged renames, or staged deletions. Copy only the intended release changes there. Keep the original checkout and index intact. Stop if you cannot separate the changes.
4. Identify required ignored build inputs, including Pods, configuration files, and signing settings. Restore dependencies from lockfiles. Reference credentials by absolute path outside the release tree. Keep secrets out of Git and logs. Verify the configuration and run the required build and tests in the release checkout.
5. List exact repository-relative file paths in the Bash array `release_files`. Include both paths for renames. Never use directories or wildcards. Stop if the list omits a release change.
6. Record `HEAD` and the release tree before the archive. For a clean release, use `git rev-parse 'HEAD^{tree}'`. Otherwise run this function from the release checkout. Stop on any error.

```bash
release_tree() (
  [ "${#release_files[@]}" -gt 0 ] || exit 1
  tmp="$(mktemp -d)" || exit 1
  trap 'rm -rf -- "$tmp"' EXIT
  export GIT_INDEX_FILE="$tmp/index"
  git read-tree HEAD &&
    git --literal-pathspecs add -- "${release_files[@]}" &&
    git write-tree
)
```

For a CI archive, verify the exact commit from the build record. Use that commit for the tag.

Use the repo's working release lane if available. Otherwise use Xcode CLI; an Xcode MCP is optional:

```bash
xcodebuild -project "$PROJECT" -scheme "$SCHEME" -configuration Release \
  -destination 'generic/platform=iOS' -archivePath "$ARCHIVE" \
  -allowProvisioningUpdates -authenticationKeyPath "$ASC_KEY_PATH" \
  -authenticationKeyID "$ASC_KEY_ID" -authenticationKeyIssuerID "$ASC_ISSUER_ID" archive
```

After the archive, repeat the file inspection and tree calculation before upload. Verify required ignored build inputs separately. Stop if files, inputs, `HEAD`, or the tree changed. Check the archive's bundle ID, version, and build before export.

```bash
xcodebuild -exportArchive -archivePath "$ARCHIVE" \
  -exportOptionsPlist "$EXPORT_OPTIONS" -exportPath "$EXPORT_DIR" \
  -allowProvisioningUpdates -authenticationKeyPath "$ASC_KEY_PATH" \
  -authenticationKeyID "$ASC_KEY_ID" -authenticationKeyIssuerID "$ASC_ISSUER_ID"
```

Use `-workspace` instead of `-project` where appropriate. Keep artifacts/logs in an ignored build directory. With current Xcode, export options for direct upload are `method: app-store-connect`, `destination: upload`, `signingStyle: automatic`, the project `teamID`, `uploadSymbols: true`, and **`manageAppVersionAndBuildNumber: false`** to preserve the chosen numbers. Check `xcodebuild -help` for the installed version. Do not enable `testFlightInternalTestingOnly` for an App Store candidate.

Automatic export may use cloud-managed signing; absence of a local Apple Distribution identity alone does not prove uploading is blocked. If API-key export fails with `Cloud signing permission error`, an already signed-in Xcode account may have the required access: retry the export with `-allowProvisioningUpdates` but omit all three `-authenticationKey*` flags. This worked with Xcode 26.6; the API key still handled metadata and build attachment. Diagnose actual signing errors; never revoke working certificates as a routine retry.

## Verify and finish

- Check upload logs, then query the exact version/build until Apple reports `VALID`. If it reports `FAILED`/`INVALID`, investigate instead of repeatedly uploading. After ambiguous transport failures, check for the existing upload before retrying or bumping again. If processing remains pending after a reasonable bounded wait, report that state accurately.
- For an App Store draft, attach the processed build with `AppStoreVersion#select_build(build_id:)` and read the relationship back. Do not mistake successful metadata upload for a binary upload or build attachment.
- Before submission, check the exact version in App Store Connect, including its phased release. If it has a scheduled release date or phased release that conflicts with the request, stop before changing it. A request that names neither conflicts with both. Set the release type to `AFTER_APPROVAL` unless the user asked for manual or scheduled release. For an automatic release, replace a `MANUAL` setting already on the version: `MANUAL` alone is not a release plan. Read the setting back. Verify the release type, any schedule and any phased release against the request. Check that the submit lane preserves the verified setting. Stop before submission if any check fails.
- Submit the version for review, unless the user asked to stop earlier. Use the repo's submit lane if one exists. Otherwise call `upload_to_app_store`/`deliver` with the exact `app_version` and `build_number`, `submit_for_review: true`, `skip_binary_upload: true`, `skip_metadata: true`, `skip_screenshots: true`, `force: true`, and `precheck_include_in_app_purchases: false` (precheck cannot read in-app purchases with an API key). `skip_metadata: true` stops this call from changing metadata, the release type, or phased release; do not pass `automatic_release`, `auto_release_date`, or `phased_release`. These option names are from Fastlane 2.241; inspect the installed version if they differ. If the build has no export-compliance answer (`ITSAppUsesNonExemptEncryption` in Info.plist), stop and ask; do not guess `submission_information`. Then read the version back until its state is `WAITING_FOR_REVIEW`. If precheck fails, another review submission is in progress, or the state does not change, report that state; do not cancel or reject an existing submission without a request.

## Record the release

1. Wait for Apple to report `VALID` before any release commit, tag, or push.
2. For a local archive, repeat the file inspection and tree calculation. Stop if the file list, `HEAD`, or tree changed.
3. For local release edits, run `git --literal-pathspecs add -- "${release_files[@]}"` in the release checkout. Check `git write-tree` against the recorded tree before committing. Stop on a mismatch. Commit the release changes. Verify `git rev-parse 'HEAD^{tree}'` against the recorded tree again. Never commit unrelated work.
4. Create an annotated tag on the verified commit before pushing. Use the repository convention or `v<MARKETING_VERSION>-<CURRENT_PROJECT_VERSION>` (for example, `v1.35-45`). Stop and report any existing tag. Never move it.
5. Push the release branch with the user's `push` helper if available, else `git push`. Preserve the original checkout if you used a separate checkout. Stop on a push conflict. If the helper rebases, retain the original tag and report both commits.
6. Push only the release tag with `git push origin <tag>`.

- Report the App Store Connect link, version/build, processing and draft/review state, the release type (with an automatic release, approval publishes the app with no further step), validation results, the release commit and tag, and any outstanding action. Distinguish App Store upload, TestFlight distribution, review submission, public release, and Git push.
