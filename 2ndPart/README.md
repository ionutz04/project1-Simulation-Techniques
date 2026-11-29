# Partea a 2-a: Monte Carlo pentru difuzia unei molecule între doi pereți

O moleculă face un drum aleator între doi pereți absorbanți (0 și N = 10), pornind din K = 3.
Estimăm prin simulare probabilitatea ca ea să fie absorbită de peretele din dreapta
(valoare exactă 0,3) și numărul mediu de pași până la absorbție (valoare exactă 21).

- `montecarlo_difuzie.ipynb`: notebook-ul principal (kernel **R**).
- `main.py`: versiunea Python (NumPy), pentru comparație.
- `setup_r_kernel.sh`: instalează IRkernel și îl înregistrează în mediul uv (`.venv`).

## Pornire

```bash
sudo pacman -S --needed r gcc-fortran   # o singură dată
./setup_r_kernel.sh                     # uv sync + kernelul R în .venv
uv run jupyter lab montecarlo_difuzie.ipynb
```

Alegeți kernelul **R**, apoi *Run → Run All Cells*. Versiunea Python: `uv run python main.py`.
