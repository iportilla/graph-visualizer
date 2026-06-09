# Contributing to Graph Visualizer

Thank you for taking the time to contribute! 🎉  
All types of contributions are welcome — bug reports, feature requests, docs, and code.

---

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Reporting Bugs](#reporting-bugs)
- [Suggesting Features](#suggesting-features)
- [Development Workflow](#development-workflow)
- [Pull Request Guidelines](#pull-request-guidelines)
- [Coding Style](#coding-style)
- [Commit Message Format](#commit-message-format)

---

## Code of Conduct

Be respectful, constructive, and welcoming. Harassment of any kind is not tolerated.

---

## Getting Started

```bash
# 1. Fork & clone
git clone https://github.com/<your-username>/graph-visualizer.git
cd graph-visualizer

# 2. Set up dev environment (creates .venv, installs Pillow + dev tools)
./setup.sh --dev
source .venv/bin/activate

# 3. Run the app to confirm everything works
make run
```

---

## Reporting Bugs

Open an issue and include:

- **Python version** (`python --version`)
- **OS** (macOS 14, Ubuntu 22.04, etc.)
- **Steps to reproduce** — what you did, what you expected, what happened
- **Traceback / error message** (paste the full text, not a screenshot)

---

## Suggesting Features

Open an issue with the label `enhancement`. Describe:

- The problem it solves (or the use-case it enables)
- A rough idea of how it might work
- Any trade-offs or alternatives you considered

---

## Development Workflow

```bash
# Create a feature branch
git checkout -b feat/my-feature

# Make changes, then run quality checks
make check          # format (black) + lint (flake8) + type-check (mypy)

# Run tests
make test

# Commit and push
git push origin feat/my-feature
```

CI runs automatically on every push and pull request (see `.github/workflows/ci.yml`).  
All checks must pass before a PR can be merged.

---

## Pull Request Guidelines

1. **One feature / fix per PR** — keep diffs small and focused.
2. **Update the README** if your change adds user-visible behaviour.
3. **Add / update `CHANGELOG.md`** under `[Unreleased]`.
4. **All CI checks must be green** before requesting a review.
5. Reference the related issue: `Closes #42`.

---

## Coding Style

- Formatter: **[black](https://github.com/psf/black)** — run `make format` before committing.
- Linter: **flake8** with `max-line-length = 120`.
- Type hints are encouraged but not enforced for internal helpers.
- Comment style matches the existing code — use `# ──` section dividers.

---

## Commit Message Format

```
<type>: <short summary>

[optional body — explain *why*, not *what*]

[optional footer — Closes #issue]
```

Types: `feat` · `fix` · `docs` · `style` · `refactor` · `test` · `chore`

Examples:
```
feat: add PNG export via Pillow ImageDraw
fix: prevent crash when deleting last node during physics step
docs: add Docker deployment section to README
```
