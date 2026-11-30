# RAAJI AI — Validate Before You Invest

RAAJI is a Tamil-first business interview and financial assessment app. It asks one question at a time, records the founder’s inputs, and produces a recommendation and a measurable 30-day validation plan. The credential-free demo runs the same financial calculations and saves to the same SQLite database as live mode.

## Quick start

Requires Python 3.11+ and Node.js 22+. Start from the repository root.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
npm --prefix frontend ci
cp .env.example .env
```

In one terminal, from the repository root:

```sh
set -a
. ./.env
set +a
.venv/bin/python -m uvicorn --app-dir backend raaji.main:app --host 127.0.0.1 --port 8000
```

In another terminal:

```sh
npm --prefix frontend run dev
```

Open [RAAJI](http://127.0.0.1:5173) or the [interactive API docs](http://127.0.0.1:8000/docs). The default database is `backend/raaji.sqlite3`. It is created at first use.

### Hackathon walkthrough

1. Select **New assessment** to hear the Tamil greeting, or use **Replay prompt** on the initial screen. Tap the mic and give a business idea. Use the text box if voice is unavailable.
2. Answer the interview. You can supply multiple labeled facts at once, such as `idea: சிறுதானிய சிற்றுண்டி, location: Coimbatore`. For financial questions, try `ஒரு லட்சம்`, `50 thousand`, or `₹1,00,000`. Say `தெரியவில்லை` for an unknown input. Confirm with `ஆம்` when RAAJI reads back a low-confidence amount.
3. Review the assessment or load **Millet snack boxes** or **Tailoring & alterations** for a complete sample. A realistic monthly operating profit of ₹7,100 is expected in the millet example.
4. Select a financial assumption to edit or return to **Interview** and say `விலை 150` or `monthly sales 300`. The calculations update without an LLM call.
5. Download the standalone HTML assessment. Open it in a browser to read or print it, and use **History** to reopen earlier assessments.

### Live AI configuration

Set `RAAJI_MODE=live`, `LLM_BASE_URL`, `LLM_API_KEY`, and `LLM_MODEL` in the server environment. The base URL must point to an OpenAI-compatible API root, typically ending in `/v1`. The provider needs to support `chat/completions` with JSON object output. Keep `.env` private. The server sends interview facts to the configured provider in live mode. Provider responses are schema-checked and labeled as hypotheses. Timeouts, rejected responses and missing configuration use the built-in consulting framework. Sample scenarios always use that framework.

## Architecture

| Layer | Responsibility |
| --- | --- |
| React, Vite, Tailwind CSS | Interview, mic and Tamil voice playback, transcript, results, and history |
| `frontend/src/voice.js` | Browser speech recognition in `ta-IN`, synthesis with an available Tamil voice, and mutually exclusive listening and speaking |
| `backend/raaji/interview.py` | Adaptive questions, labeled facts, Tamil and English number parsing, confirmation |
| `backend/raaji/finance.py` | Decimal-based monthly scenario calculations and rule-based recommendations |
| `backend/raaji/analysis.py` | Tailored consulting analysis, optional schema-validated AI hypotheses, roadmap |
| `backend/raaji/main.py` and `storage.py` | REST validation, HTML export, optimistic version checks and persisted SQLite assessments |

Vite proxies same-origin `/api` requests to FastAPI locally. `npm run build` writes static files to `frontend/dist`. To host a build, serve that directory and route `/api` to FastAPI on the same origin.

### Financial model

Revenue is selling price × units. Gross profit subtracts unit cost × units. Operating profit subtracts monthly fixed expenses from gross profit. Margin is operating profit divided by revenue. Break-even is fixed cost divided by positive unit contribution, rounded up to whole units. Recovery is startup cost divided by positive monthly operating profit. Zero sales produce an undefined margin. A loss with nonzero startup cost produces no estimated recovery. Missing inputs stay visible and are never replaced with zero. Downside uses 70% of stated sales and 110% of unit cost. Upside uses 130% of sales and 95% of unit cost. Sales volumes round to whole units.

The recommendation checks missing inputs and budget fit first, followed by unit contribution and expected operating profit. A positive base case favors a pilot if downside is unprofitable, startup uses the entire budget, or the founder reports low risk tolerance. A positive downside and budget headroom support proceeding, subject to the documented assumptions. There is no numeric feasibility score.

## REST API

| Method | Path | Request and result |
| --- | --- | --- |
| GET | `/api/health` | Availability and demo/live configuration |
| GET | `/api/assessments` | Saved assessments, newest update first |
| POST | `/api/assessments` | Send `{}` for an interview or `{"sample":"snacks"}` or `{"sample":"tailoring"}` for a sample |
| GET | `/api/assessments/{id}` | Transcript, progress, assumptions and report |
| POST | `/api/assessments/{id}/turn` | Send `text` and the latest `version`, with optional `confidence` (0–1), `revision`, numeric `field`, and UUID `request_id` for retries |
| GET | `/api/assessments/{id}/report` | Download the completed HTML report |

Malformed inputs return 422. Unknown assessments return 404. An incomplete report or stale write returns 409. The browser reloads the latest record on stale writes.

## Tests

```sh
(cd backend && ../.venv/bin/python -m pytest -q)
npm --prefix frontend run test:e2e
npm --prefix frontend run build
```

The backend suite covers calculations, recommendations, parsing, confirmation, samples, revisions, download, and retry handling. The end-to-end test runs the Vite production bundle in a DOM harness and uses the real FastAPI app and temporary SQLite storage. It simulates browser speech events to verify listening, playback, low-confidence confirmation, financial revision, download response and history. Set `RAAJI_TEST_PYTHON` to another Python executable if needed.

For a physical-device check, use a browser with Web Speech recognition on localhost or HTTPS, allow microphone access and select **Replay prompt**. Try Tamil and mixed speech, verify the mic is off while the prompt plays, and test permission denial and the text fallback. Availability and recognition quality depend on the device, browser, network and installed Tamil voices.

## Working features, simulations and future work

- The interview, text fallback, deterministic financial model, SQLite history and report export work in credential-free demo mode. The two samples contain illustrative founder inputs. No external market data has been verified.
- Browser voice integration uses native APIs. The automated suite simulates microphone and Tamil playback events. Accent recognition and real-device playback require device testing. The rules recognize common amount forms and labeled multi-fact answers, with clarification for unsupported forms.
- Live mode adds supplemental model-generated hypotheses. It needs provider credentials for live verification.
- The app is a single-user local prototype. Hosted multi-user access control, source-backed market research, and broader colloquial Tamil number parsing are future enhancements.
