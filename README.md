# TickTick Inbox Triage Agent

Triage your TickTick inbox by assigning priority and category to tasks using OpenAI. Follows the Getting Things Done approach.

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure `.env`

Copy `.env.example` to `.env` and fill in:

- `TICKTICK_CLIENT_ID` and `TICKTICK_CLIENT_SECRET` (from https://developer.ticktick.com/manage)
- `OPENAI_API_KEY` (from https://platform.openai.com/api-keys)

```bash
cp .env.example .env
# Edit .env with your credentials
```

### 3. Setup OAuth Token

```bash
python -m src.main setup-oauth
```

This opens your browser for TickTick authorization. After you approve, the token is saved locally.

## Usage

### Triage Inbox

```bash
python -m src.main triage
```

This:

1. Fetches unfinished tasks from your Inbox
2. Analyzes each task with OpenAI
3. Assigns priority (0-3) and suggests a category
4. Updates tasks in TickTick

**Dry-run mode** (see changes without applying):

```bash
python -m src.main triage --dry-run
```

**Save suggested triage results to JSON:**

```bash
python -m src.main triage --dry-run --output-json suggestions.json

```

### Check Token Status

```bash
python -m src.main status
```

## How It Works

1. **Fetch**: Connects to TickTick API and retrieves inbox tasks
2. **Analyze**: Sends task title + description to OpenAI
   - Analyzes urgency/importance → assigns priority (0-3)
   - Suggests best matching project/category
3. **Update**: Updates task priority and optionally moves to category

## Project Structure

```
├── config.py              # Load env vars
├── src/
│   ├── auth.py           # OAuth token management
│   ├── ticktick_client.py # TickTick API wrapper
│   ├── task_analyzer.py  # OpenAI analysis
│   └── main.py           # CLI & orchestration
├── .env                   # Your credentials (gitignored)
├── .env.example           # Template
└── requirements.txt
```

## Notes

- Token is stored in `.ticktick_token.json` (gitignored)
- Uses OpenAI gpt-4o-mini by default (customize in `.env`)
- Priority: 0=none, 1=low, 2=medium, 3=high
- Categories are your existing TickTick projects
