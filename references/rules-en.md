# English De-AI & Clear Prose Rules (rules-en)

Synthesized from `blader/humanizer` (v4 tiered signal model), `hardikpandya/stop-slop` (directness & active voice), `conorbronsdon/avoid-ai-writing`, and `sepia` (leave slack & domain grounding). **Treat patterns as review signals, never blind find-and-replace rules.**

---

## 1. Tier-1 Tells (High Confidence — Act on One Sighting)

### A. Staging Instead of Stating
- **Not X, but Y / Negative parallelism**: `It's not just X; it's Y`, `This isn't about X—it's about Y`, `This does not mean X. It means Y.`, clipped tails (`..., no guesswork`).
  - *Before:* It's not just a linter; it's a guardrail for your entire engineering culture. It checks formatting on commit.
  - *After:* The linter checks formatting on commit.
  - *Keep:* The timeout happened during TLS handshake, not DNS resolution. (Both halves carry real diagnostic facts.)
- **Dramatic one-line closers & fragments**: `That is the real win.`, `Let that sink in.`, `Read that again.`, `Simple. Fast. Reliable.`, `And that changes everything.`
  - *Before:* We cut build times from 12 minutes to 90 seconds. That is the real win.
  - *After:* We cut build times from 12 minutes to 90 seconds.
  - *Keep:* We rolled back at 14:20 UTC. The migration locked the primary table for 18 seconds. (Short sentence carrying a new fact.)
- **Staged run-ups & throat-clearing**: `Here's the thing:`, `Here's why this matters:`, `In today's fast-paced world,`, `Let's dive in.`, `In this article, we will explore...`
  - Cut the announcement and start directly with the point.
- **Arguing with a phantom reader**: `You might think X, but actually Y`, `Many developers assume...` (unless referencing a documented misconception).

### B. Chatbot & Draft Residue
- `Certainly!`, `Great question!`, `Hope this helps!`, `Feel free to reach out if...`, knowledge-cutoff disclaimers, or meta-talk about the document (`As mentioned earlier in this comprehensive guide...`). Delete completely.

---

## 2. Tier-2 Tells (Context & Density Dependent)

### C. Inflated Language & Borrowed Authority
- **Overused AI stock words** (replace with plain, exact words unless domain-required):
  `delve`, `tapestry`, `pivotal`, `watershed`, `game-changer`, `landscape` (metaphorical), `underscore`, `foster`, `vibrant`, `seamless`, `holistic`, `realm`, `nuanced`, `testament to`, `navigate` (metaphorical), `leverage` (when `use` works), `utilize` (`use`), `robust` (when no failure metric is given), `cutting-edge`, `unleash`, `elevate`.
- **Shallow `-ing` tail clauses**: `...thereby ensuring seamless scalability`, `...highlighting the importance of reliability`, `...paving the way for future innovation`.
  - Cut unless it states a concrete mechanism or measured consequence.
- **Vague attribution**: `Experts agree`, `Industry observers note`, `Studies show` with no citation. Name the source or drop the fake authority.
- **Avoiding `is` / `are` / `has`**: Replace `serves as a unified hub for`, `boasts support for`, `stands as a key component of` with `is` or `has`.

### D. Mechanical Rhythm & Formatting
- **Forced rule of three**: Don't pad two concrete facts with a third vague one (`fast, reliable, and transformative` → `fast and reliable` or state exact latency and uptime).
- **Em-dash overuse (`—`)**: Useful occasionally; if nearly every paragraph uses `—` as universal glue, replace most with periods, commas, or parentheses.
- **Passive voice & inanimate actors**: Replace `Latency reductions were achieved by the caching layer` or `The decision emerged from testing` with `The caching layer cut P99 latency by 35%` or `We chose Redis after benchmarking both options`.
  - *Keep:* Passive voice is fine in patents, formal reports, or when the actor is genuinely irrelevant (`The release was tagged at 09:00 UTC`).
- **Stacked hedging**: `may potentially somewhat improve` → pick one accurate qualifier (`may improve`).
- **Decorative bold lead-ins & Title Case headings**: Avoid bolding the first 2–3 words of every bullet with a colon (`**Enhanced Performance:** ...`) unless the document is a scannable reference glossary. Use sentence case for section headings.

---

## 3. Bilingual EN ↔ ZH Translationese Guard

When translating or adapting between Chinese and English:
- **ZH → EN pitfalls**:
  - Eliminate Chinglish AI openings (`With the rapid development of...`, `It is worth noting that...`, `In summary, the future is bright`).
  - Unpack four-character idioms into concrete actions rather than adjective piles (`高效稳定赋能业务` → `cuts checkout latency from 400 ms to 90 ms`).
  - Keep parallel technical terms consistent with official docs/RFCs.
- **EN → ZH pitfalls**:
  - Break nested English relative clauses into natural Chinese clause order (cause/condition first, main action next).
  - Translate idioms and product terms by function rather than dictionary gloss (see `rules-zh.md`).

---

## 4. Quick 5-Point Self-Check (Before Delivery)

1. **Directness**: Does the first sentence state a fact, mechanism, or position—not announce the topic?
2. **Evidence**: Does every strong claim tie to a number, condition, source, or concrete example?
3. **Actor & Verb**: Can the reader see who did what, to what, and with what result?
4. **Leave Slack**: Did you preserve plain, ordinary sentences instead of turning every paragraph into a pull-quote?
5. **Register Fit**: Does the writing match the target venue (docs vs. patent vs. report vs. blog vs. social)?
