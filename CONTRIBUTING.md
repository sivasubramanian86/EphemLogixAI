# Contributing to EphemLogixAI

Thank you for your interest in contributing to EphemLogixAI! We welcome contributions that maintain our high standards for code quality, hardware bounded efficiency (< 400MB host RAM), and strict zero-persistence data privacy.

---

## Non-Negotiable Quality Gates

Before opening a pull request, your changes must pass the following local validation gates:

1. **Clean Code & Linting:** 0 errors reported by `ruff check`.
2. **Security Audit:** 0 findings reported by `bandit` AST security scanner.
3. **Automated Testing:** 100% pass rate in the pytest suite (`pytest -v`).
4. **Frontend Production Build:** Clean TypeScript compilation with 0 warnings (`npm run build`).
5. **No Leaked Secrets:** 0 API keys, credentials, or private tokens committed.
6. **Zero Disk Persistence:** No code path may write user document bytes or embeddings to disk.

---

## Local Development Setup

### Backend (Python 3.12 + Poetry)

```bash
cd backend
poetry install
poetry run pytest -v
```

Run backend server locally:
```bash
poetry run python -m ephemlogix.api.app
# Server listens at http://127.0.0.1:8000
```

### Frontend (React 18 + Vite + Tailwind CSS)

```bash
cd frontend
npm install
npm run dev
# Vite dev server runs at http://localhost:5173
```

---

## Branching & Commit Conventions

### Branch Naming
- Features: `feat/short-description`
- Bug fixes: `fix/short-description`
- Documentation: `docs/short-description`
- Performance/Refactoring: `refactor/short-description`

### Conventional Commits
All commit messages must follow the [Conventional Commits](https://www.conventionalcommits.org/) specification:

- `feat(notebook): add dynamic TOC parser and OCR fallback`
- `fix(parser): resolve unicode encoding error on Windows cp1252`
- `docs: update architecture diagrams and security policy`
- `test: add offline air-gapped test fixture`
- `refactor(engine): optimize cosine similarity vector search`

---

## Pre-Commit Verification Script

Run the automated verification suite before committing:

**On Windows (PowerShell):**
```powershell
# Run backend tests
cd backend
poetry run ruff check src tests
poetry run pytest -v

# Run frontend build
cd ../frontend
npm run build
```

**On Linux/macOS (Bash):**
```bash
cd backend && poetry run ruff check src tests && poetry run pytest -v && cd ../frontend && npm run build
```

---

## Pull Request Process

1. Fork the repository and create your branch from `master`.
2. Ensure new features include unit tests covering both positive and boundary conditions.
3. Verify that all 6 Quality Gates pass locally.
4. Open a Pull Request referencing the related issue or feature request.
5. A maintainer will review your PR within 2 business days.
