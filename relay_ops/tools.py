"""Local agent tools (Lab 1, Section A): plain Python functions the agent calls in-process.

| Tool                  | Type                            | Risk | Policy                       |
|-----------------------|---------------------------------|------|------------------------------|
| lookup_fact           | Retrieval — list KB (banking)   | Low  | runs automatically           |
| search_knowledge_base | Retrieval — RAG (policy docs)   | Low  | runs automatically           |
| run_python            | Computation (EMI, interest)     | Low  | runs automatically (sandbox) |
| send_report           | Action — emails the customer    | HIGH | human approval (interrupt)   |

The MCP server (mcp_server/knowledge_server.py) exposes the same retrieval tools under the same names,
so the agents can use either source without any other change.

NOTE (HelpBank): `send_report` is the risky, approval-gated action in this app — it emails the customer
their account statement/summary. The companion notebook (Lab/3_Banking_Assistant_End_to_End.ipynb) shows
the same human-in-the-loop pattern gating a *money transfer*; both are valid banking HITL examples.
"""
import math
from datetime import datetime

from langchain_core.tools import tool

from . import knowledge, rag


@tool
def lookup_fact(query: str) -> str:
    """Look up a HelpBank banking fact by name in the quick reference, e.g. 'minimum balance',
    'failed auto-pay', 'imps limit'. Use for factual policy questions. Does NOT do arithmetic."""
    return knowledge.lookup(query)


@tool
def search_knowledge_base(query: str) -> str:
    """Search the HelpBank policy documents for passages that answer a question,
    e.g. 'what is the fee for a bounced cheque' or 'how do I report a lost card'.
    Returns passages with their source so the answer can cite them. Does NOT do arithmetic."""
    return rag.search_text(query)


SAFE_BUILTINS = {"abs": abs, "round": round, "min": min, "max": max, "sum": sum,
                 "int": int, "float": float, "len": len, "range": range, "pow": pow}


@tool
def run_python(code: str) -> str:
    """Program-of-thought calculator: runs a short Python snippet and returns the result.
    Use for ANY banking arithmetic (EMI, interest, fee totals) instead of computing it yourself.
    Write plain Python such as: answer = 100000 * 0.015   # 1.5% processing fee
    `math` is available, e.g. an EMI: r=0.115/12; n=24; answer = 100000*r*(1+r)**n/((1+r)**n-1)"""
    code = code.strip().strip("`").removeprefix("python").strip()          # tolerate ```python fences
    if any(bad in code for bad in ("import", "open(", "__", "exec", "eval")):
        return "Error: imports, files and dunder access are not allowed in the sandbox."
    lines = code.splitlines() or ["None"]
    if "answer" not in code:                                               # REPL-style: a bare expression
        lines[-1] = f"answer = {lines[-1]}"                                #   becomes the answer
    scope = {"__builtins__": SAFE_BUILTINS, "math": math}
    try:
        exec("\n".join(lines), scope)
    except Exception as e:
        return f"Error while running the code: {e}"          # errors become observations, not crashes
    ans = scope.get("answer")
    return str(round(ans, 4) if isinstance(ans, float) else ans)


OUTBOX = []          # stands in for a real mail server; the UI shows it on the "Outbox" tab


@tool
def send_report(to: str, subject: str, body: str) -> str:
    """Email the customer a statement or report. HIGH RISK: it leaves the bank and cannot be undone,
    so only call it after a human has approved it."""
    OUTBOX.append({"time": datetime.now().strftime("%H:%M:%S"), "to": to, "subject": subject, "body": body})
    return f"Statement emailed to {to}."
