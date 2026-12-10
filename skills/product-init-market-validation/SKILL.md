---
name: product-init-market-validation
description: 当数字产品或服务在投入开发前，需要判断目标客户、真实痛点、既有行为/支出、触达途径，或设计有边界的市场验证实验与客户访谈时使用；不用于股票研判、代码实施或真实投放发布。
---

# Product Initiation Market Validation

## Overview

Use this skill to decide what deserves validation before someone builds. For digital-first markets, connect problem evidence, demand momentum, commercial behavior, competitors, and distribution into a clear pre-build verdict. Preserve what is evidence, label what is inference, and never present proxy signals as proof of demand.

Use the user's requested language for outputs and working artifacts. Preserve source language when quoting; label translations. This centrally maintained adaptation comes from `market-research-sprint` (RALVY) and retains the MIT notice in [LICENSE.txt](LICENSE.txt).

## Task Scope and Boundaries

This is the independent market-validation execution Skill of the Product Initiation SOP, and it can also be used directly. It does not call its orchestrator or any other business Skill/SOP. Use the smallest mode for the current request; supplied notes, interviews or accepted research artifacts may satisfy its inputs without restarting collection. Use available tools directly when needed, not another business Skill as a hidden method layer. An experiment plan, offer hypothesis or landing-page brief is a document, not authorization to contact people, collect payments, build or publish a page.

## Workflow

Choose the smallest workflow that answers the user:

1. **Market map**: use when the user wants ideas, categories, niches, or a focused market tree.
2. **Source query pack**: use when the user needs Reddit/community/web search queries before data collection.
3. **Pain-point extraction**: use when the user provides comments, reviews, transcripts, links, or search results.
4. **Customer interview evidence**: use when planning non-leading interviews or analyzing authorized interview notes. Reconstruct a specific past episode, alternatives tried, action/spend, and evidence gaps; read `references/customer-interviews.md`.
5. **Pre-build validation**: use for “market explorer,” “validate idea,” “before building,” trend research, or competitor traction. Run the full pipeline below.
6. **Gap and offer generation**: use after a candidate passes the gates, or when the user explicitly asks for hypotheses.
7. **Landing-page brief**: use after the gates pass or when explicitly requested. Label weakly evidenced positioning as a hypothesis.
8. **Full sprint**: run the pre-build pipeline end-to-end. Do not automatically generate an offer or landing page.

## Pre-Build Pipeline

For a full pre-build decision, cover the following dimensions as applicable. Existing qualified evidence can satisfy them; missing optional sources do not force the whole task to restart:

1. Define the market, buyer, job-to-be-done, geography, and candidate segments.
2. Find repeated problem evidence across independent source families.
3. Assess timing, seasonality and geography when relevant; Google Trends is an optional source, not a required tool or a purchase-intent gate.
4. Find action or spend through workarounds, paid products, pricing, and relevant verified-revenue comparables.
5. Compare relevant direct competitors, substitutes and analogs as evidence allows. Choose depth for the actual decision, not a fixed product count.
6. Identify one repeatable way to reach the buyer.
7. Check the problem, action/spend and reachability evidence for the stated decision scope; rank only eligible candidates when comparison is requested.
8. Propose a bounded manual experiment with success/stop criteria and a timeframe suited to the buyer cycle, budget and task. One or two weeks can be a starting heuristic, not a universal deadline.

Read only the reference file needed for the current task:

- `references/research-workflow.md`: intake, evidence collection, signal interpretation, scoped evidence checks, verdicts, and optional ranking.
- `references/customer-interviews.md`: interview prompts, past-behavior reconstruction, and traceable evidence records; read only for interview work.
- `references/query-patterns.md`: problem, trend, commercial, competitor, and distribution research patterns.
- `references/offer-and-landing.md`: post-gate opportunity generation, offer shaping, and landing-page formats.

## Ground Rules

- Do not quote users unless the text was provided by the user or retrieved from a visible source.
- Separate **Evidence**, **Inference**, **Unknowns**, and **Recommendation**.
- For every material signal, record the source, access date, what it proves, what it does not prove, and confidence.
- Default to public web pages. Do not require Google Trends alpha access, a TrustMRR API key, or a Product Hunt token; user-provided links or exports are optional accelerators.
- If using live web, cite opened sources. If browsing is unavailable or blocked, analyze qualified supplied material, identify the affected evidence gaps and offer a query/export pack when useful. Use `Research more` when decision-critical evidence is missing; do not block a well-supported bounded experiment just because an optional web source is unavailable.
- For Reddit/community analysis, prioritize first-person pain, attempted solutions, workarounds, tradeoffs, emotional stakes, repeated complaints, and requests for alternatives.
- For interviews, distinguish what the participant actually did from what they say they might do. A compliment, hypothetical purchase answer, or stated interest does not pass the action/spend gate. Plan by default; actual contact or form submission needs the corresponding specific authorization. Existing valid same-scope authorization can be used without asking again; a verdict alone never grants new external actions.
- Keep shallow complaints, hypotheticals and advice-only material separate from concrete problem evidence; they can inform hypotheses or query planning but do not pass a behavior gate.
- Treat Google Trends as normalized relative interest, not market size, absolute search volume, or revenue. A low Trends value alone cannot kill an idea with strong paid behavior.
- Treat Product Hunt votes and comments as launch attention, not revenue or retention.
- Treat commercial-platform data as evidence for the listed company and date only. Check the actual verification method and scope before calling it verified; unknown provenance stays platform-reported. An adjacent product does not prove this candidate has demand.
- Do not default to broad TAM claims. Check evidence for the stated decision before any requested opportunity comparison.
- For sensitive domains such as health, legal, finance, parenting, custody, or mental health, avoid professional claims and include appropriate uncertainty.

