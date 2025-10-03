# Release Guide

This guide covers how to release new versions of dinosphinx to PyPI and npm.

## Prerequisites

### PyPI
1. Create an account on [PyPI](https://pypi.org)
2. Create an API token at https://pypi.org/manage/account/token/
3. Add the token as `PYPI_API_TOKEN` in GitHub repository secrets
4. (Optional) For testing: Create a Test PyPI account and token, add as `TEST_PYPI_API_TOKEN`

### npm
1. Create an account on [npmjs.com](https://www.npmjs.com)
2. Create an access token at https://www.npmjs.com/settings/~/tokens
3. Add the token as `NPM_TOKEN` in GitHub repository secrets

## Release Process

### 1. Prepare the Release

Update the version number in both packages:

```bash
# Update Python package version
# Edit pyproject.toml and change the version field

# Update npm package version
cd docusaurus-plugin
npm version <new-version> --no-git-tag-version
cd ..
```

### 2. Update CHANGELOG

Create or update `CHANGELOG.md` with the changes for this version:

```markdown
## [0.1.0] - 2025-01-XX

### Added
- Feature 1
- Feature 2

### Fixed
- Bug fix 1

### Changed
- Change 1
```

### 3. Commit and Push

```bash
git add pyproject.toml docusaurus-plugin/package.json CHANGELOG.md
git commit -m "chore: bump version to 0.1.0"
git push origin main
```

### 4. Create a GitHub Release

1. Go to https://github.com/yourusername/dinosphinx/releases/new
2. Click "Choose a tag" and create a new tag (e.g., `v0.1.0`)
3. Set the release title (e.g., `v0.1.0`)
4. Add release notes (can copy from CHANGELOG.md)
5. Click "Publish release"

This will automatically trigger:
- PyPI publishing workflow (`publish-pypi.yml`)
- npm publishing workflow (`publish-npm.yml`)

### 5. Verify the Release

**PyPI:**
- Check https://pypi.org/project/dinosphinx/
- Test installation: `pip install dinosphinx`

**npm:**
- Check https://www.npmjs.com/package/@dinosphinx/docusaurus-plugin-python-api
- Test installation: `npm install @dinosphinx/docusaurus-plugin-python-api`

## Manual Publishing

### Test PyPI (Manual)

```bash
# Build the package
uv build

# Publish to Test PyPI
uv publish --publish-url https://test.pypi.org/legacy/ --token <your-test-pypi-token>

# Test installation from Test PyPI
pip install --index-url https://test.pypi.org/simple/ dinosphinx
```

### PyPI (Manual)

```bash
# Build the package
uv build

# Publish to PyPI
uv publish --token <your-pypi-token>
```

### npm (Manual)

```bash
cd docusaurus-plugin

# Login to npm (one time)
npm login

# Publish
npm publish --access public
```

## Workflow Dispatch

Both publishing workflows support manual triggering via GitHub Actions:

### PyPI Workflow Dispatch
1. Go to Actions → Publish to PyPI → Run workflow
2. Optionally specify a version to publish
3. This will publish to **Test PyPI** (for testing)

### npm Workflow Dispatch
1. Go to Actions → Publish to npm → Run workflow
2. Optionally specify:
   - Version to publish
   - npm dist-tag (e.g., `beta`, `alpha`, `latest`)

## Version Numbering

We follow [Semantic Versioning](https://semver.org/):

- **MAJOR** version for incompatible API changes
- **MINOR** version for backwards-compatible functionality additions
- **PATCH** version for backwards-compatible bug fixes

Examples:
- `0.1.0` → `0.1.1` (bug fix)
- `0.1.0` → `0.2.0` (new feature)
- `0.1.0` → `1.0.0` (breaking change)

## Pre-release Versions

For alpha/beta releases:

```bash
# Python
# In pyproject.toml: version = "0.2.0a1" or "0.2.0b1"

# npm
cd docusaurus-plugin
npm version 0.2.0-alpha.1
npm publish --tag alpha
```

## Troubleshooting

### PyPI: "File already exists"
- You cannot re-upload the same version to PyPI
- Increment the version number and try again

### npm: "You do not have permission to publish"
- Ensure the package name is available or you have access
- Check that `NPM_TOKEN` is correctly set in GitHub secrets

### Build fails
- Ensure all tests pass: `uv run pytest`
- Check formatting: `uv run ruff format --check .`
- Check linting: `uv run ruff check .`
