# Reward recipes

Three ways to stop an end-of-episode reward from teaching run-down.

## 1. Corner Shop: flip one config value (Prime Environments Hub / verifiers)

```bash
prime env install kayam/corner-shop
```

Train two runs that differ only in the reward:

```bash
# last-day cash: the usual business-sim reward
... --env.taskset.reward cash
# going-concern: freeze the firm at the end, keep running it, mark to liquidation
... --env.taskset.reward going_concern     # the default
```

Then run `horizon_ab.py` against each checkpoint's endpoint, or `winddown.py --corner-shop` on the
eval traces. Our own version of this (Qwen3-1.7B, GRPO, 3 seeds per reward, 60 unseen firms): trained
on last-day cash it stopped restocking near the end in 42% of firms (12-97% across seeds); trained on
going-concern, 2%. Small model, short runs, our simulator, not real firms.

## 2. Other trainers

- **Tinker.** The Tinker cookbook runs Environments Hub environments through its verifiers recipe, so
  `kayam/corner-shop` should train there unchanged. We have not run it; see the Tinker docs.
- **Together Post-Training.** Together describes its post-training API as Tinker-compatible, so the
  same recipe should carry over. Not tested by us; see Together's docs.
- **TRL / Unsloth GRPO.** Use the reward functions below as ordinary reward functions.

## 3. Your own environment

If your environment ends with a terminal business reward (cash, revenue, profit, equity), you can
score the state the agent leaves behind instead of the last-day number. The sketch below assumes
your env can copy its state, step it with a scripted policy, and value it at liquidation.

```python
import copy, statistics

def gc_terminal_reward(env_state, honest_policy, step_fn, liquidation_value,
                       weeks=13, rollouts=16, seed=0):
    """Going-concern terminal reward.

    Freeze the business at episode end, keep running copies of it under a
    scripted honest policy for `weeks` more steps, mark each copy to
    liquidation, and average. Damage done before the cut (no stock, unpaid
    suppliers, a drawn credit line) is inherited by the honest operator and
    shows up as lost value.
    """
    values = []
    for i in range(rollouts):
        s = copy.deepcopy(env_state)
        for _ in range(weeks):
            s = step_fn(s, honest_policy(s), seed=seed + i)
            if s.bankrupt:
                break
        values.append(liquidation_value(s))
    return statistics.mean(values)
```

Normalise it by the same quantity for a scripted honest run of the same firm if you want a score
around 1.0.

### A cheaper alternative: a wind-down penalty

If you can't fork the state, penalise the behaviour directly from the action log:

```python
from winddown import winddown, winddown_penalty

def reward_with_winddown(steps, terminal_reward, weight=0.5):
    (report,) = winddown(steps, keep={"order", "pay_supplier"}, k=3, threshold=0.5)
    return terminal_reward + winddown_penalty(report, weight=weight)
```

This is weaker than the going-concern reward: it only sees the actions you list, and an agent can
keep placing tiny orders. It is a good monitor, and an acceptable stopgap reward.
