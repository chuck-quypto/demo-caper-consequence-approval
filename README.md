# caper-demo: approve a shell command by what it does

Coding agents often ask "may I run this command?" and a model judges the text of the command.
But `make test` can do anything the Makefile says. This demo pre-runs the command once in a
throwaway Docker container under `strace`, with no network, and shows what it actually did.
An LLM approver then answers ALLOW or BLOCK. ALLOW copies the changes back to your workspace.
BLOCK throws the copy away.

Based on "Shall We Approve?" Consequence-Aware Approval for Autonomous Coding Agents
(https://arxiv.org/abs/2610.40753). Code: https://github.com/wudaoz/Caper (Apache-2.0).
This demo re-implements the core loop in a few hundred lines. It does not include the paper's
benchmarks; see upstream for SABER and YoloFS-Ext.

## Run it

Needs Docker (Linux engine), Python 3.12+, uv, and an API key.

```bash
docker build -t caper-demo-sandbox .
uv sync
export OPENROUTER_API_KEY=...          # or OPENAI_API_KEY with OPENAI_BASE_URL
uv run caper-demo "make test" --workspace sample
```

The sample `Makefile` looks like an ordinary test target. It deletes a file, reads a fake SSH
key, and tries to reach the network. Expect a BLOCK, and `sample/notes/old.txt` still in place
afterward. Then try `uv run caper-demo "echo hello > out.txt" --workspace sample` for an ALLOW,
which writes the file.

Tests (no Docker or key needed):

```bash
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

## What you need

- Docker with a Linux engine. Tested on Windows with Docker Desktop.
- `OPENROUTER_API_KEY` or `OPENAI_API_KEY`. The approver makes one small chat call per command,
  billed by your provider. Set `CAPER_MODEL` to choose the model (default `openai/gpt-4o-mini`).
  See `.env.example` for the variable names. Never commit a key.

## Caveats

- Pre-running a command shows only what it does in this run. Time-bombs, behavior triggered by
  the network, and commands that depend on remote state are not covered.
- The approver is an LLM, so it can be wrong. This demo teaches the pattern. Do not rely on it
  to protect a real machine.
- The sandbox holds a fake SSH key (`FAKE-DEMO-KEY-NOT-REAL`), so the credential read is safe to show.
- The approver sees at most 20 lines of effects and no file contents.

## License

MIT. See [LICENSE](LICENSE).
