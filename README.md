# HelpBank Assistant — an end-to-end agentic banking app

A customer-support assistant for a retail bank, built as a **multi-agent system** on LangGraph and running
**locally with Ollama** (no API key, no data leaves your machine). It is the companion app to
**Module 4** of the *Generative AI Systems and Agentic Applications* course, and the running version of the
notebook `../Lab/3_Banking_Assistant_End_to_End.ipynb`.

A customer can:

- ask a **policy** question — *"What's the fee for a failed auto-pay?"* → answered from the bank's documents with **RAG**, **with a citation**;
- ask an **account / calculation** question — *"EMI for a ₹1,00,000 loan over 24 months?"* → answered with a **tool**;
- ask for an **action** — *"email me my statement"* → the assistant **pauses for human approval** before it leaves the bank.

It exists to show **every production concern an applied / forward-deployed engineer cares about** in one small, explainable system: grounded + cited answers, tool use, an irreversible action behind approval, memory, self-healing, and observability.

---

## The architecture (the agent harness, end to end)

```
                        ┌──────────────┐ ──► END   or ──► Approval ──► send_report ──► END
   you (Streamlit) ───► │  Supervisor  │        (a human approves before anything leaves the bank)
                        └──────┬───────┘
              routes ONE       │ specialist
          ┌──────────────────┴───────────────────┐
          ▼                                       ▼
 ┌──────────────────────┐              ┌──────────────────────┐
 │  Policy & Accounts    │              │   Calculator          │
 │  lookup_fact   (list) │              │   run_python (local)  │
 │  search_knowledge_base│              │   calculate    (MCP)  │
 │                 (RAG) │              │                       │
 └───────────┬──────────┘              └───────────┬──────────┘
             └───────────────┬───────────────────┘
                             ▼
                       ┌──────────┐     final answer (+ citation)
                       │  Writer  │ ──────────────────────────────►
                       └──────────┘
  Harness: checkpointer (short-term memory) · store (long-term memory) · interrupt() (human-in-the-loop)
           · MCP tool discovery · recursion limit · live trace · checkpoint history · tool-errors-as-observations
```

The **model** (Ollama) only reasons; everything that makes this a reliable product is the **harness** — the code around the model. This app implements all eight harness responsibilities from the Module 4 study guide:

| # | Harness responsibility | Where it is in this app |
|---|---|---|
| 1 | **Instructions** | The system prompt each agent node passes to the model (`relay_ops/graph.py`) |
| 2 | **Tools + execution** | `relay_ops/tools.py` (local) or the MCP server (`mcp_server/knowledge_server.py`), run via `ToolNode` |
| 3 | **The loop + step cap** | LangGraph edges in `graph.py`; `RECURSION_LIMIT` in `config.py` |
| 4 | **Memory & context** | Short-term: a **checkpointer** keyed by `thread_id`. Long-term: a **store** (per-user sign-off / email) |
| 5 | **State & checkpoints** | Every step is checkpointed; the **History** tab replays them |
| 6 | **Permissions & HITL** | `interrupt()` pauses before the risky `send_report`; you approve/deny in the UI |
| 7 | **Sub-agents / routing** | A **supervisor** routes to the Policy&Accounts or Calculator specialist; a **writer** composes the reply |
| 8 | **Observability** | The **Graph** and live **trace** panels show every routing decision, tool call and result |

Two further frontier-harness ideas the study guide adds (§09, §11) are visible here too:

- **Self-healing** — tool errors are returned as *observations* (`handle_tool_errors=True`, and e.g. `run_python` returns an error string), not exceptions, so the agent can read the error and recover instead of crashing.
- **Portability** — the same tools run **locally or over MCP** (one switch), so a tool written once is reusable by any MCP client (Claude Desktop, an IDE, …). Swapping `relay_ops/llm.py` moves the whole app from local Ollama to a hosted model.

### Two switches that teach the core trade-offs

| Switch | Options | What it demonstrates |
|---|---|---|
| **Knowledge** | `list` (exact-name dict) vs `rag` (hybrid FAISS+BM25+re-rank over `data/docs/`) | precision/exactness vs recall/robustness (Module 3) |
| **Tools** | `local` (in-process `@tool`) vs `mcp` (discovered from the MCP server over HTTP) | tools are an *interface*, not code baked into the agent (Module 4) |

---

## How the app looks

A wide Streamlit layout: a **sidebar** of settings + example questions on the left, and a **tabbed main panel**.

