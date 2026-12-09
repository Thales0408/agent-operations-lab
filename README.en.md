# Agent Operations Lab

[Português](README.md) · [Architecture](docs/ARCHITECTURE.md) · [Interview notes](docs/INTERVIEW.md) · [Public demo](https://thales0408.github.io/agent-operations-lab/) · [GitHub Actions](https://github.com/Thales0408/agent-operations-lab/actions/workflows/ci.yml)

A standalone portfolio lab by **Thales Dias**: a synthetic producer submits an HTTP event; Event Ledger validates and persists it in SQLite; a read-only MCP tool exposes minimal status; an independent teaching gate evaluates whether the downstream task can proceed. Approval is not completion, and a recorded reference is not proof of authenticity. This is not the commercial Agent Handoff Gate implementation.

## Reproduce with Python 3.11+
```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/trace_demo.py
```
The walkthrough uses a temporary synthetic SQLite ledger, a loopback HTTP API, and the official MCP SDK over an actual stdio subprocess. Open `docs/demo/index.html` directly for a bilingual **offline playback of recorded results**, not a live endpoint. No account or API key is required. For the previous standalone HTTP demo, use `python demo_server.py --db portfolio.sqlite3` on localhost:8000.

## Connect an MCP client
Run `python event_api.py --port 8000 --db portfolio.sqlite3`. Configure the client to spawn `python ledger_mcp.py --ledger-port 8000` using absolute venv/script paths and stdio. The only tool, `get_event_status`, accepts synthetic `demo-*` event IDs, reads via GET at loopback and returns an allowlisted projection instead of raw payloads. The agent cannot select the endpoint or mutate any state. Recorded references are not authenticated.

## Docker and GitHub Actions
```sh
docker build -t agent-operation-lab:local .
docker run --rm --network none agent-operation-lab:local python scripts/trace_demo.py
bash scripts/docker_smoke.sh agent-operation-lab:local
```
The CI workflow runs a Python matrix plus real container build/integration/volume tests **when an authorized runner is available**. This release candidate was tested locally; YAML and shell syntax were validated, but Docker and hosted Actions were not executed. Do not expose this unauthenticated write API to the internet.

No open-source license is granted for this version. Synthetic data only; AI-assisted portfolio work, not a production deployment. Only the static demo is hosted; the API is local.
