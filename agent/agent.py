import json, os, time
from datetime import datetime, timezone
from dotenv import load_dotenv
from google import genai
import tools

load_dotenv()
MODELS = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash,gemini-3.5-flash").split(",")
MAX_TURNS = 8
FUNCS = {f.__name__: f for f in (tools.get_latency, tools.get_indexes,
                                 tools.explain_user_total, tools.get_recent_deploys)}

def declare(f):
    props = {}
    if f.__name__ == "get_latency":
        props = {"service": {"type": "string", "enum": list(tools.SERVICES)},
                 "minutes": {"type": "integer", "description": "How far back to look"}}
    return {"type": "function", "name": f.__name__, "description": f.__doc__,
            "parameters": {"type": "object", "properties": props,
                           "required": ["service"] if props else []}}

PROMPT = """You are an on-call engineer. Customers may be having trouble with payments.
System: api-gw -> payment-svc -> Postgres. Time now: {now} UTC.
Investigate with the tools. Compare recent data with earlier data.
Do not guess: every claim must quote a number or line from a tool result.
If nothing is wrong, or the evidence is weak, say so.
Finish with: ROOT CAUSE, EVIDENCE, CONFIDENCE (low/medium/high), SUGGESTED FIX.
You can only suggest a fix. A human decides whether to apply it."""

def run_tool(call):
    print(f"-> {call.name}({call.arguments or {}})", flush=True)
    try:
        out = FUNCS[call.name](**(call.arguments or {}))
    except Exception as e:
        out = f"Tool error: {e}"
    text = out if isinstance(out, str) else json.dumps(out)
    return {"type": "function_result", "name": call.name, "call_id": call.id,
            "result": [{"type": "text", "text": text}]}

def ask(client, **kw):
    for wait in (5, None):
        try:
            return client.interactions.create(**kw)
        except Exception as e:
            busy = "503" in str(e) or "429" in str(e)
            if not busy or wait is None:
                raise
            print(f"{kw['model']} is busy, retrying in {wait}s", flush=True)
            time.sleep(wait)

def investigate():
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    decls = [declare(f) for f in FUNCS.values()]
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    for model in MODELS:
        try:
            r = ask(client, model=model, input=PROMPT.format(now=now), tools=decls)
            break
        except Exception as e:
            print(f"{model} failed: {e}", flush=True)
    else:
        return "No model is available. Try again later."
    print(f"Using {model}", flush=True)
    for _ in range(MAX_TURNS):
        calls = [s for s in r.steps if s.type == "function_call"]
        if not calls:
            return r.output_text
        r = ask(client, model=model, previous_interaction_id=r.id,
                                       tools=decls, input=[run_tool(c) for c in calls])
    return r.output_text or "Stopped: too many steps without an answer."

if __name__ == "__main__":
    print("\n" + investigate())
