"""Scatter con colorazione della densità locale (senza file ROOT).

Esecuzione dalla cartella del progetto: python examples/08_scatter_densita.py
"""

import numpy as np
import pandas as pd
import octoananas as oa


def main():
    rng = np.random.default_rng(14)
    n = 8000
    x = np.concatenate([rng.normal(0.0, 0.7, 6000), rng.normal(2.8, 0.5, 2000)])
    y = np.concatenate([rng.normal(0.0, 0.5, 6000), rng.normal(1.5, 0.6, 2000)])
    df = pd.DataFrame({
        "amplitude": x,
        "baseline": y,
        "timestamp.timestamp": np.arange(n, dtype=float) + 1_700_000_000,
        "timestamp.timefromstartrun": np.arange(n, dtype=float) / 100,
    })
    data = oa.EventDataset.from_dataframe(df)
    plot = data.scatter(
        "amplitude", "baseline", color_by_density=True,
        density_bins=65, density_log=True, cmap="viridis", click=True,
        title="Scatter colorato per densità locale",
    )
    plot.save("scatter_densita.png")
    plot.show()


if __name__ == "__main__":
    main()
