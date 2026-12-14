# Deploy Documentation Workflow

**File:** `docs-deploy.yml`

## Overview

Builds the MkDocs documentation site and publishes it to `gh-pages` using [mike](https://github.com/jimporter/mike). Release documentation and manual dev previews run in this standalone workflow with their own run status and a shared README badge.

## Triggers

- `workflow_dispatch`, automatically requested by `create-github-release.yml` after release creation, or started manually.
- Pushes to `main` or feature branches do not deploy documentation.
- Separately created GitHub releases do not trigger this workflow.

## Release Documentation

The release workflow dispatches this workflow on the default branch with `tag_name` set to the created release tag. The documentation workflow checks out that exact tag, deploys to `vX.Y.Z`, updates `latest` and sets `latest` as the site's default version.

The optional `tag_name` input must use the format `vX.Y.Z`. To retry a release deployment manually:

```bash
gh workflow run docs-deploy.yml --ref main -f tag_name=v1.2.3
```

Dispatch creates a separate workflow run; the release workflow does not wait for documentation deployment to finish. A documentation failure is reported by this workflow and its badge, not by the completed release workflow.

## Preview a Feature Branch

1. Open **Actions** and select **Docs: Deploy documentation**.
2. Click **Run workflow** and select the feature branch.
3. Leave `tag_name` empty and start the workflow, then select `dev` in the documentation version dropdown.

Alternatively:

```bash
gh workflow run docs-deploy.yml --ref feature/branch-name
```

The workflow must exist on the repository's default branch before it can be triggered manually. The selected branch must also contain the workflow. Repository write access is required.

The preview is public. Each manual deployment replaces the shared `dev` preview, including previews from other branches. Release versions, the `latest` alias and the site's default version remain unchanged.

## What It Does

1. Validates the optional release tag and checks out either that tag or the selected branch's workflow commit, with repository history (`fetch-depth: 0`, required for the `gh-pages` branch history used by `mike`).
2. Installs dependencies with `uv` using the `docs` dependency group from `pyproject.toml`.
3. With no tag, runs `mike deploy --push dev`. With a tag, runs `mike deploy --push --update-aliases "$RELEASE_TAG" latest` and `mike set-default --push latest`.

Dev and release deployments share the `docs-gh-pages` concurrency group to prevent simultaneous writes. Running deployments are not cancelled. With `queue: max`, up to 100 pending deployments can wait instead of replacing one another; additional deployments are cancelled when the queue is full.

## Status Badge

The README badge points to `docs-deploy.yml`, covering this workflow rather than the release workflow. GitHub prefers runs on the default branch for an unfiltered badge; a feature-branch preview does not necessarily replace the displayed default-branch status. Open the workflow's run list for individual release and preview results.

## Required Permissions

- `contents: write` (push to `gh-pages`)

## Local Run

```bash
uv sync --group docs
uv run mkdocs serve
```

## Related Workflows

- Started by: [create-github-release.md](create-github-release.md) (dispatches a separate release documentation run)
