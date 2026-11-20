"""Interfaccia da terminale per esplorazione e grafici ROOT, senza Jupyter."""

from __future__ import annotations

import argparse
from pathlib import Path

from .root import open_root
from .histograms import Hist1D, Hist2D


def build_parser() -> argparse.ArgumentParser:
    """Crea il parser dei comandi inspect, plot e hist."""
    parser = argparse.ArgumentParser(prog="octoananas", description="Esplora e disegna file ROOT")
    command = parser.add_subparsers(dest="command", required=True)

    inspect = command.add_parser("inspect", help="Elenca gruppi TTree e oggetti nel file")
    inspect.add_argument("file", help="File ROOT da esplorare")
    inspect.add_argument("--branches", action="store_true", help="Mostra anche tutti i branch")

    draw = command.add_parser("plot", help="Istogramma o grafico con taglio ROOT-like")
    draw.add_argument("file")
    draw.add_argument("expression", help="x oppure y:x, come TTree::Draw")
    draw.add_argument("--group", type=int, help="Numero di entries del gruppo TTree")
    draw.add_argument("--cut", default="", help="Selezione booleana")
    draw.add_argument("--kind", choices=["auto", "hist", "scatter", "hist2d", "profile"], default="auto")
    draw.add_argument("--bins", type=int, default=100)
    draw.add_argument("--logx", action="store_true")
    draw.add_argument("--logy", action="store_true")
    draw.add_argument("--logz", action="store_true")
    draw.add_argument("--raw", action="store_true", help="Non applicare i filtri predefiniti")
    draw.add_argument("--title", help="Titolo della figura")
    draw.add_argument("--save", type=Path, help="Salva PNG/PDF/SVG")
    draw.add_argument("--show", action="store_true", help="Apri la finestra grafica")

    hist = command.add_parser("hist", help="Disegna un TH1, TH2 o TGraph già presente nel file")
    hist.add_argument("file")
    hist.add_argument("name", help="Nome dell'oggetto ROOT, anche in sottocartella")
    hist.add_argument("--mode", choices=["stairs", "line", "points"], default="stairs",
                      help="Modalità per TH1 (non si applica a TH2 o TGraph)")
    hist.add_argument("--logx", action="store_true")
    hist.add_argument("--logy", action="store_true")
    hist.add_argument("--logz", action="store_true")
    hist.add_argument("--title")
    hist.add_argument("--save", type=Path)
    hist.add_argument("--show", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Esegue un comando da terminale. Restituisce 0 in caso di successo."""
    args = build_parser().parse_args(argv)
    with open_root(args.file) as root:
        if args.command == "inspect":
            print(root.summary())
            print("\nOggetti:\n", root.objects().to_string(index=False))
            if args.branches:
                print("\nBranch:\n", root.branches().to_string(index=False))
            return 0
        if args.command == "plot":
            data = root.dataset(args.group, apply_defaults=not args.raw)
            kwargs = {"cut": args.cut, "kind": args.kind, "logx": args.logx,
                      "logy": args.logy, "title": args.title}
            if args.kind in ("hist", "auto") and ":" not in args.expression:
                kwargs["bins"] = args.bins
            elif args.kind == "hist2d":
                kwargs["bins"] = (args.bins, args.bins)
                kwargs["logz"] = args.logz
            elif args.kind == "profile":
                kwargs["bins"] = args.bins
            result = data.draw(args.expression, **kwargs)
        else:
            obj = root.object(args.name)
            kwargs = {"logx": args.logx, "logy": args.logy, "title": args.title}
            if isinstance(obj, Hist1D):
                result = obj.plot(mode=args.mode, **kwargs)
            elif isinstance(obj, Hist2D):
                result = obj.plot(logz=args.logz, **kwargs)
            else:
                result = obj.plot(**kwargs)
        try:
            if args.save:
                output = result.save(args.save)
                print(f"Figura salvata: {output}")
            if args.show or not args.save:
                result.show()
        finally:
            result.close()
        return 0
