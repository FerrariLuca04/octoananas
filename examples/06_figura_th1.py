"""Disegna un TH1 o TH2 già salvato nel ROOT in base al suo nome.

Esecuzione:
    python examples/06_figura_th1.py /percorso/file.root AP --save results/AP.png
"""

import argparse
import octoananas as oa


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file")
    parser.add_argument("histogram")
    parser.add_argument("--save", default="results/istogramma.png")
    parser.add_argument("--logx", action="store_true")
    parser.add_argument("--logy", action="store_true")
    parser.add_argument("--logz", action="store_true")
    args = parser.parse_args()

    with oa.open(args.file) as root:
        hist = root.hist(args.histogram)
        if isinstance(hist, oa.Hist2D):
            result = hist.plot(logx=args.logx, logy=args.logy, logz=args.logz)
        else:
            result = hist.plot(mode="line", logx=args.logx, logy=args.logy)
        print(result.save(args.save))
        result.close()


if __name__ == "__main__":
    main()