```
┌──────────────┬───────────────────────────────────────────────────────────┐
│ 🏦 HelpBank   │  HelpBank Assistant                                         │
│              │  [💬 Chat] [📚 Knowledge base] [🔎 Retrieval lab]           │
│ Knowledge:   │  [🧭 Graph] [📜 History] [📤 Outbox (0)]                    │
│  ○ list      │                                                             │
│  ● rag       │  user: What is the fee for a failed auto-pay?               │
│ Tools:       │  assistant: A failed auto-pay is charged Rs 250 per         │
│  ● local     │             attempt.  Retrieved from: accounts_and_fees.md#1 │
│  ○ mcp       │                                                             │
│              │  ▸ trace: supervisor → research · tool: search_knowledge_base│
│ Examples:    │           → writer                                          │
│  • failed…   │                                                             │
│  • loan rate │  [ Ask about HelpBank fees, cards, loans or limits… ]        │
└──────────────┴───────────────────────────────────────────────────────────┘
```

**The six tabs:**

1. **💬 Chat** — the conversation. Each answer shows its **citation** (`Retrieved from: <doc>#<chunk>`) and an expandable **live trace** (which specialist was chosen, which tool ran, what it returned). Ask for a statement by email and an **approval prompt** appears inline — approve or deny.
2. **📚 Knowledge base** — the `list` knowledge base (`relay_ops/knowledge.py`) and the RAG document library (`data/docs/`), so you can see exactly what the assistant can know.
3. **🔎 Retrieval lab** — type a query and watch the RAG stages: dense (FAISS) → sparse (BM25) → hybrid (RRF) → cross-encoder re-rank, each with scores. This is Module 3 made visible.
4. **🧭 Graph** — the rendered LangGraph of the whole system and of each specialist sub-agent.
5. **📜 History** — every checkpoint of the current conversation, replayable (the harness's state/checkpointing).
6. **📤 Outbox** — where `send_report` writes instead of a real mail server; it only ever contains messages a human approved.

> **Screenshots:** run the app (below), then drop images into `docs/screenshots/` and they'll render here, e.g. `![Chat](docs/screenshots/chat.png)`.

---

## Run it

**You need:** Python **3.10+** (the `mcp` package needs it), **Ollama**, ~4 GB free disk, 8 GB RAM.

```bash
# 1. Install Ollama from https://ollama.com and pull the model
ollama pull qwen3:1.7b          # qwen3:4b follows instructions better if you have the RAM

# 2. From this folder (Module 4/Agentic_app):
python3 -m venv .venv && source .venv/bin/activate      # Windows: py -3.12 -m venv .venv ; .venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 3. (optional) start the MCP tool server in a second terminal — needed only for the "mcp" tools switch
python mcp_server/knowledge_server.py

# 4. Sanity-check the setup, then launch
python check_setup.py
streamlit run app.py
```

Switch the model without touching code: `RELAY_MODEL=qwen3:4b streamlit run app.py`.

---

## From prototype to production

This is a faithful prototype. To ship it (see Module 4, Parts 6–7):

| Prototype (here) | Production |
|---|---|
| Local Ollama | Hosted frontier API, or self-served vLLM at scale — swap `relay_ops/llm.py` only |
| Streamlit, one user | FastAPI behind an auth + rate-limit gateway; a real UI |
| In-memory checkpointer | Postgres checkpointer + a conversation store |
| `send_report` to an outbox list | A real, audited action behind strong auth |
| Trust all context | Guardrails: prompt-injection checks, PII redaction, output moderation |
| One mock customer | **Per-customer tenant isolation** enforced at the data layer |
| Console trace | Tracing + evals-on-traffic + alerting |

---

## Layout

```
Agentic_app/
├── app.py                      # Streamlit UI (the six tabs above)
├── check_setup.py              # one-command environment + end-to-end check
├── requirements.txt
├── data/docs/                  # HelpBank policy documents (the RAG corpus)
├── mcp_server/
│   └── knowledge_server.py     # the same tools exposed over MCP
└── relay_ops/                  # the package (name kept for import stability)
    ├── graph.py                # the multi-agent system + harness
    ├── tools.py                # local agent tools (lookup_fact, search_knowledge_base, run_python, send_report)
    ├── knowledge.py            # the exact-match "list" knowledge base
    ├── rag.py                  # the RAG retriever (FAISS + BM25 + RRF + re-rank)
    ├── mcp_client.py           # discovers tools from the MCP server
    ├── llm.py                  # the model wrapper (swap this for a hosted model)
    ├── config.py               # all settings (model, RAG params, risky tools)
    └── runner.py               # runs the async graph from the sync Streamlit script
```

*Built for the GenAI course · Module 4 (Agentic AI Systems, end-to-end). The internal package is named `relay_ops` for import stability; the product is **HelpBank Assistant**.*