## Evidence Checks and Verdicts

A `Validate now` verdict means **start the stated bounded experiment**, not that demand, market size, revenue or product-market fit has already been validated. State the segment, geography, evidence scope and remaining assumptions.

For that decision, check:

1. **Problem**: concrete experienced episodes for the same buyer/job, with enough independent cases and counterevidence checks for the decision risk. Three examples/two source families can guide an initial public scan, not replace evidence judgment or serve as a universal quota. Distinct customers may provide independent cases even through one interview channel; duplicates, reposts and shared underlying evidence are not independent. Report selection/channel bias and limits on generalization.
2. **Action/spend**: evidence tied to the same segment/job, such as past purchase, a costly workaround, completed switch or a concrete test commitment. Distinguish recorded action, participant claims and researcher inference. A test commitment is not a completed sale; an analog's revenue alone cannot prove this buyer will pay.
3. **Reachability**: a specific active channel or given target group and a repeatable path to the intended buyers. A path being available does not authorize outreach.

Google Trends, launch votes and arbitrary counts cannot override these checks. Explicit user/project experiment contracts take precedence; never invent a passed gate or broaden the supported scope.

Use a verdict appropriate to the requested decision:

- **Validate now**: enough evidence to start the bounded manual test; state exactly what remains unvalidated.
- **Research more**: decision-critical evidence is missing, thin, inaccessible or contradictory.
- **Pivot**: evidence supports a problem but undermines the current buyer, segment, wedge or channel.
- **Kill**: defined targeted research and negative evidence justify stopping this candidate/wedge. Do not infer that the entire market is absent, or kill because a source is blocked.

A question guide, supplied-interview analysis, query pack or requested hypothetical offer does not require a full-sprint verdict. Mark uncollected material and hypotheses honestly. When ranking is requested, use evidence-linked qualitative comparison or explicit subjective 1–5 scores; scores are not statistical confidence and never repair a failed evidence check.

## Default Output

For full sprint requests, adapt the following to the user’s language and actual decision. Optional trend/interview/ranking sections appear only when relevant; no empty quota-filling tables:

```markdown
**Verdict**
Validate now / Research more / Pivot / Kill

1-3 direct sentences explaining the gate result and biggest remaining assumption.

**Research Snapshot**
- Market:
- Target customer:
- Geography/language:
- Evidence quality:
- Main unknown:

**Gate Card**
| Evidence check | Supported/Unknown/Contradicted | Evidence | Missing proof |
|---|---|---|---|

**Problem Evidence**
| Problem | Segment/JTBD | Source family | Source/date | Evidence | Workaround/action |
|---|---|---|---|---|---|

**Interview Evidence** (only when interviews were actually provided or conducted with authorization)
| Interview ID | Past episode | Alternatives/action/spend | Evidence pointer | Inference or unknown |
|---|---|---|---|---|

**Timing / Optional Trends Snapshot**
- Topic or exact term:
- Geography:
- Five-year direction:
- Twelve-month direction:
- Seasonality/spike risk:
- Rising related queries:
- Limitation:

**Competitors and Successful Analogs**
| Product | Type | Audience/JTBD | Pricing | Traction source/date | Complaints/gap | Transferable mechanism |
|---|---|---|---|---|---|---|

**Distribution**
- Reachable channel:
- Evidence of activity:
- Repeatable access path:

**Evidence Ledger**
| Claim | Label | Source/date | What it proves | What it does not prove | Confidence |
|---|---|---|---|---|---|

**Inference and Unknowns**
- Inference:
- Unknowns:

**Eligible Opportunity Ranking**
| Candidate | Problem | Action | Momentum | Gap | Reachability | Validation speed |
|---|---:|---:|---:|---:|---:|---:|

**Pre-Build Experiment**
1. Bounded manual test and timeframe:
2. Success metric:
3. Kill criterion:
4. Next step: test / collect evidence / pivot / stop
```

Omit ranking when no candidate passes the gates. Offer/landing briefs appear only when requested; before evidence is sufficient they remain clearly labeled test hypotheses, not validated positioning or implementation. Shorten the output when the user asks for only one stage.

## Quality Bar

Before finalizing, check:

- The answer is specific to the chosen market, not a generic template.
- Every quote is traceable to provided or retrieved text.
- Interview conclusions distinguish witnessed or recorded past actions, participant claims, and researcher inference; independent customer cases and repeated underlying sources are distinguished; a common recruitment channel remains a sampling limit, not proof that all cases are duplicates.
- Every material metric is traceable to an opened source and access date.
- Assumptions are named plainly.
- The verdict follows evidence appropriate to the declared scope; proxies never replace concrete problem/action/reachability evidence.
- Google Trends, Product Hunt, and TrustMRR are interpreted according to their stated limits.
- The comparison includes direct products, substitutes, and successful analogs where available.
- The niche overlap check compares audience, pain, job-to-be-done, current workaround, buyer, channel, and customer language.
- Similar labels alone are not enough to merge niches; uncertain overlaps are labeled as hypotheses.
- The test has a feasible timeframe and success/stop criteria for the actual buyer cycle; a short check-in is not mistaken for completed purchasing evidence.
- A failed or unproven gate never produces an unqualified offer or landing-page recommendation.
