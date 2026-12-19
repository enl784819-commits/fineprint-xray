#!/usr/bin/env python3
"""FinePrint X-Ray: audit contest fine print in ONE long-context Savant request.

Feed it every source that describes a contest (announcement email, landing
page, official rules, FAQ, terms). Instead of chunking + RAG, the whole
corpus goes to SubQ Savant in a single request, so the model can spot where
sources disagree (e.g. an email deadline that the official rules later
extended) and quote the exact evidence for every claim.

Usage:
  export SUBQ_API_KEY=...            # your key from console.subq.ai
  python3 fineprint_xray.py --profile "solo builder, 20, based in China, AI-assisted entry" \
      https://subq.ai/contextmax https://subq.ai/contextmax/rules
  python3 fineprint_xray.py --dry-run rules.html announcement.txt   # no API call
"""
import argparse, html, json, os, re, sys, urllib.request

API = "https://api.subq.ai/v1/responses"
MODEL = "subq-savant-1.4"

PROMPT = """You are auditing contest fine print for one entrant.
Entrant profile: {profile}

Below are {n} sources, each fenced with its origin. Read ALL of them as one
corpus. Answer ONLY from these sources; quote exact evidence (<=25 words per
quote) for every factual claim. Where sources disagree, the official rules
win, and you must flag the conflict explicitly.

Return JSON with keys:
- verdict: "enter" | "enter_with_caveats" | "skip" | "unclear"
- deadline: {{value, timezone, evidence, conflicts: [{{source, value}}]}}
- eligibility: {{ok: true|false|null, reasons: [...], evidence: [...]}}
- prizes: [{{name, amount, cash_vs_credits, evidence}}]
- must_submit: [{{item, evidence}}]
- ai_rules: {{allowed: true|false|null, notes, evidence}}
- traps: [{{trap, evidence}}]   # fees, rights grabs, residency, tax, KYC...
- conflicts: [{{topic, sources_disagree: [...], resolution}}]
- next_steps: [string]

SOURCES:
{sources}
"""


def load(src: str) -> str:
    if src.startswith(("http://", "https://")):
        req = urllib.request.Request(src, headers={"User-Agent": "fineprint-xray/0.1"})
        raw = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    else:
        raw = open(src, encoding="utf-8", errors="replace").read()
    if "<html" in raw[:2000].lower() or "<body" in raw[:5000].lower():
        raw = re.sub(r"<script.*?</script>|<style.*?</style>", " ", raw, flags=re.S | re.I)
        raw = html.unescape(re.sub(r"<[^>]+>", " ", raw))
        raw = re.sub(r"\s+", " ", raw)
    return raw.strip()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("sources", nargs="+", help="URLs or local .html/.txt/.md files")
    ap.add_argument("--profile", default="solo builder, 18+, AI-assisted entry")
    ap.add_argument("--effort", default="high", choices=["low", "high", "max"])
    ap.add_argument("--dry-run", action="store_true", help="print corpus stats, no API call")
    a = ap.parse_args()

    blocks, total = [], 0
    for i, src in enumerate(a.sources, 1):
        text = load(src)
        total += len(text)
        blocks.append(f"\n===== SOURCE {i}: {src} ({len(text)} chars) =====\n{text}")
    prompt = PROMPT.format(profile=a.profile, n=len(blocks), sources="\n".join(blocks))
    print(f"[fineprint-xray] {len(blocks)} sources, {total} chars "
          f"(~{total // 4} tokens) -> ONE Savant request, no chunking, no RAG",
          file=sys.stderr)
    if a.dry_run:
        print(prompt[:1200] + "\n... [dry-run: prompt truncated, no API call made]")
        return 0

    key = os.environ.get("SUBQ_API_KEY")
    if not key:
        sys.exit("Set SUBQ_API_KEY (get one at console.subq.ai).")
    body = json.dumps({"model": MODEL, "input": prompt,
                       "reasoning": {"effort": a.effort}}).encode()
    req = urllib.request.Request(API, data=body, method="POST", headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        resp = json.load(r)
    for item in resp.get("output", []):
        if item.get("phase") == "final_answer":
            print("".join(c.get("text", "") for c in item.get("content", [])))
    u = resp.get("usage", {})
    print(f"[usage] in={u.get('input_tokens')} out={u.get('output_tokens')} "
          f"total={u.get('total_tokens')}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
