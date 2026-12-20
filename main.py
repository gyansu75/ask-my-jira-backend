import json
import os
from fastapi import FastAPI
from groq import Groq
from pydantic import BaseModel

app = FastAPI()
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))


class AnalyzeRequest(BaseModel):
    prompt: str
    raw_issues: list = []


def flatten_issues(raw_issues: list) -> list[dict]:
    rows = []
    for item in raw_issues:
        fields = item.get("fields", {})
        rows.append({
            "key": item.get("key", ""),
            "summary": fields.get("summary", ""),
            "status": (fields.get("status") or {}).get("name", "Unknown"),
            "priority": (fields.get("priority") or {}).get("name", "Medium"),
            "assignee": (fields.get("assignee") or {}).get("displayName", "Unassigned"),
        })
    return rows


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/analyze")
def analyze(req: AnalyzeRequest):
    rows = flatten_issues(req.raw_issues)

    system_msg = (
        "Return ONLY valid JSON with keys: "
        '"status_filter" (string or "ALL"), '
        '"priority_filter" (string or "ALL"), '
        '"summary" (short 1-2 sentence answer).'
    )
    user_msg = f"Question: {req.prompt}\nIssues: {json.dumps(rows[:30])}"

    try:
        completion = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            temperature=0.1,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_msg},
            ],
        )
        decision = json.loads(completion.choices[0].message.content)
    except Exception:
        decision = {
            "status_filter": "ALL",
            "priority_filter": "ALL",
            "summary": "Showing all fetched issues (AI fallback).",
        }

    status_filter = str(decision.get("status_filter", "ALL")).lower()
    priority_filter = str(decision.get("priority_filter", "ALL")).lower()

    filtered = [
        r for r in rows
        if (status_filter == "all" or r["status"].lower() == status_filter)
        and (priority_filter == "all" or r["priority"].lower() == priority_filter)
    ]

    return {"summary": decision.get("summary", ""), "issues": filtered}