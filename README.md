# FinePrint X-Ray

**Contest announcements lie by omission. Official rules bury the truth.
FinePrint X-Ray reads both at once.**

Point it at every source that describes a contest — the announcement email,
the landing page, the official rules, the FAQ, the terms — and it sends the
*entire corpus* to [SubQ Savant](https://subq.ai) in **one long-context
request**. No chunking, no RAG, no retrieval lottery. Because the model sees
everything simultaneously, it can do the one thing retrieval can't: **catch
where the sources disagree with each other**, and quote the exact evidence.

## The catch that started this

SubQ's own Contextmaxxing announcement email said entries close
**Dec 15, 11:59 p.m. PT**. The official rules and contest page say
**Dec 18, 11:59 p.m. PT** — three extra days. A chunk-and-retrieve tool
answers whichever chunk it happens to fetch. FinePrint X-Ray flags the
conflict and resolves it in favor of the official rules.

## What you get

One JSON verdict for *your* profile (age, country, solo/team, AI-assisted):

- `verdict` — enter / enter with caveats / skip / unclear
- `deadline` — with timezone, evidence quote, and any conflicting dates
- `eligibility` — can *you* actually enter, and why
- `prizes` — amounts, cash vs. credits split
- `must_submit` — every required artifact
- `ai_rules` — is an AI-assisted entry allowed
- `traps` — fees, rights grabs, residency, KYC, tax withholding
- `conflicts` — every place the sources disagree, and which one wins
- `next_steps` — the concrete checklist

Every factual claim carries a short exact quote from the source. No quote,
no claim.

## How Savant is used

The whole corpus (rules + landing page + announcement + FAQ, easily
50k–500k tokens for real contests with terms and past-winner pages) goes into
a single `subq-savant-1.4` Responses API call. Long context isn't a
convenience here — cross-source contradiction detection is impossible if the
model never sees both statements in the same request.

## Run it

```bash
export SUBQ_API_KEY=...   # from console.subq.ai
python3 fineprint_xray.py \
  --profile "solo builder, 20, based in China, AI-assisted entry" \
  https://subq.ai/contextmax https://subq.ai/contextmax/rules
python3 fineprint_xray.py --dry-run rules.html email.txt   # inspect corpus, no API call
```

Zero dependencies, Python 3.10+ standard library only.
