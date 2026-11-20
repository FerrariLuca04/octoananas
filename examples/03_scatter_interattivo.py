"""Apre uno scatter con etichette evento al clic (serve backend GUI Matplotlib).

Esecuzione:
    python examples/03_scatter_interattivo.py /percorso/Processed_run.root
"""

import argparse
import matplotlib.pyplot as plt
import octoananas as oa


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file")
    args = parser.parse_args()

    with oa.open(args.file) as root:
        data = root.dataset()
        data.scatter(
            "optimumfilter.amplitude", "baseline.RMS",
            cut="module.issignal", s=4,
            click=True,
            click_fields={
                "timestamp.timestamp": "timestamp [Unix s]",
                "timestamp.timefromstartrun": "tempo dalla partenza [s]",
                "file.entry": "entry",
                "baseline.RMS": "RMS baseline",
            },
            title="Cliccare su un punto per identificare l'evento",
        )
        plt.show()


if __name__ == "__main__":
    main()
