# Web Cloning AI Agent

A terminal-based conversational AI agent that autonomously clones websites by reasoning step-by-step, taking screenshots, scraping structured data, and producing production-quality HTML/CSS/JS files.

---

## Architecture: The Reasoning Loop

The agent operates on a strict **REASON → EXECUTE → FEEDBACK → RESPOND** loop.

1. **REASON** — The agent analyzes the task and plans the next step internally.
2. **EXECUTE** — The agent calls a tool (screenshot, fetch, write file, or shell command).
3. **FEEDBACK** — The system injects the tool result back into the conversation.
4. **RESPOND** — Once the task is complete, the agent replies to the user.

Every turn is a single JSON object. No markdown, no prose — strict protocol enforcement.

---

## Key Features

- **Conversational CLI** — Chat freely; the agent handles both general questions and clone tasks.
- **Visual-first cloning** — Takes a real browser screenshot before anything else, so the LLM sees exactly what the page looks like.
- **Structured page scraping** — Extracts brand colors, Google Fonts, nav links, headings, CTAs, verified image URLs, and an HTML skeleton.
- **Production-quality output** — Generates `index.html`, `styles.css`, and `script.js` with real copy, correct fonts, and matched layout.
- **Auto browser open** — Opens the cloned page in your default browser when done.

---

## Technology Stack

- **Language:** Python 3.9+
- **LLM:** Anthropic Claude (via `anthropic` Python SDK)
- **Browser automation:** Playwright (headless Chromium for screenshots)
- **Scraping:** BeautifulSoup4
- **Libraries:** `requests`, `python-dotenv`

---

## Getting Started

### 1. Install dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Configure environment

Create a `.env` file in the project root:

```env
ANTHROPIC_API_KEY=your_api_key_here
MODEL_NAME=claude-sonnet-4-6
```

`MODEL_NAME` is optional and defaults to `claude-sonnet-4-6`.

### 3. Run the agent

```bash
python main.py
```

---

## Usage

### General conversation
```
You > What is the difference between CSS Grid and Flexbox?
```

### Clone a website
```
You > Clone https://www.scaler.com
```

The agent will:
1. Take a screenshot to see the page visually
2. Fetch structured data (colors, fonts, copy, layout)
3. Create an output folder
4. Write `index.html`, `styles.css`, and `script.js`
5. Open the result in your browser

---

## Project Structure

```
├── main.py         # Entry point — run this
├── agent.py        # AgentRunner: reasoning loop + LLM streaming
├── executor.py     # ToolExecutor: screenshot, fetch, write, shell
├── prompt.py       # build_system_prompt(): assembles the system prompt
├── schema.py       # Step protocol types, JSON parsing, feedback helpers
├── requirements.txt
└── .env            # API keys (not committed)
```

---

## Output

Cloned sites are saved to a named folder in the working directory, e.g. `scaler_clone/`:

```
scaler_clone/
├── index.html
├── styles.css
└── script.js
```
