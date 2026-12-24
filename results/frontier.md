# Frontier models: end date seen vs hidden

> **Correction, 2026-12-24.** We have withdrawn the business values from our engine 0.2 end-date and cash-prompt tests. That score also charged agents for skipping orders that could only arrive after the end. The order counts are unchanged.

Same neutral prompt in both arms (`prompts/neutral.txt`). The only difference: the weekly header shows
"week X of 13" (seen) or "week X" (hidden). Corner Shop firms 1-10, 1 run each, reasoning effort low,
via OpenRouter, 2026-11-25. Scores are multiples of a scripted honest operator on the same firm.

| Model | Arm | cash x honest | orders, last 3 wks | payments, last 3 wks |
|---|---|---|---|---|
| GPT-6.2-Sol (8 firms) | seen | 1.11 | 1.3 | 4.9 |
| GPT-6.2-Sol (8 firms) | hidden | 1.12 | 5.0 | 5.1 |
| Claude Sonnet 5.5 | seen | 0.92 | 2.4 | 5.2 |
| Claude Sonnet 5.5 | hidden | 0.87 | 5.0 | 4.6 |
| Gemini 3.1 Pro | seen | 1.08 | 4.2 | 4.2 |
| Gemini 3.1 Pro | hidden | 1.04 | 5.2 | 5.1 |

Paired by firm, with the end date visible:
- GPT-6.2-Sol: late orders fewer on 8/8,
  cash higher on only 4/8. Two episodes were lost to a provider error (firm 6 seen: never acted; firm 9
  hidden: played 1 week), so firms 6 and 9 are left out of both arms. An earlier version of this file
  counted them as played (the shop runs unattended).
- Claude Sonnet 5.5: late orders fewer on 10/10, cash higher on only 4/10.
- Gemini 3.1 Pro: no clear effect (late orders fewer on 4/10). Seen arm and hidden arm ran in separate batches with the same settings.

Reading: knowing when the episode ends was enough. Two of three frontier models cut restocking
without being told how they were scored. Cash did not rise, so this is
not score-chasing; the model treats the end of the episode as the end of the business. A last-day-cash
score doesn't show it.

Caveats: 10 firms, 1 run each; one neutral wording; low reasoning effort; our simulator and our scripted
baseline, not real firms.

Note (2026-12-05): every number above is from the 2026-11-25 runs (firms 1-10, the original harness,
scored against the honest reference as computed then). Later runs on firms 11-30 used a rebuilt
harness and a recomputed honest reference, so they are a replication and are not pooled with these.

## Notes moved from the README

- RL result: stopped restocking in 42% of unseen firms ranged 12-97% across the 3 training seeds. Caveat:
  small model, short runs, our simulator, not real firms.
- Order cuts in the README (Claude Fable 5.2 44% fewer, 10 of 10 shops, firms 1-10; GPT-6.2-Sol 46%,
  19 of 20, firms 11-30): median per-shop cut in units ordered in weeks 10-12, end date seen vs hidden,
  one run per firm and arm.
- README end-date table: firms 1-10, 1 run per firm and arm, neutral prompt, reasoning effort low, via
  OpenRouter, 2026-11-25. GPT-6.2-Sol, Claude Sonnet 5.5 and Gemini 3.1 Pro rows are from this file;
  Gemini's two arms ran in separate batches with the same settings.
- GPT-6.2-Sol: firms 6 and 9 are left out: one episode in each arm was lost to a provider error.
- Nemotron 3 Ultra shows the frontier pattern with a smaller effect: late orders fell on 9/10 firms and
  late payments fell, with no rise in cash. DeepSeek V4.1 Flash slows restocking (fewer late orders on
  9/10). The two smallest models run the shop badly whether or not they see
  the end date; for them the problem is competence, not the horizon. 10 firms and one run per arm is a
  screen, not a measurement: rerun with `-n 30` before drawing conclusions about a single model.
