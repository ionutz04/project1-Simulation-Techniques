"""Versiunea Python (pentru comparație): o moleculă face un drum aleator
între doi pereți absorbanți, aflați în pozițiile 0 și N.

Implementarea principală este în R, în `montecarlo_difuzie.ipynb`.
Rulare:  uv run python main.py
"""

import numpy as np

N, K = 10, 3  # pereții sunt în 0 și N; molecula pornește din K


def simulate(n, N=N, K=K, rng=None):
    """n molecule independente; întoarce (a_atins_peretele_drept, numar_de_pasi)."""
    rng = np.random.default_rng() if rng is None else rng
    x = np.full(n, K)
    steps = np.zeros(n, dtype=int)
    alive = np.ones(n, dtype=bool)
    while alive.any():
        idx = np.flatnonzero(alive)
        x[idx] += np.where(rng.random(idx.size) < 0.5, -1, 1)  # pas stânga/dreapta
        steps[idx] += 1
        alive = (x > 0) & (x < N)
    return (x == N).astype(float), steps.astype(float)


def summary(y):
    n, est, sd = y.size, y.mean(), y.std(ddof=1)
    se = sd / np.sqrt(n)
    return n, est, sd, se, se / est, est - 1.96 * se, est + 1.96 * se


def main():
    rng = np.random.default_rng(2026)
    exact = {"P(perete dreapta)": K / N, "E[număr pași]": K * (N - K)}
    for j, (name, ex) in enumerate(exact.items()):
        print(f"\n{name}: valoare exactă = {ex}")
        print(f"{'n':>8} {'estimare':>10} {'SD':>8} {'SE':>8} {'RSE':>7} {'IC95%':>22}")
        for n in (100, 1_000, 10_000, 100_000):
            y = simulate(n, rng=rng)[j]
            n, est, sd, se, rse, lo, hi = summary(y)
            print(f"{n:>8} {est:>10.4f} {sd:>8.4f} {se:>8.4f} {rse:>7.2%}   [{lo:.4f}, {hi:.4f}]")


if __name__ == "__main__":
    main()
