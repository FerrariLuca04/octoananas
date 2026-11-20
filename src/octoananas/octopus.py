"""Utilità pratiche per i nomi dei file e le selezioni Octopus."""

from __future__ import annotations

from pathlib import Path
import math


def find_processed(data_dir, run: str, channel: int, prefix: str | None = None) -> Path:
    """Trova un file ``Processed_<prefix>_<run>_<channel>.root``.

    Parameters
    ----------
    data_dir : str o Path
        Directory contenente i file Processed.
    run : str
        Identificativo della run, compresi gli zeri iniziali se presenti.
    channel : int
        Numero del canale.
    prefix : str, opzionale
        Prefisso temporale; se assente deve esistere un unico file compatibile.

    Returns
    -------
    Path
        Percorso al file trovato. Nessun file viene modificato.
    """
    directory = Path(data_dir).expanduser()
    if prefix is not None:
        path = directory / f"Processed_{prefix}_{run}_{channel}.root"
        if not path.is_file():
            raise FileNotFoundError(f"File non trovato: {path}")
        return path
    matches = sorted(directory.glob(f"Processed_*_{run}_{channel}.root"))
    if not matches:
        raise FileNotFoundError(f"Nessun file Processed per run {run}, canale {channel} in {directory}")
    if len(matches) > 1:
        raise ValueError("Sono presenti più file compatibili. Specificare prefix:\n" +
                         "\n".join(str(p) for p in matches))
    return matches[0]


def toml_select_inside(tree: str, variable: str, lo: float, hi: float,
                       digits: int = 4) -> str:
    """Restituisce il testo di una selezione SelectInside per modules.toml.

    La funzione genera soltanto una stringa; non apre né modifica il file TOML.

    Parameters
    ----------
    tree : str
        Nome del modulo/TTree Octopus.
    variable : str
        Nome del ramo nel modulo.
    lo, hi : float
        Estremi della finestra di selezione, con lo <= hi.
    digits : int
        Cifre significative da usare per gli estremi.
    """
    if not tree or not variable or any('"' in x or '\n' in x for x in (tree, variable)):
        raise ValueError("I nomi di tree e variable devono essere non vuoti e senza virgolette")
    if not (math.isfinite(lo) and math.isfinite(hi)) or lo > hi:
        raise ValueError("Gli estremi devono essere finiti e ordinati")
    if digits < 1:
        raise ValueError("digits deve essere almeno 1")
    return f'["module","{tree}","{variable}",[{lo:.{digits}g}],[{hi:.{digits}g}]]'
