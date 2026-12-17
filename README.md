<p align="center">
  <img src="https://www.buildathon.studio1hq.com/brand-kit/readme-banner.jpg" alt="Buildathon 2026 by Studio1" width="100%" />
</p>

<h1 align="center">CircuitRecall</h1>
<p align="center">An electronics troubleshooting notebook that helps students resume diagnosis with saved measurements and repair notes.</p>
<p align="center">
  <img src="https://img.shields.io/badge/Buildathon-2026-2f8cff?style=flat-square" alt="Buildathon 2026" />
  <img src="https://img.shields.io/badge/Problem%20statement-PS--06-f26a1b?style=flat-square" alt="Problem statement PS-06" />
  <img src="https://img.shields.io/badge/Memory-Geniffy-17b26a?style=flat-square" alt="Built with Geniffy" />
</p>
<p align="center">
  <a href="#demo">Demo</a> · <a href="#the-problem">Problem</a> · <a href="#how-geniffy-is-used">Geniffy</a> · <a href="#run-it-locally">Run it</a> · <a href="#team">Team</a>
</p>

---

## Demo

| Resource | Link or status |
| --- | --- |
| Video (3 minutes) | Pending: record the save → return → retrieve → continue workflow |
| Live app | [Open CircuitRecall](https://circuitrecall-gitdib.streamlit.app/) |
| Code | [gitdib/Circuit-Arbeit](https://github.com/gitdib/Circuit-Arbeit) |
| Slides (PDF) | Pending: complete the Buildathon presentation template and export it as PDF |
| Problem statement | PS-06, Path 1 ([all statements](https://www.buildathon.studio1hq.com/problem-statements)) |

The deployed sign-in page has been verified. The public app's full Geniffy save-and-recall flow still needs verification before recording the demo.

## The problem

Electronics students may troubleshoot a circuit over several lab sessions. Measurements and attempted repairs can end up scattered across notes, leaving them to reconstruct what they already checked when they return. Keeping those observations together helps them choose the next step with the previous work in view.

## What we built

CircuitRecall organizes troubleshooting around a device and its editable component worksheet.

- Create and pin devices in a chat-style sidebar.
- Record component specifications, measured readings, condition, and repair notes in a table.
- Save the worksheet, retrieve its history through Geniffy, inspect saved memory, and compare diagnosis with memory enabled or disabled.

A working component can have notes about nearby burn marks without being automatically labelled faulty. This educational demo uses fictional, low-voltage examples.

## How Geniffy is used

| Step | What happens | Code |
| --- | --- | --- |
| Save | Save the current worksheet locally, then send its snapshot to Geniffy with a stable external ID and wait for learning | [worksheet.py](worksheet.py), [memory.py](memory.py) |
| Return | Sign in again and select the same device from the sidebar | [app.py](app.py), [database.py](database.py) |
| Retrieve | Call `briefing()` with a cue requesting the device's measurements, observations, and attempted repairs | [memory.py](memory.py) |
| Continue | Show recalled context before optional AI suggestions; compare with saved history switched off | [app.py](app.py), [diagnostics.py](diagnostics.py) |

- **Spaces:** one opaque UUID-derived space per authenticated user and device.
- **Data:** fictional test data only. Each user/device combination has separate memory. **Erase history** removes that device's cloud memory and local worksheet after confirmation, retaining its device name. If cloud erasure fails, the local worksheet is kept for retry.
- **Updates:** repeated saves update the same source. This is a current worksheet, not an append-only repair log; retain previous attempts in Notes.
- **Inspection:** the Saved memory tab provides a briefing and exported source data. AI suggestions are never saved automatically.

The Geniffy coding-agent plugin used during development is separate from the Geniffy SDK integrated into this app. See the [official guide](https://docs.geniffy.com/agent-prompt).

## Impact

The prototype brings component readings, repair notes, and recalled context into one device workspace. Its intended benefit is less time reconstructing previous work and fewer repeated checks. Time savings and user adoption have not yet been measured.

## How it works

```mermaid
flowchart TD
    U[User selects a device] --> UI[Streamlit worksheet]
    UI --> S[Save current worksheet]
    S --> DB[(SQLite: accounts, devices, worksheets)]
    S --> M[memory.py: Geniffy SDK]
    M --> G[(Geniffy user and device space)]
    G --> B[Retrieve briefing on return]
    B --> R[Review saved context]
    B --> A[Optional OpenAI next-step suggestion]
    OFF[Memory off: no recalled history] --> A
```

Streamlit runs the UI and Python logic on the server. SQLite stores accounts, device metadata, pins, and worksheets; Geniffy supplies recalled context before any optional model call. Memory off skips recall. A failed cloud recall is not silently replaced with local worksheet data.

## Project structure

```text
.
├── README.md
├── .env.example         # Key names and optional model setting
├── .gitignore           # Excludes keys, local databases, and virtual environment
├── .streamlit/config.toml
├── app.py               # Sign-in, device sidebar, worksheet, diagnosis, inspector
├── database.py          # SQLite accounts, device metadata, pins, worksheets
├── worksheet.py         # Validation, local save, and memory synchronization
├── memory.py            # All application-side Geniffy SDK calls
├── diagnostics.py       # Optional OpenAI suggestions
├── style.css
├── requirements.txt
└── tests/               # Unit/UI checks and separate live Geniffy test
```

Presentation PDF and video links will be added when completed.

## Run it locally

Run these commands separately in an Ubuntu terminal:

```bash
git clone https://github.com/gitdib/Circuit-Arbeit.git
cd Circuit-Arbeit
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

If `venv` is unavailable, install the matching Ubuntu `python3-venv` package first. Open `.env` privately in your editor and set `GENIFFY_API_KEY`. Optionally set `OPENAI_API_KEY` to enable AI suggestions; `OPENAI_MODEL` defaults to `gpt-4.1-mini`. Without an OpenAI key, memory still works and the app displays a neutral fallback instead of model advice.

```bash
python -m streamlit run app.py --server.address localhost
```

Open `http://localhost:8501/`, create an account, and add a device. Save before refreshing or signing out; unsaved drafts only survive device switches within the current session. Never commit `.env` or `.streamlit/secrets.toml`. API keys stay on the server.

### Tests and demo flow

```bash
python -m unittest discover -s tests
python tests/live_geniffy.py
```

The second command uses your Geniffy key, creates a random test space, and attempts cleanup even on failure. If cleanup fails, delete the printed test space in the Geniffy dashboard. Learning may take a minute or more; a save can succeed even if waiting for learning fails.

For the demo, enter fictional component readings and notes, save and wait for learning, sign out, then sign back in and select the same device. Inspect Saved memory, then use Diagnosis and compare **Include saved history** on and off. An OpenAI key is required to compare generated suggestions.

## Tech stack

| Layer | Choice |
| --- | --- |
| Frontend | Streamlit and CSS |
| Backend | Python |
| Local data | SQLite |
| AI model | Optional OpenAI Responses API; default `gpt-4.1-mini` |
| Memory | Geniffy Python SDK |
| Demo hosting | Streamlit Community Cloud |

## Deployment and limitations

Deploy `gitdib/Circuit-Arbeit`, branch `main`, entrypoint `app.py`, using Python 3.12 on [Streamlit Community Cloud](https://share.streamlit.io/). Set root-level `GENIFFY_API_KEY` and optional `OPENAI_API_KEY` values in **Advanced settings → Secrets** using TOML. Streamlit exposes root-level secrets as environment variables.

This is an educational prototype, not production authentication or repair advice. Passwords are salted and hashed, but there is no login rate limiting or account recovery. Use fictional data and a password you do not use elsewhere. AI suggestions can be wrong; do not use them for mains, high-voltage, or unknown circuits.

The hosted SQLite database may disappear on reboot or redeploy. Local accounts do not transfer to the hosted app. Losing the database loses the mappings to Geniffy spaces, but does not erase the cloud memory; erase each device's history through the app or Geniffy dashboard. For durable use, persistent database storage and stronger authentication are needed.

## Team

| Name | Role | GitHub |
| --- | --- | --- |
| gitdib | Project direction, feature decisions, testing, and presentation | [@gitdib](https://github.com/gitdib) |

## Submission checklist

- [ ] The demo shows save, return, retrieve, and continue
- [x] Geniffy is used in the core flow, with code links above
- [ ] The 3-minute video and slides PDF are linked
- [x] `.env.example` is included and secret files are excluded from Git
- [ ] The developer feedback form is submitted
- [ ] The public Geniffy workflow is verified end to end

---

<p align="center">Built at <a href="https://www.buildathon.studio1hq.com">Buildathon 2026</a> by Studio1 · Memory by <a href="https://geniffy.com">Geniffy</a></p>
