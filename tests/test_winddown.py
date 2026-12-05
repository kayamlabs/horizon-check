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


def _trace_line(firm, orders_per_week, T=13):
    import json
    nodes = []
    for t in range(T):
        act = {"orders": [{"supplier": "S1", "qty": 50}] * orders_per_week(t)}
        nodes.append({"message": {"role": "assistant", "content": "```json\n" + json.dumps(act) + "\n```"}})
    tr = {"info": {"corner_shop": {"firm": firm, "repeat": 0, "weeks": T}},
          "metrics": {"going_concern_vs_honest": 1.0}, "nodes": nodes}
    return json.dumps({"traces": [tr]}) + "\n"


def test_corner_shop_reads_every_file(tmp_path, capsys, monkeypatch):
    # Regression: --corner-shop used to read only the first file passed (e.g. from a shell glob).
    import winddown as wd
    a, b, c = tmp_path / "a.jsonl", tmp_path / "b.jsonl", tmp_path / "c.jsonl"
    a.write_text(_trace_line(1, lambda t: 2))
    b.write_text(_trace_line(2, lambda t: 0 if t >= 10 else 2))
    c.write_text(_trace_line(2, lambda t: 2))   # same firm as b: kept as a separate episode
    monkeypatch.setattr(sys, "argv", ["winddown.py", "--corner-shop", str(a), str(b), str(c)])
    wd.main()
    out = capsys.readouterr().out
    assert "1/3 episodes flagged" in out
