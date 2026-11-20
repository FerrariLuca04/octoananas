"""Accesso ai file ROOT senza dipendenze da CERN ROOT.

La scoperta degli oggetti è separata dal caricamento degli eventi. I TTree
vengono raggruppati esclusivamente all'interno dello stesso file e solo in
base al numero di entries, come garantito dal formato di uscita Octopus.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import warnings

import numpy as np
import pandas as pd

from .config import Settings, get_settings
from .histograms import Hist1D, Hist2D, RootGraph


def _require_uproot():
    try:
        import uproot
    except ImportError as exc:
        raise ImportError("Serve uproot: installare il pacchetto con 'pip install -e .' ") from exc
    return uproot


def _class_type(classname: str) -> str:
    if classname in ("TTree", "TNtuple") or classname.startswith("ROOT::RNTuple"):
        return "tree" if classname in ("TTree", "TNtuple") else "other"
    if classname.startswith("TH3"):
        return "other"
    if classname.startswith(("TH2", "TProfile2D")):
        return "hist2d"
    if classname.startswith(("TH1", "TProfile")):
        return "hist1d"
    if classname.startswith("TGraph"):
        return "graph"
    if classname.startswith("TDirectory"):
        return "directory"
    return "other"


class RootFile:
    """File ROOT aperto, con gruppi di TTree e oggetti istogramma.

    Parameters
    ----------
    path:
        Percorso al file ROOT.
    settings:
        Impostazioni locali opzionali; se assenti usa una copia di quelle globali.

    Notes
    -----
    ``file.datasets`` è un dizionario {numero_entries: EventDataset}. I TTree
    con lo stesso numero di entries sono allineati per posizione. Il programma
    non prova a unire file differenti né ad allineare alberi di lunghezze diverse.
    """

    def __init__(self, path: str | Path, *, settings: Settings | None = None):
        self.path = Path(path).expanduser().resolve()
        if not self.path.is_file():
            raise FileNotFoundError(self.path)
        self.settings = get_settings() if settings is None else settings
        self._file = _require_uproot().open(str(self.path))
        self._classes = dict(self._file.classnames(recursive=True, cycle=False))
        self._trees = {}
        for name, classname in self._classes.items():
            if _class_type(classname) == "tree":
                self._trees[name] = int(self._file[name].num_entries)
        groups = defaultdict(list)
        for name, entries in self._trees.items():
            groups[entries].append(name)
        self.groups: dict[int, list[str]] = dict(sorted(groups.items(), reverse=True))
        self._datasets = {}
        self._closed = False

    @property
    def datasets(self) -> dict[int, "EventDataset"]:
        """Dataset lazy, uno per ciascun numero di entries presente nel file."""
        return {n: self.dataset(n) for n in self.groups}

    def trees(self) -> pd.DataFrame:
        """Tabella con nome del TTree, numero di entries e gruppo corrispondente."""
        return pd.DataFrame(
            [(name, count, f"entries_{count}") for name, count in self._trees.items()],
            columns=["tree", "entries", "group"]
        ).sort_values(["entries", "tree"], ascending=[False, True]).reset_index(drop=True)

    def objects(self, *, kind: str | None = None) -> pd.DataFrame:
        """Inventario degli oggetti del file e delle sottodirectory.

        ``kind`` può essere: tree, hist1d, hist2d, graph, directory, other.
        """
        rows = []
        for name, classname in self._classes.items():
            typ = _class_type(classname)
            if kind is None or kind == typ:
                rows.append((name, classname, typ, self._trees.get(name)))
        return pd.DataFrame(rows, columns=["name", "class", "kind", "entries"])

    def branches(self, *, entries: int | None = None, tree: str | None = None) -> pd.DataFrame:
        """Elenca i branch (senza leggere gli eventi).

        ``entries`` limita l'elenco a un gruppo. ``tree`` seleziona un TTree.
        Le colonne ``name`` seguono la convenzione albero.ramo.
        """
        tree_names = ([tree] if tree is not None else
                      self.groups.get(entries, []) if entries is not None else list(self._trees))
        rows = []
        for name in tree_names:
            if name not in self._trees:
                raise KeyError(f"TTree sconosciuto: {name}")
            t = self._file[name]
            for key in t.keys():
                branch = t[key]
                rows.append((f"{name.replace('/', '.')}.{key}", name, str(key),
                             str(getattr(branch, "typename", "")), self._trees[name]))
        return pd.DataFrame(rows, columns=["name", "tree", "branch", "type", "entries"])

    def dataset(self, entries: int | None = None, *, columns: list[str] | None = None,
                apply_defaults: bool = True, default_cuts: dict[str, str] | None = None):
        """Restituisce un EventDataset per un gruppo di TTree.

        Senza ``entries``, usa il gruppo con ``module`` (se presente); altrimenti
        il gruppo con più entries. ``columns`` consente la lettura selettiva per
        file grandi; comprende sempre ``file.entry``. ``apply_defaults=False``
        disattiva i tagli automatici senza alterare i dati originali.
        """
        from .dataset import EventDataset
        if not self.groups:
            raise ValueError("Il file non contiene TTree supportati")
        if entries is None:
            module_candidates = [n for n, names in self.groups.items()
                                 if "module" in names or any(x.endswith("/module") for x in names)]
            entries = module_candidates[0] if module_candidates else max(self.groups)
        entries = int(entries)
        if entries not in self.groups:
            raise KeyError(f"Gruppo entries={entries} non presente. Disponibili: {list(self.groups)}")
        if columns is None and apply_defaults and default_cuts is None:
            if entries in self._datasets:
                return self._datasets[entries]
        selected = list(columns) if columns is not None else None
        if selected is not None:
            # I tagli predefiniti rimangono attivi anche in lettura selettiva, se i
            # branch necessari sono stati esplicitamente richiesti.
            selected = [c for c in dict.fromkeys(selected) if c != "file.entry"]
        data = EventDataset(
            loader=lambda: self._load_group(entries, selected), entries=entries,
            root=self, default_cuts=(default_cuts if default_cuts is not None
                                     else self.settings.default_cuts) if apply_defaults else {},
            strict_default_cuts=self.settings.strict_default_cuts,
        )
        if columns is None and apply_defaults and default_cuts is None:
            self._datasets[entries] = data
        return data

    def _load_group(self, entries: int, columns: list[str] | None):
        if self._closed:
            raise RuntimeError("File ROOT già chiuso")
        available = set(self.branches(entries=entries)["name"])
        if columns is not None:
            missing = set(columns) - available
            if missing:
                raise KeyError(f"Branch non presenti nel gruppo {entries}: {sorted(missing)}")
        result = {"file.entry": np.arange(entries, dtype=np.int64)}
        for tree_name in self.groups[entries]:
            tree = self._file[tree_name]
            for branch_name in tree.keys():
                name = f"{tree_name.replace('/', '.')}.{branch_name}"
                if columns is not None and name not in columns:
                    continue
                try:
                    arr = np.asarray(tree[branch_name].array(library="np"))
                except Exception as exc:
                    if self.settings.skip_non_scalar:
                        warnings.warn(f"Branch non caricato: {name} ({exc})", RuntimeWarning, stacklevel=2)
                        continue
                    raise
                if arr.ndim != 1 or (arr.dtype == object and self.settings.skip_non_scalar):
                    if self.settings.skip_non_scalar:
                        continue
                    raise ValueError(f"Branch vettoriale non supportato: {name}")
                if len(arr) != entries:
                    raise ValueError(f"Lunghezza inattesa del branch {name}")
                result[name] = arr
        frame = pd.DataFrame(result)
        frame.attrs["source_file"] = str(self.path)
        frame.attrs["entries_group"] = entries
        return frame

    def object(self, name: str):
        """Legge un TH1, TH2 o TGraph per nome (anche percorso completo).

        I nomi parziali univoci sono accettati. I nomi ambigui sollevano un errore.
        I tipi non riconosciuti generano NotImplementedError.
        """
        known = [n for n in self._classes if _class_type(self._classes[n]) in ("hist1d", "hist2d", "graph")]
        if name not in self._classes:
            matches = [n for n in known if n.rsplit("/", 1)[-1] == name or n.endswith(name)]
            if len(matches) > 1:
                raise ValueError(f"Nome ambiguo '{name}': {matches}")
            if not matches:
                raise KeyError(f"Oggetto '{name}' non trovato. Consultare file.objects().")
            name = matches[0]
        kind = _class_type(self._classes[name])
        obj = self._file[name]
        if kind == "hist1d":
            values, edges = obj.to_numpy(flow=False)
            variance = obj.variances(flow=False) if hasattr(obj, "variances") else None
            return Hist1D(name, np.asarray(values), np.asarray(edges),
                          None if variance is None else np.asarray(variance))
        if kind == "hist2d":
            values, ex, ey = obj.to_numpy(flow=False)
            variance = obj.variances(flow=False) if hasattr(obj, "variances") else None
            return Hist2D(name, np.asarray(values), np.asarray(ex), np.asarray(ey),
                          None if variance is None else np.asarray(variance))
        if kind == "graph":
            try:
                n = int(obj.member("fNpoints"))
                x = np.asarray(obj.member("fX"))[:n].copy()
                y = np.asarray(obj.member("fY"))[:n].copy()
            except Exception as exc:
                raise ValueError(f"TGraph non leggibile: {name}: {exc}") from exc
            return RootGraph(name, x, y)
        raise NotImplementedError(f"Oggetto {name} di tipo {self._classes[name]} non supportato")

    def hist(self, name: str) -> Hist1D | Hist2D:
        """Legge un istogramma TH1 o TH2; per TGraph usare ``object`` o ``graph``."""
        result = self.object(name)
        if not isinstance(result, (Hist1D, Hist2D)):
            raise TypeError(f"{name} non è un istogramma TH1/TH2")
        return result

    def graph(self, name: str) -> RootGraph:
        """Legge un TGraph salvato nel file."""
        result = self.object(name)
        if not isinstance(result, RootGraph):
            raise TypeError(f"{name} non è un TGraph")
        return result

    def metadata(self) -> dict:
        """Estrae TNamed/TParameter dalle cartelle metadata, senza modificarle.

        I metadati non interpretati restano accessibili tramite gli oggetti uproot.
        """
        meta = {}
        for directory_name, class_name in self._classes.items():
            if not directory_name.endswith("_metadata") or _class_type(class_name) != "directory":
                continue
            directory = self._file[directory_name]
            values = {}
            for key, typ in directory.classnames(recursive=False, cycle=False).items():
                try:
                    obj = directory[key]
                    if typ == "TNamed":
                        values[key] = str(obj.member("fTitle"))
                    elif typ.startswith("TParameter"):
                        values[key] = obj.member("fVal")
                except Exception:
                    continue
            meta[directory_name] = values
        return meta

    def draw(self, expression: str, *, entries: int | None = None, **kwargs):
        """Disegna un'espressione sul gruppo principale o su quello selezionato."""
        return self.dataset(entries).draw(expression, **kwargs)

    def select(self, cut: str, *, entries: int | None = None):
        """Seleziona eventi nel gruppo scelto."""
        return self.dataset(entries).select(cut)

    def summary(self) -> str:
        """Riepilogo testuale di alberi, gruppi e tipi di oggetto."""
        counts = self.objects()["kind"].value_counts().to_dict()
        rows = [f"File: {self.path.name}", f"Dimensione: {self.path.stat().st_size / 1024**2:.1f} MiB"]
        for n, names in self.groups.items():
            rows.append(f"Gruppo {n} entries: {', '.join(names)}")
        rows.append("Oggetti: " + ", ".join(f"{k}={v}" for k, v in counts.items()))
        return "\n".join(rows)

    def close(self) -> None:
        """Chiude il file ROOT. I dataset già caricati restano utilizzabili."""
        if not self._closed:
            self._file.file.close()
            self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()

    def __repr__(self):
        return f"RootFile({str(self.path)!r}, groups={list(self.groups)})"


def open_root(path: str | Path, *, settings: Settings | None = None) -> RootFile:
    """Apre un file ROOT; alias pubblico ``octoananas.open``."""
    return RootFile(path, settings=settings)
