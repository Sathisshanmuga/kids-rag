# Kids Offline RAG + Homework Tutor

A no-cost, fully offline local chatbot for kids. Answers come from
Markdown notes in `knowledge-base/`, and homework mode shows today's
problems one by one and checks answers with hints — no answer key,
no internet, no external APIs.

## Stack

- Ollama (local models): `qwen3:8b` chat, `nomic-embed-text`
  embeddings, `qwen2.5vl:7b` vision for homework PDF conversion
- ChromaDB (local vector store), FastAPI + Uvicorn (local website)
- Python 3.13, pytest (unit + real local integration tests)

## Setup from scratch

1. Install Ollama (https://ollama.com), then pull the models:

   ```bash
   ollama pull qwen3:8b
   ollama pull nomic-embed-text
   ollama pull qwen2.5vl:7b
   ollama serve
   ```

2. Clone this repo, create the environment, install dependencies:

   ```bash
   git clone https://github.com/Sathisshanmuga/kids-rag.git
   cd kids-rag
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```

3. Build the notes index (reads `knowledge-base/*.md`):

   ```bash
   .venv/bin/python -m main.main
   ```

4. Run the app and open http://127.0.0.1:8000

   ```bash
   make run
   ```

## Homework mode

1. Put today's homework PDF in `homework/pdf/`.
2. Convert it to Markdown (vision transcription + shared-context
   expansion, fully local):

   ```bash
   .venv/bin/python -c "
   from pathlib import Path
   from main.homework_convert import convert_homework
   convert_homework(
       Path('homework/pdf/today.pdf'),
       Path('homework/md/2026-12-14.md'),
   )"
   ```

3. Review the Markdown quickly — diagram problems (shapes, digit
   boxes, patterns) may need a manual fix.
4. Open http://127.0.0.1:8000/homework — the latest file in
   `homework/md/` is loaded fresh on every request, no restart needed.

## Tests

```bash
make test-unit         # fast, no Ollama needed
make test-integration  # real Ollama + ChromaDB, needs ollama serve
make clean test        # clean caches, unit first, then integration
```

## How answer checking works

No answer key. For each submitted answer, `qwen3:8b` first solves
the problem alone (without seeing the child's answer, so it cannot
rationalize a wrong answer), then judges the child's answer against
its own. Wrong answers get a first-step hint that never reveals the
final answer.

## Troubleshooting

- Page stuck on "Checking...": hard refresh (Cmd+Shift+R) — the
  browser cached old JS/CSS.
- Slow first check: Ollama is loading the model into memory.
  `ollama ps` shows what is loaded.
- Conversion loops: every model call is token-capped
  (`num_predict`) and prints progress per page.

## License

MIT — see [LICENSE](LICENSE).
