#!/usr/bin/env python3
"""Write the root-cause text from the call evidence.

The tool always reads the Layer 3 and RF evidence itself. If you put an API
key in the window, a cloud model rewrites that text from the same evidence.
Without a key, the evidence engine text is what goes into the reports.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request


def _brief(finding: dict) -> str:
    return json.dumps(
        {
            "status": finding.get("call_status"),
            "time": finding.get("time"),
            "category": finding.get("primary_category"),
            "first_clear": finding.get("drop_fail_label"),
            "root_from_evidence": finding.get("root_cause"),
            "solution_from_evidence": finding.get("solution"),
            "l3": str(finding.get("detailed_l3_evidence") or "")[:6000],
        },
        ensure_ascii=False,
    )


def rewrite_with_cloud(findings: list[dict], *, api_key: str, base_url: str, model: str, log=None) -> list[dict]:
    """Ask a cloud model to rewrite root and solution from the evidence only."""
    url = base_url.rstrip("/") + "/chat/completions"
    for finding in findings:
        payload = {
            "model": model or "gpt-4o-mini",
            "temperature": 0.2,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a drive-test engineer. Rewrite the root cause and the solution "
                        "using only the evidence in the user message. Write full sentences. "
                        "Do not invent counters, cells, or times. Do not use a bare YES. "
                        "Do not end a sentence with an ellipsis. "
                        "Reply as JSON with keys root and solution."
                    ),
                },
                {"role": "user", "content": _brief(finding)},
            ],
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            text = body["choices"][0]["message"]["content"]
            parsed = json.loads(text[text.find("{") : text.rfind("}") + 1])
        except (urllib.error.URLError, KeyError, json.JSONDecodeError, TimeoutError) as exc:
            if log:
                log(f"Cloud model skipped one call ({exc}). The evidence text stays.")
            continue
        root = str(parsed.get("root") or "").strip()
        solution = str(parsed.get("solution") or "").strip()
        if root:
            finding["root_cause"] = root
        if solution:
            finding["solution"] = solution
        finding["ai_mode"] = "cloud"
    return findings
