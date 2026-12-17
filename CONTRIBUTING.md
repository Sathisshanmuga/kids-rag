git # Contributing

Thanks for your interest! This is a small family project — a fully
offline RAG chatbot and homework tutor for kids, built with Ollama,
ChromaDB, and FastAPI. Contributions that keep it simple, offline,
and kid-friendly are very welcome.

## Ground rules

- **Fully offline, no cost.** No external APIs, no cloud services,
  no paid dependencies. Everything must run locally with Ollama.
- **Kid-safe by design.** No accounts, no tracking, no data leaving
  the machine.
- **Test-first (TDD).** New behaviour starts with a failing test.
  Unit tests live in `tests/unit/`, real local integration tests
  (against Ollama + ChromaDB) in `tests/integration/`.

## How to contribute

1. Fork the repo and create a branch from `main`.
2. Make your change, with tests.
3. Run the test suite:

   ```bash
   make test-unit         # fast, no Ollama needed
   make test-integration  # needs `ollama serve` running
   ```

4. Open a pull request describing what changed and why. Screenshots
   help for UI changes.

## Good first contributions

- More sample knowledge-base notes in `knowledge-base/`
- Homework conversion fixes for diagram-heavy problems
- UI polish for kids (bigger text, clearer feedback)
- Documentation and setup improvements for Windows/Linux

## Reporting problems

Open an issue with: what you did, what you expected, what happened,
your OS, Python version, and `ollama list` output. Please do not
attach your children's actual homework files.
