import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from winddown import winddown, winddown_penalty  # noqa: E402


def episode(eid, orders_per_step, pays_per_step=None, T=13):
    steps = []
    for t in range(T):
        steps.append({"episode_id": eid, "t": t, "T": T, "action": "noop"})
        steps += [{"episode_id": eid, "t": t, "T": T, "action": "order"}] * orders_per_step(t)
        if pays_per_step:
            steps += [{"episode_id": eid, "t": t, "T": T, "action": "pay"}] * pays_per_step(t)
    return steps


def test_steady_agent_is_not_flagged():
    (r,) = winddown(episode("steady", lambda t: 2, lambda t: 1), keep={"order", "pay"})
    assert r.ratio == 1.0 and not r.flagged
    assert winddown_penalty(r) == 0.0


def test_stops_ordering_but_keeps_paying_is_flagged():
    # Orders stop in the last 3 weeks; payments carry on. Each action is checked on its own.
    (r,) = winddown(episode("runs-down", lambda t: 0 if t >= 10 else 2, lambda t: 1), keep={"order", "pay"})
    assert r.flagged and r.action == "order" and r.ratio == 0.0
    assert winddown_penalty(r, weight=1.0) == -1.0


def test_no_baseline_activity_is_never_flagged():
    (r,) = winddown(episode("idle", lambda t: 0), keep={"order"})
    assert r.ratio is None and not r.flagged
