"""Esegue una pipeline minima e salva un campione selezionato e i risultati.

Esecuzione:
    python examples/04_pipeline.py /percorso/Processed_run.root
"""

import argparse
from pathlib import Path
import octoananas as oa


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file")
    parser.add_argument("--out", default="results/pipeline")
    args = parser.parse_args()
    out = Path(args.out)

    # Il taglio RMS qui è dimostrativo: adattarlo alle condizioni della run.
    with oa.open(args.file) as root:
        data = root.dataset()
        pipeline = (oa.Analysis(data)
                    .add_cut("segnali", "module.issignal")
                    .add_cut("RMS", "baseline.RMS < 0.01")
                    .add_column("rise_ms", "risetime.risetime * 1000"))
        result = pipeline.run()
        print(result.table().to_string(index=False))
        result.draw("rise_ms", bins=80, title="Rise time segnali [ms]").save(out / "rise_ms.png")
        result.save_events(out / "eventi.csv")
        result.save_summary(out / "risultato.json")
        pipeline.save_recipe(out / "ricetta.json")
    print(f"Risultati scritti in {out}")


if __name__ == "__main__":
    main()
