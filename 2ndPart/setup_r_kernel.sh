#!/usr/bin/env bash
# Instalează kernelul R (IRkernel) în mediul uv al proiectului (.venv),
# astfel încât `uv run jupyter lab` să ofere kernelul "R".
#
# Cerință (o singură dată, pe Arch):  sudo pacman -S --needed r gcc-fortran
set -euo pipefail
cd "$(dirname "$0")"

command -v Rscript >/dev/null || { echo "Rscript lipsește: sudo pacman -S --needed r gcc-fortran"; exit 1; }

uv sync
VENV="$(pwd)/.venv"

# Pachetele R se instalează în biblioteca personală a utilizatorului (R_LIBS_USER).
Rscript -e '
lib <- Sys.getenv("R_LIBS_USER")
dir.create(lib, recursive = TRUE, showWarnings = FALSE)
.libPaths(c(lib, .libPaths()))
if (!requireNamespace("IRkernel", quietly = TRUE))
  install.packages("IRkernel", lib = lib, repos = "https://cloud.r-project.org")
'

# Kernelspec-ul este scris în .venv/share/jupyter/kernels/ir, deci este vizibil
# doar pentru Jupyter-ul din acest mediu uv.
PATH="$VENV/bin:$PATH" Rscript -e "
.libPaths(c(Sys.getenv('R_LIBS_USER'), .libPaths()))
IRkernel::installspec(name = 'ir', displayname = 'R', prefix = '$VENV')
"

uv run jupyter kernelspec list
echo "Gata. Pornește cu:  uv run jupyter lab montecarlo_difuzie.ipynb"
