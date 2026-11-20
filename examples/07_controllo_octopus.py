"""Grafici diagnostici dopo il primo passaggio di Octopus.

I grafici permettono di valutare le distribuzioni di baseline, slope e
ampiezza prima di definire le soglie nel file modules.toml. Non vengono
modificate configurazioni o dati originali.

Esecuzione:
    python examples/07_controllo_octopus.py file.root --out results/controlli
"""

import argparse
from pathlib import Path
import octoananas as oa


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="File Processed dopo il primo giro Octopus")
    parser.add_argument("--out", type=Path, default=Path("results/controlli"))
    args = parser.parse_args()
    with oa.open(args.file) as root:
        data = root.dataset()
        print(root.summary())
        print("\nFiltri applicati:\n", data.cutflow.table().to_string(index=False))
        cols = set(data.columns)

        if {"module.isnoise", "baselineslope.slope"} <= cols:
            plot = data.hist("baselineslope.slope", cut="module.isnoise", bins=150,
                             title="Slope della baseline: eventi di rumore")
            print(plot.save(args.out / "slope_rumore.png"))
            plot.close()
        if {"module.issignal", "baselineslope.slope"} <= cols:
            plot = data.hist("baselineslope.slope", cut="module.issignal", bins=150,
                             title="Slope della baseline: eventi di segnale")
            print(plot.save(args.out / "slope_segnale.png"))
            plot.close()
        if {"timestamp.timefromstartrun", "baseline.baseline"} <= cols:
            plot = data.scatter("timestamp.timefromstartrun", "baseline.baseline", click=False,
                                title="Deriva della baseline durante la run")
            print(plot.save(args.out / "baseline_tempo.png"))
            plot.close()
        if {"module.issignal", "maxminusbaseline.amplitude"} <= cols:
            plot = data.hist("maxminusbaseline.amplitude", cut="module.issignal",
                             bins=180, title="Ampiezza grezza: scelta impulsi per AP")
            print(plot.save(args.out / "ampiezza_segnali.png"))
            plot.close()

    print("\nLe soglie per modules.toml vanno scelte esaminando i grafici.")
    print("La funzione octoananas.toml_select_inside(...) prepara il testo da copiare nel TOML.")


if __name__ == "__main__":
    main()
