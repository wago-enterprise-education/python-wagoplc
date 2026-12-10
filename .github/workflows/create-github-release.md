# Create GitHub Release Workflow

**File:** `create-github-release.yml`

## Overview

Automatically creates a GitHub release when a pull request from `release/v*` to `main` is merged.

The workflow:

1. Extracts the version from branch name `release/vX.Y.Z`.
2. Extracts release notes for that version from `CHANGELOG.md`.
3. Creates release tag `vX.Y.Z` targeting `main`; the release title is the tag name (`vX.Y.Z`).
4. Calls `build-package.yml` via `workflow_call` with the created tag.
5. Dispatches `docs-deploy.yml` as a standalone workflow run with the created release tag. That workflow checks out the tag, deploys documentation under `vX.Y.Z`, updates `latest` and sets it as the site's default version.
6. After successful completion, `publish-pypi.yml` is triggered via `workflow_run`.

The called build workflow then builds and uploads package files to that release.

## Trigger Conditions

This workflow runs on pull request close events to `main` and continues only if:

- Pull request is merged.
- Source branch starts with `release/v`.

The documentation dispatch job runs only after release creation succeeds. It uses `workflow_dispatch`, which can start a new workflow with `GITHUB_TOKEN`, instead of relying on a new `release` event. Separately created GitHub releases do not trigger this deployment.

Documentation runs independently: dispatch failures fail this workflow, but later documentation build or deployment failures are reported in `docs-deploy.yml` and its README badge. This workflow does not wait for documentation completion, so documentation failures no longer block its successful completion or downstream publishing.

## Version Detection

Branch format:

```text
release/v1.2.3
```

Detected values:

- Version: `1.2.3`
- Tag: `v1.2.3`
- Documentation directory and dropdown version: `v1.2.3`

Existing documentation versions are retained. New patch releases get their own full-version directory instead of overwriting a shared `X.Y` directory.

## CHANGELOG Extraction

Expected section format in `CHANGELOG.md`:

```markdown
## [1.2.3] - 2026-05-18
```

Extraction behavior:

- Starts after the exact matching version heading.
- Stops at the next `## [` heading.
- Uses fallback notes if no section exists.

## Required Permissions

- `contents: write` (create release)
- `pull-requests: read` (read PR metadata)
- `actions: write` in the documentation dispatch job (start `docs-deploy.yml`)

## Troubleshooting

### Workflow did not run

- Verify PR target is `main`.
- Verify source branch starts with `release/v`.
- Verify PR was merged (not only closed).

### Release notes are generic fallback

- Add version section to `CHANGELOG.md` before merging.
- Ensure heading uses exact version in bracket format.

### Release creation failed

- Verify `GITHUB_TOKEN` has repository write access.
- Verify tag does not already exist.

## Related Workflows

- Previous: [start-release-branch.md](start-release-branch.md)
- Next: [build-package.md](build-package.md)
- Then: [publish-pypi.md](publish-pypi.md)
- Documentation: [docs-deploy.md](docs-deploy.md) (standalone release deployment and manual dev previews)
