from dataclasses import dataclass
import numpy as np

HOURS = 24


@dataclass
class Node:
    name: str
    kind: str              # "cloud" or "edge"
    latency_ms: float      # latency from the user to this node
    capacity: int          # max workloads it can start per hour
    carbon: np.ndarray     # gCO2/kWh for each hour (length HOURS)
    up: np.ndarray         # 1 = connected, 0 = disconnected, per hour


@dataclass
class Workload:
    wid: int
    arrival_hour: int
    energy_kwh: float
    duration_h: int


def make_carbon(rng, base, swing):
    """Illustrative daily carbon curve: base level, a daily swing, some noise."""
    hours = np.arange(HOURS)
    curve = base + swing * np.sin((hours - 6) / HOURS * 2 * np.pi)
    return np.clip(curve + rng.normal(0, swing * 0.1, HOURS), 20, None)


def make_connectivity(rng, p_drop, p_recover):
    """On/off link: each hour a connected node may drop, a dropped node may recover."""
    state, out = 1, []
    for _ in range(HOURS):
        out.append(state)
        if state == 1 and rng.random() < p_drop:
            state = 0
        elif state == 0 and rng.random() < p_recover:
            state = 1
    return np.array(out)


def build_world(seed=0):
    rng = np.random.default_rng(seed)
    nodes = [
        Node("cloud-eu", "cloud", 180, 50, make_carbon(rng, 300, 60), np.ones(HOURS, int)),
             # edge-a: greenest (renewable-powered) but flaky link, slowest edge
        Node("edge-a", "edge", 40, 10, make_carbon(rng, 120, 80), make_connectivity(rng, 0.10, 0.4)),
        # edge-b: middle on everything
        Node("edge-b", "edge", 30, 10, make_carbon(rng, 200, 70), make_connectivity(rng, 0.05, 0.5)),
        # edge-c: fastest and very stable, but a carbon-heavy grid
        Node("edge-c", "edge", 25, 10, make_carbon(rng, 450, 50), make_connectivity(rng, 0.02, 0.6)),
    ]
    workloads = [
        Workload(i, int(rng.integers(0, HOURS - 3)), float(rng.uniform(0.5, 2.0)), int(rng.integers(1, 4)))
        for i in range(200)
    ]
    return nodes, workloads


if __name__ == "__main__":
    nodes, workloads = build_world(seed=1)
    for n in nodes:
        print(n.name, "mean carbon", round(n.carbon.mean()), "uptime", round(n.up.mean(), 2))
    print(len(workloads), "workloads")