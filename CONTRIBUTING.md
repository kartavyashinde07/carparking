# Contributing to N-PARK SUPREME

Thanks for your interest in improving the Smart Car Parking Management System. This guide keeps contributions consistent and safe.

## Getting Started

1. Fork the repository and clone your fork.
2. Follow the **Getting Started** section of the [README](README.md) to set up Python, PostgreSQL, and `.env`.
3. Create a topic branch for your change:

   ```powershell
   git checkout -b feat/short-description
   ```

## Development Guidelines

- Keep the stack unchanged unless discussed in an issue first: Flask, SQLAlchemy, PostgreSQL, Jinja2 templates, and vanilla JavaScript with Leaflet.
- **Never commit secrets or local data** — no `.env` files, real credentials, local database files (`*.db`, `*.sqlite*`), uploaded partner documents, or generated `__pycache__`/virtual environment folders. `.gitignore` already covers these.
- Database changes belong in `app.py` models and, for existing databases, additive `ALTER TABLE` statements in `init_db()`.
- Keep routes role-guarded consistently with the existing session checks, and never log or expose password hashes, credentials, or uploaded personal documents.
- Update `README.md` whenever behaviour, setup steps, or routes change. Do not document features that are not implemented.
- Follow the existing code style and formatting in `app.py` and the templates.

## Testing

CI checks Python syntax and runs the end-to-end smoke test against PostgreSQL 17. Run the same checks locally before opening a pull request:

```powershell
python -m compileall -q app.py setup.py tests

# Use a dedicated, empty test database
$env:DATABASE_URL = "postgresql://postgres:your_password@localhost:5432/carparking_test"
$env:SECRET_KEY = "smoke-test-secret"
python tests/smoke_test.py
```

If your change adds new flows, extend `tests/smoke_test.py` with assertions for them.

## Pull Request Process

1. Keep commits focused and use clear messages (e.g., `fix: ...`, `feat: ...`, `docs: ...`).
2. Confirm `git status` shows no `.env`, database, upload, or cache files staged.
3. Describe what changed, why, and how you tested it.
4. Link any related issue.

## Reporting Issues

Open a GitHub issue with reproduction steps, the expected vs. actual behaviour, and your Python/PostgreSQL versions. Please do not include real credentials or personal data in issue reports.

## Code of Conduct

Be respectful and constructive. Harassment or discriminatory behaviour is not tolerated.
