## Description
<!-- Provide a clear, concise summary of the change and the rationale. -->

## Changes Proposed
- [ ] 
- [ ] 

## Type of Change
- [ ] `feat`: New feature or capability
- [ ] `fix`: Bug fix
- [ ] `docs`: Documentation updates
- [ ] `refactor`: Code refactoring without behavior change
- [ ] `test`: New or modified unit tests

## Non-Negotiable Quality Checklist
- [ ] Zero Disk Persistence: Verified no document bytes or vectors are written to disk.
- [ ] Hardware Bounded: Confirmed host RAM memory allocation stays < 400MB.
- [ ] PII Redaction: Pre-flight redaction verified for sensitive entities.
- [ ] Automated Tests: All unit and integration tests pass (`poetry run pytest -v`).
- [ ] Code Quality: Linter checks pass with 0 errors (`poetry run ruff check src tests`).
- [ ] Security Audit: Bandit AST scan passes with 0 issues (`poetry run bandit -r src -c pyproject.toml`).
- [ ] Frontend Build: Production build compiles cleanly (`npm run build`).
- [ ] No Secrets: Confirmed 0 API keys or credentials committed.
