import json
import random
from datetime import timedelta
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from main import requests_generator, temperature, humidity, summary, BASE, RUNS

ROOT = Path(__file__).parent.parent
OUT = ROOT / "figures"
OUT.mkdir(exist_ok=True)


def trace(seed, servers):
    arrivals, services = requests_generator(random.Random(seed))
    start = BASE + timedelta(hours=87 * seed)
    free_at, waits = [0.0] * servers, []
    for a, s in zip(arrivals, services):
        k = free_at.index(min(free_at))
        begin = max(a, free_at[k])
        waits.append(begin - a)
        free_at[k] = begin + s
    temps = [temperature(start + timedelta(seconds=a)) for a in arrivals]
    hums = [humidity(start + timedelta(seconds=a)) for a in arrivals]
    return start, arrivals, temps, hums, waits


seed = 50
start, arrivals, temps, hums, waits_a = trace(seed, 1)
_, _, _, _, waits_b = trace(seed, 2)

fig, ax = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
ax[0].plot(arrivals, temps, ".", color="tab:red", ms=4)
ax[0].set_ylabel("Temperatura (°C)")
ax[1].plot(arrivals, hums, ".", color="tab:blue", ms=4)
ax[1].set_ylabel("Umiditate (%)")
ax[2].plot(arrivals, waits_a, ".", ms=4, label="A: 1 server")
ax[2].plot(arrivals, waits_b, ".", ms=4, label="B: 2 servere")
ax[2].set_ylabel("Așteptare (s)")
ax[2].set_xlabel("Momentul cererii (s de la start)")
ax[2].legend()
fig.suptitle(f"Replicarea {seed}: valorile returnate pentru fiecare cerere (start {start:%Y-%m-%d %H:%M} UTC)")
fig.tight_layout()
fig.savefig(OUT / "requests_trace.png", dpi=130) # type: ignore

all_t, all_h, all_m = [], [], []
for i in range(RUNS):
    s, arr, t, h, _ = trace(i, 1)
    all_t += t
    all_h += h
    all_m += [(s + timedelta(seconds=a)).month for a in arr]

fig, ax = plt.subplots(figsize=(8, 6))
sc = ax.scatter(all_t, all_h, c=all_m, cmap="twilight", s=3)
fig.colorbar(sc, label="Luna")
ax.set_xlabel("Temperatura (°C)")
ax.set_ylabel("Umiditate relativă (%)")
ax.set_title(f"Temperatura vs umiditate pentru toate cererile ({len(all_t)} cereri, {RUNS} replicări)")
fig.tight_layout()
fig.savefig(OUT / "temp_vs_humidity.png", dpi=130)# type: ignore

day = BASE + timedelta(days=195)
minutes = range(0, 24 * 60, 5)
fig, ax1 = plt.subplots(figsize=(10, 4))
ax1.plot([m / 60 for m in minutes], [temperature(day + timedelta(minutes=m)) for m in minutes], color="tab:red")
ax1.set_ylabel("Temperatura (°C)", color="tab:red")
ax1.set_xlabel("Ora (UTC)")
ax2 = ax1.twinx()
ax2.plot([m / 60 for m in minutes], [humidity(day + timedelta(minutes=m)) for m in minutes], color="tab:blue")
ax2.set_ylabel("Umiditate (%)", color="tab:blue")
ax1.set_title(f"Ce ar returna site-ul de-a lungul zilei de {day:%Y-%m-%d}")
fig.tight_layout()
fig.savefig(OUT / "daily_cycle.png", dpi=130) # pyright: ignore[reportArgumentType]

results = json.loads((ROOT / "results.json").read_text())
names = list(results)

fig, ax = plt.subplots(1, 2, figsize=(10, 4))
for j, key in enumerate(["avg_wait", "max_wait"]):
    ax[j].boxplot([[r[key] for r in results[n]] for n in names], tick_labels=names)
    for x, n in enumerate(names, 1):
        mean, _, _, _, lo, hi = summary([r[key] for r in results[n]])
        ax[j].errorbar(x + 0.25, mean, yerr=[[mean - lo], [hi - mean]], fmt="o", color="tab:red", capsize=4)
    ax[j].set_title(key + " pe replicare (s)")
fig.suptitle("Distribuția pe 100 de replicări; roșu = media ± IC 95%")
fig.tight_layout()
fig.savefig(OUT / "scenario_comparison.png", dpi=130)# type: ignore

keys = ["avg_wait", "max_wait", "p_wait", "utilization"]
print("| Indicator | Scenariu | Media | SD | SE | RSE (%) | IC 95% |")
print("|---|---|---|---|---|---|---|")
for key in keys:
    for n in names:
        mean, sd, se, rse, lo, hi = summary([r[key] for r in results[n]])
        print(f"| {key} | {n} | {mean:.4f} | {sd:.4f} | {se:.4f} | {rse:.2f} | [{lo:.4f}, {hi:.4f}] |")

for key in keys:
    diff = [a[key] - b[key] for a, b in zip(results[names[0]], results[names[1]])]
    mean, sd, se, rse, lo, hi = summary(diff)
    print(f"diff {key}: mean={mean:.4f} sd={sd:.4f} se={se:.4f} ci=[{lo:.4f}, {hi:.4f}]")
