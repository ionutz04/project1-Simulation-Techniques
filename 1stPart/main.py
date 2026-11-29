import random
from datetime import datetime, timezone, timedelta
import math
import json
import statistics
from pathlib import Path
from mpi4py import MPI

def requests_generator(rng: random.Random, rate = 0.7):
    requests, time_spend = [], []

    t = 0.0
    while True:
        t += rng.expovariate(rate)
        if t >= 600:
            break

        requests.append(t)
        time_spend.append(rng.gammavariate(2.0,0.5))

    return requests, time_spend


def temperature(ts: datetime, seed: int = 42) -> float:
    """Synthetic temperature (°C) at timestamp ts. Same seed + ts -> same value."""
    t = ts.timestamp() / 3600                                   # hours since epoch
    doy = ts.timetuple().tm_yday
    hour = ts.hour + ts.minute / 60
 
    # seasonal mean: coldest mid-January, warmest mid-July
    season = -math.cos(2 * math.pi * (doy - 15) / 365.25)      # -1 winter .. +1 summer
    mean = 11 + 11.5 * season
 
    # day/night cycle: coldest ~5:00, warmest ~15:00, bigger swing in summer
    amp = 4.5 + 1.5 * season
    daily = amp * math.cos(2 * math.pi * (hour - 15) / 24)
 
    # smooth "weather" noise: random slow waves fixed by the seed
    rng = random.Random(seed)
    noise = sum(rng.uniform(0.5, 1.5) * math.sin(2 * math.pi * t / rng.uniform(20, 200) + rng.uniform(0, 2 * math.pi))
                for _ in range(6))
 
    return round(mean + daily + noise, 2)


P_SEA_LEVEL = 101325.0
EPS = 287.05 / 461.5


def humidity(ts: datetime, seed: int = 42) -> float:
    T = temperature(ts, seed)
    t = ts.timestamp() / 3600
    doy = ts.timetuple().tm_yday

    season = -math.cos(2 * math.pi * (doy - 15) / 365.25)
    w = (6.25 + 2.75 * season) / 1000

    rng = random.Random(seed + 1)
    w *= 1 + sum(rng.uniform(0.02, 0.06) * math.sin(2 * math.pi * t / rng.uniform(20, 200) + rng.uniform(0, 2 * math.pi))
                 for _ in range(4))

    e = w * P_SEA_LEVEL / (EPS + w)
    e_s = 610.94 * math.exp(17.625 * T / (T + 243.04))

    rh = 100 * e / e_s
    return round(min(max(rh, 5.0), 100.0), 2)


def simulate(seed: int, start: datetime, servers: int = 1):
    rng = random.Random(seed)
    arrivals, services = requests_generator(rng)

    free_at, busy, waits, temps, hums = [0.0] * servers, 0.0, [], [], []
    for a, s in zip(arrivals, services):
        k = free_at.index(min(free_at))
        begin = max(a, free_at[k])
        waits.append(begin - a)
        free_at[k] = begin + s
        busy += s

        ts = start + timedelta(seconds=a)
        temps.append(temperature(ts))
        hums.append(humidity(ts))

    n = len(arrivals)
    return {
        "requests": n,
        "avg_wait": sum(waits) / n,
        "max_wait": max(waits),
        "p_wait": sum(w > 0 for w in waits) / n,
        "utilization": busy / (servers * max(max(free_at), 600)),
        "avg_temp": sum(temps) / n,
        "avg_hum": sum(hums) / n,
    }


def summary(values):
    m = len(values)
    mean = statistics.mean(values)
    sd = statistics.stdev(values)
    se = sd / math.sqrt(m)
    return mean, sd, se, 100 * se / abs(mean), mean - 1.96 * se, mean + 1.96 * se


SCENARIOS = {"A: 1 server": 1, "B: 2 servers": 2}
RUNS = 100
BASE = datetime(2026, 1, 1, tzinfo=timezone.utc)


if __name__ == "__main__":
    comm = MPI.COMM_WORLD
    rank, size = comm.Get_rank(), comm.Get_size()

    local = [(name, i, simulate(i, BASE + timedelta(hours=87 * i), servers))
             for name, servers in SCENARIOS.items()
             for i in range(rank, RUNS, size)]

    parts = comm.gather(local, root=0)
    if rank == 0:
        results = {name: [None] * RUNS for name in SCENARIOS}
        for part in parts:
            for name, i, r in part:
                results[name][i] = r

        with open(Path(__file__).parent.parent / "results.json", "w") as f:
            json.dump(results, f)

        for name, runs in results.items():
            print(name)
            for key in runs[0]:# type: ignore
                mean, sd, se, rse, lo, hi = summary([r[key] for r in runs])
                print(f"  {key:12s} mean={mean:.4f} sd={sd:.4f} se={se:.4f} rse={rse:.2f}% ci=[{lo:.4f}, {hi:.4f}]")
