"""Salva grafici e confronti con tagli su TTree differenti.

Esecuzione:
    python examples/02_grafici_e_tagli.py /percorso/Processed_run.root
"""

import argparse
from pathlib import Path
import octoananas as oa


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file")
    parser.add_argument("--out", default="results/grafici")
    args = parser.parse_args()

    out = Path(args.out)
    with oa.open(args.file) as root:
        data = root.dataset()
        print(data.cutflow.table())
        print(data.info())

        histogram = data.hist(
            "optimumfilter.amplitude", bins=180, logy=True,
            groups={"segnali": "module.issignal", "rumore": "module.isnoise"},
            title="Ampiezze OF: segnale e rumore",
        )
        histogram.save(out / "ampiezza.png")
        histogram.close()

        sc = data.draw(
            "baseline.RMS:optimumfilter.amplitude",
            cut="module.issignal", click=False,
            title="Ampiezza OF contro RMS della baseline",
        )
        sc.save(out / "ampiezza_rms.png")
        sc.close()

        heatmap = data.draw(
            "baseline.RMS:optimumfilter.amplitude",
            cut="module.issignal", kind="hist2d", bins=(120, 80), logz=True,
        )
        heatmap.save(out / "ampiezza_rms_densita.png")
        heatmap.close()

        # Gli istogrammi già memorizzati in ROOT possono essere plottati direttamente.
        anps = root.hist("averagepowerspectrum_anps_power").plot(mode="line", logx=True, logy=True)
        anps.save(out / "ANPS.png")
        anps.close()
        anps_2d = root.hist("averagepowerspectrum_anps_power_freq").plot(logz=True)
        anps_2d.save(out / "ANPS_2d.png")
        anps_2d.close()

    print(f"Figure scritte in {out}")


if __name__ == "__main__":
    main()
