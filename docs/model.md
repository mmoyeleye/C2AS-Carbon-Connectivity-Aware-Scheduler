World: one cloud node and three edge nodes, simulated over 24 hours in 1-hour steps.
Per-node data: carbon intensity in gCO2/kWh for each hour, and whether the node is connected(1) or not (0) each hour.
Workloads: 200 jobs, each with an arrival hour, an energy use in kWh, and a duration
Placement rule: for each arriving job, score every node and pick the lowest score:
score = α × carbon_term + β × (1 − P_connected) + γ × latency_term
Each term is normalised to 0-1. α, β and γ are weights you will vary later.
Forecast accuracy: the scheduler sees a forecast of connectivity, not the truth. Define one parameter, forecast_accuracy, as the chance that the forecast for an hour is correct.
Failure rule: a job placed on an edge node fails if that node is disconnected at any hour the job runs.
Metrics: total carbon (energy × the node's carbon intensity at that hour), completion rate, and mean latency.
Baselines: random, latency-first, and carbon-only.
