# CircuitRecall

CircuitRecall is a diagnostic notebook for electronics projects. It keeps each device's component readings, fault status, repair notes, and previous observations together, so a returning user can resume troubleshooting with the relevant history in view.

Built for **Studio1 Buildathon — PS-06, Path 1**. The demo uses fictional, low-voltage circuit data.

**Project repository:** https://github.com/gitdib/Circuit-Arbeit

**Public demo:** https://circuitrecall-gitdib.streamlit.app/

The app also runs locally at `http://localhost:8501/` while Streamlit is running.

## Deploy a public demo

In [Streamlit Community Cloud](https://share.streamlit.io/), create an app from `gitdib/Circuit-Arbeit`, branch `main`, with `app.py` as the main file. In **Advanced settings → Secrets**, enter your own key as a root-level TOML value: `GENIFFY_API_KEY = "your-key"`. Add `OPENAI_API_KEY = "your-key"` only if you want AI suggestions. Never put keys in GitHub or a submission form. Streamlit exposes root-level secrets as environment variables, which the app and SDK read.

Community Cloud's local filesystem is temporary. The SQLite accounts, device list, and worksheet can disappear on reboot or redeploy, so this hosting option is suitable only for a short public demo, not durable records. The cloud app starts with a fresh database; local accounts and devices do not transfer. Use fictional low-voltage data and do not rely on the app for real repairs.

## Setup on Ubuntu

Open a terminal in this folder. Each command below is a separate command. If the first command reports that `venv` is unavailable, install the matching Ubuntu `python3-venv` package using your normal system package manager first.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Open `.env` in your editor and add your Geniffy API key locally. Never share it in chat or commit it. Optionally add an OpenAI API key for AI suggestions; a ChatGPT subscription is not an API key. Without it, the app still saves and retrieves memory and displays a neutral fallback. Then run:

```bash
python -m unittest discover -s tests
python -m streamlit run app.py --server.address localhost
```

Create a local account, then create a device in the sidebar. Device names act like chats: click one to open its worksheet; **Pin device** keeps it above the other devices across sessions. Enter components in the table, with specifications, measured readings, condition and per-component notes. Use **Additional notes** for repair attempts or board-level observations. **Save** persists the current worksheet locally and syncs it to memory when configured. If sync fails, the table remains saved locally and Save safely retries. Use the wrapped reading view for long specifications and notes.

For a fictional low-voltage demo, enter five components and mark three faulty. Save, wait for learning, stop the app with Ctrl+C, restart it, sign in and select the same device. In **Diagnosis**, press **Suggest next step**; compare with **Include saved history** off. **Saved memory** lets you inspect context and the full record. **Erase history** deletes both cloud memory and the local worksheet after confirmation, retaining the device name. If cloud erasure fails, the local sheet is kept for retry.

To test the real service separately (this creates a random test space and attempts cleanup even on failure):

```bash
python tests/live_geniffy.py
```

If the script reports cleanup failed, delete the printed test space in the Geniffy dashboard. Save operations can succeed even if the learning wait fails; inspect before retrying to avoid duplicate notes. Learning can take a minute or more.

## How it works

`app.py` authenticates a local account and picks its device from SQLite. `database.py` stores accounts, device metadata, pins, and the current editable component worksheet. An additive migration keeps existing devices. Unsaved drafts survive device switches in the current session; Save is required before refreshing or signing out. `worksheet.py` validates rows, saves locally, then sends a current snapshot through `memory.py` using a stable external ID. Repeated saves update the same cloud source, preventing duplicate facts when a save is retried. This is a current worksheet, not an append-only audit log; retain relevant previous attempts in Notes. Existing free-text cloud observations remain accessible in Saved memory.

`memory.py` binds calls to an opaque UUID-derived user-and-device space, waits for learning and checks the returned status. It retrieves a briefing before `diagnostics.py` calls the model. The local worksheet is not silently substituted for a failed cloud recall. Memory off skips recall and supplies no history. AI suggestions are never saved automatically. The inspector and erase operate on the selected device's space. A user can report a component as Working and describe discolouration in Notes without the app automatically labelling it faulty.

The connected Geniffy coding-agent plugin is separate from the app SDK. Capture a screenshot of the connected agent for the buildathon. See the [official guide](https://docs.geniffy.com/agent-prompt) and [rulebook](https://www.buildathon.studio1hq.com/rulebook).

## Demo and limitations

This is a **local-only demo**, not production multi-user authentication: do not expose Streamlit on a network or use real personal data. Local passwords are salted and hashed, but there is no rate limiting, account recovery, TLS or deployment security. Database loss loses the mapping to Geniffy spaces. Keep a private backup; deleting local metadata alone does not erase cloud memory. Erase each device space in the app or Geniffy dashboard. The inspector may contain all source data, including previous notes. AI suggestions can be wrong; use only fictional, safe low-voltage examples and never work on mains or unknown circuits based on its output.

Before submission: verify the live Geniffy test and fresh-session demo, capture agent connection proof, publish a repository without `.env` or the database, record the requested three-minute save → return → retrieve → continue video, and complete the official feedback/submission forms.
