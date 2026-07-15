# Contributing to Chronos

## Development Setup

```bash
git clone https://github.com/yourusername/chronos.git
cd chronos
uv sync
uv sync --extra dev
docker compose up -d mongodb redis kafka  # or: docker compose up --build
uvicorn app.main:app --reload
```

## Code Style

- Python 3.12+ with strict type hints
- Follow Ruff and Black formatting (line length 88)
- Run `ruff check . && ruff format .` before committing
- All functions must have type annotations
- Use async/await throughout

## Testing

```bash
uv run pytest                 # run all tests
uv run pytest -v              # verbose
uv run pytest --cov=app       # coverage
```

## Pull Request Process

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Add tests for your changes
4. Ensure all tests pass
5. Update documentation if needed
6. Open a pull request

## Commit Messages

Follow conventional commits: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`

## Project Structure

```
chronos/
├── app/           # Python backend (FastAPI)
├── frontend/      # React dashboard (Vite + TypeScript)
├── docs/          # Project documentation
├── scripts/       # Utility scripts
├── tests/         # Test suite
└── docker/        # Docker configurations
```

## Code of Conduct

Please note the [Code of Conduct](CODE_OF_CONDUCT.md). Be respectful and inclusive.
