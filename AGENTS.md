# Project working instructions

## Automatic commits and GitHub synchronization

The repository owner requested automatic commits and GitHub synchronization.
After each completed change to this project:

- Run the checks appropriate to the change and inspect their results.
- Commit the relevant source, tests, documentation, and configuration changes.
- Push the commit to the current working branch on `origin`, setting its upstream
  if necessary. Do not automatically merge into another branch or force-push.
- Exclude credentials, personal projects, local audit output, generated decks,
  installed fonts, model files, and virtual environments. Small intentional test
  fixtures may be committed.
- Report the commit and whether the push succeeded. If authentication or network
  access prevents pushing, retain the local commit and state the blocker.
- After pushing, check GitHub Actions for that exact commit and wait for the
  Python matrix to finish. Report local tests, push, and remote CI separately;
  do not treat a successful push as passing CI. If CI fails, investigate and
  fix it; if its status cannot be retrieved, state that it is unverified.

This is standing authorization; do not ask for routine commit/push confirmation.
Do not create a recurring scheduler or background watcher for this workflow.

## GitHub Releases

The owner requests a GitHub Release for every completed change on main,
including documentation and configuration changes. Keep the public notes in
`.github/windows-release.md` current with each change. Use concise Chinese and
include any changes to installation or compatibility.

On every push to main, `tests.yml` runs the Python matrix and the reusable
Windows build in parallel. Only after both pass does it publish the verified
ZIP and SHA-256 as a new numbered Windows prerelease for that exact commit.
Do not push a separate tag, replace historical downloads, or publish branch
or pull request builds. The workflow handles publication without a local token.

After pushing, verify the publish job, the public release tag's commit and both
downloadable assets. Include the release link in the final report. If publication
fails, investigate and retry or fix the workflow. Report any unresolved blocker
separately from push and test results.
