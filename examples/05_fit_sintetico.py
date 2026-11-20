"""Dimostrazione del fit senza file ROOT (utile per testare l'installazione).

Esecuzione:
    python examples/05_fit_sintetico.py --out results/fit_sintetico.png
"""

import argparse
from pathlib import Path
import numpy as np
import octoananas as oa


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="results/fit_sintetico.png")
    args = parser.parse_args()

    rng = np.random.default_rng(2026)
    data = np.concatenate((rng.normal(1.5, .12, 5000), rng.uniform(.8, 2.2, 500)))
    fit = oa.fit_hist(data, model="gauss_flat", bins=80, range=(.8, 2.2))
    print(fit.table().to_string(index=False))
    print("FWHM:", fit.fwhm())
    plot = fit.plot(xlabel="ampiezza", title="Fit dimostrativo")
    print("Figura:", plot.save(Path(args.out)))
    plot.close()


if __name__ == "__main__":
    main()
