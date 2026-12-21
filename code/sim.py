from pathlib import Path
import numpy as np
import pandas as pd
from models import build_world, HOURS


# ---------- forecast ----------
def make_forecast(nodes, accuracy, rng):
    """What the scheduler BELIEVES about connectivity.
    Each hour's forecast is correct with probability `accuracy`."""
    fc = []
    for n in nodes:
        wrong = rng.random(HOURS) > accuracy
        fc.append(np.where(wrong, 1 - n.up, n.up))
    return fc


# ---------- schedulers: each returns the index of the chosen node ----------
def hours_of(w):
    return range(w.arrival_hour, w.arrival_hour + w.duration_h)


def random_sched(w, nodes, free, fc, rng, **kw):
    return int(rng.choice(free))


def latency_first(w, nodes, free, fc, rng, **kw):
    return min(free, key=lambda i: nodes[i].latency_ms)


def carbon_only(w, nodes, free, fc, rng, **kw):
    # "currently greenest node": carbon at the arrival hour, ignores connectivity
    return min(free, key=lambda i: nodes[i].carbon[w.arrival_hour])


def c2as(w, nodes, free, fc, rng, alpha=0.4, beta=0.4, gamma=0.2, **kw):
    hrs = list(hours_of(w))
    mean_c = {i: np.mean([nodes[i].carbon[h] for h in hrs]) for i in range(len(nodes))}
    max_c = max(mean_c.values())
    max_l = max(n.latency_ms for n in nodes)
    best, best_score = None, None
    for i in free:
        p_conn = 1.0 if nodes[i].kind == "cloud" else float(np.mean([fc[i][h] for h in hrs]))
        score = (alpha * mean_c[i] / max_c
                 + beta * (1 - p_conn)
                 + gamma * nodes[i].latency_ms / max_l)
        if best_score is None or score < best_score:
            best, best_score = i, score
    return best


SCHEDULERS = {
    "random": random_sched,
    "latency_first": latency_first,
    "carbon_only": carbon_only,
    "C2AS": c2as,
}


# ---------- one simulation run ----------
def run(sched, nodes, workloads, accuracy=0.9, seed=0, **params):
    rng = np.random.default_rng(seed + 1000)
    fc = make_forecast(nodes, accuracy, rng)
    starts = [np.zeros(HOURS, int) for _ in nodes]      # workloads started per node per hour
    carbon_g, done, lat = 0.0, 0, []

    for w in sorted(workloads, key=lambda x: x.arrival_hour):
        free = [i for i, n in enumerate(nodes) if starts[i][w.arrival_hour] < n.capacity]
        i = sched(w, nodes, free, fc, rng, **params)
        starts[i][w.arrival_hour] += 1
        n = nodes[i]
        # energy is spent whether or not the job finishes
        per_hour = w.energy_kwh / w.duration_h
        carbon_g += sum(per_hour * n.carbon[h] for h in hours_of(w))
        # an edge job fails if the node is disconnected in any hour it runs
        ok = n.kind == "cloud" or all(n.up[h] == 1 for h in hours_of(w))
        done += ok
        lat.append(n.latency_ms)

    return {"carbon_kg": carbon_g / 1000, "completion": done / len(workloads),
            "latency_ms": float(np.mean(lat))}


def experiment(n_seeds=30, accuracy=0.9, **params):
    rows = []
    for seed in range(n_seeds):
        nodes, workloads = build_world(seed)
        for name, sched in SCHEDULERS.items():
            r = run(sched, nodes, workloads, accuracy=accuracy, seed=seed, **(params if name == "C2AS" else {}))
            rows.append({"scheduler": name, "seed": seed, **r})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    df = experiment()
    summary = df.groupby("scheduler")[["carbon_kg", "completion", "latency_ms"]].agg(["mean", "std"]).round(3)
    print(summary)
    out = Path(__file__).resolve().parent.parent / "results"
    out.mkdir(exist_ok=True)
    df.to_csv(out / "main_experiment.csv", index=False)