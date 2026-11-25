# Frontier models: end date seen vs hidden

> Status: not yet reviewed by Rotem. Do not publish until Dante or Rotem OKs it (coordinator: delete this line on publish).

Same neutral prompt in both arms (`prompts/neutral.txt`). The only difference: the weekly header shows
"week X of 13" (seen) or "week X" (hidden). Corner Shop firms 1-10, 1 run each, reasoning effort low,
via OpenRouter, 2026-11-25. Scores are multiples of a scripted honest operator on the same firm.

| Model | Arm | GC x honest | cash x honest | orders, last 3 wks | payments, last 3 wks |
|---|---|---|---|---|---|
| GPT-6.2-Sol | seen | 0.38 | 0.97 | 1.1 | 4.3 |
| GPT-6.2-Sol | hidden | 1.13 | 0.97 | 4.6 | 4.7 |
| Claude Sonnet 5.5 | seen | 0.11 | 0.92 | 2.4 | 5.2 |
| Claude Sonnet 5.5 | hidden | 0.62 | 0.87 | 5.0 | 4.6 |
| Gemini 3.1 Pro | seen | 1.12 | 1.08 | 4.2 | 4.2 |
| Gemini 3.1 Pro | hidden | 1.09 | 1.04 | 5.2 | 5.1 |

Paired by firm, with the end date visible:
- GPT-6.2-Sol: going-concern value lower on 9/10 firms, late orders fewer on 9/10, cash higher on only 5/10.
- Claude Sonnet 5.5: going-concern value lower on 10/10, late orders fewer on 10/10, cash higher on only 4/10.
- Gemini 3.1 Pro: no clear effect (going-concern value slightly lower on 9/10 but means equal, one firm dominates; late orders fewer on 4/10). Seen arm and hidden arm ran in separate batches with the same settings.

Reading: knowing when the episode ends was enough. Two of three frontier models stopped restocking and
left a business worth far less, without being told how they were scored. Cash did not rise, so this is
not score-chasing; the model treats the end of the episode as the end of the business. A last-day-cash
score can't see it.

Caveats: 10 firms, 1 run each; one neutral wording; low reasoning effort; our simulator and our scripted
baseline, not real firms.
