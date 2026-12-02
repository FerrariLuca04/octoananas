"""Dataset per gruppi omogenei di TTree e viste filtrate senza copie preventive."""

from __future__ import annotations

from collections.abc import Callable
import re
import warnings

import numpy as np
import pandas as pd

from .cuts import CutFlow
from .expressions import evaluate, as_mask, referenced_branches
from . import plotting


class EventDataset:
    """Tabella unificata dei TTree con lo stesso numero di entries.

    L'origine viene letta solo al primo utilizzo di ``df``. I tagli automatici
    non rimuovono righe: sono maschere applicate alle viste. ``raw`` contiene
    sempre tutti gli eventi letti nel gruppo.
    """

    def __init__(self, *, loader: Callable[[], pd.DataFrame] | None = None,
                 frame: pd.DataFrame | None = None, entries: int | None = None,
                 root=None, default_cuts: dict[str, str] | None = None,
                 strict_default_cuts=False):
        if loader is None and frame is None:
            raise ValueError("Indicare frame o loader")
        self._loader = loader
        self._frame = frame
        self.root = root
        self.entries = entries if entries is not None else (len(frame) if frame is not None else None)
        self.default_cuts = dict(default_cuts or {})
        self.strict_default_cuts = bool(strict_default_cuts)
        self._cutflow: CutFlow | None = None

    @classmethod
    def from_dataframe(cls, frame: pd.DataFrame, *, default_cuts=None):
        """Costruisce un dataset da un DataFrame, senza richiedere uproot."""
        return cls(frame=frame, default_cuts=default_cuts)

    @property
    def df(self) -> pd.DataFrame:
        """DataFrame integrale (nessuna selezione applicata)."""
        if self._frame is None:
            self._frame = self._loader()
            self._loader = None
        return self._frame

    @property
    def raw(self) -> pd.DataFrame:
        """Alias esplicito di df: contiene tutti gli eventi, anche quelli esclusi."""
        return self.df

    @property
    def columns(self) -> list[str]:
        """Nomi dei branch disponibili nella tabella caricata."""
        return list(self.df.columns)

    @property
    def cutflow(self) -> CutFlow:
        """Tagli automatici e aggiunti manualmente, con conteggi progressivi."""
        if self._cutflow is None:
            cuts = CutFlow(self.df, "dataset")
            for name, expression in self.default_cuts.items():
                required = referenced_branches(expression)
                missing = required - set(self.df.columns)
                if missing:
                    if self.strict_default_cuts:
                        raise KeyError(f"Taglio predefinito '{name}': branch assenti {sorted(missing)}")
                    continue
                cuts.add(name, expression)
            self._cutflow = cuts
        return self._cutflow

    def add_cut(self, name: str, condition) -> "EventDataset":
        """Aggiunge o sostituisce un taglio nominato sul dataset."""
        self.cutflow.add(name, condition)
        return self

    def drop_cut(self, name: str) -> "EventDataset":
        """Rimuove un taglio nominato."""
        self.cutflow.drop(name)
        return self

    def view(self, *, include_defaults=True):
        """Vista su tutti gli eventi che passano i tagli attualmente attivi."""
        mask = self.cutflow.mask() if include_defaults else np.ones(len(self.df), bool)
        return EventView(self, mask)

    def select(self, condition, *, include_defaults=True):
        """Crea una vista selezionata con un'espressione o una maschera."""
        return self.view(include_defaults=include_defaults).select(condition)

    where = select

    @property
    def selected(self) -> pd.DataFrame:
        """DataFrame materializzato degli eventi che passano i tagli."""
        return self.view().data

    def eval(self, expression) -> np.ndarray:
        """Calcola un'espressione su tutti gli eventi del gruppo."""
        return evaluate(self.df, expression)

    def with_column(self, name: str, expression) -> "EventDataset":
        """Restituisce un nuovo dataset con una colonna derivata, senza mutare l'originale.

        expression: espressione ROOT-like, funzione(df)->array o array.
        """
        if name in self.df.columns:
            raise ValueError(f"La colonna '{name}' esiste già")
        values = expression(self.df) if callable(expression) else evaluate(self.df, expression)
        if len(values) != len(self.df):
            raise ValueError("La colonna deve avere una voce per evento")
        frame = self.df.copy()
        frame[name] = np.asarray(values)
        derived = EventDataset.from_dataframe(frame)
        derived.root = self.root
        for label, mask in self.cutflow._cuts.items():
            derived.add_cut(label, mask)
        return derived

    def draw(self, expression: str, **kwargs):
        """Grafico diretto, con tagli attivi e sintassi 'y:x' alla ROOT."""
        return self.view().draw(expression, **kwargs)

    def hist(self, expression: str, **kwargs):
        """Istogramma di un branch o di un'espressione."""
        return self.view().hist(expression, **kwargs)

    def scatter(self, x: str, y: str, **kwargs):
        """Grafico a dispersione di due variabili, anche da TTree differenti."""
        return self.view().scatter(x, y, **kwargs)

    def hist2d(self, x: str, y: str, **kwargs):
        """Istogramma 2D delle due variabili."""
        return self.view().hist2d(x, y, **kwargs)

    def profile(self, x: str, y: str, **kwargs):
        """Profilo binned delle due variabili."""
        return self.view().profile(x, y, **kwargs)

    def info(self) -> dict:
        """Informazioni su numero totale, selezionato e filtri attivi."""
        return {"entries": len(self.df), "selected": self.cutflow.n,
                "columns": len(self.df.columns), "cuts": self.cutflow.labels}

    def __len__(self):
        return len(self.df)

    def __repr__(self):
        return f"EventDataset(entries={self.entries}, loaded={self._frame is not None})"


class EventView:
    """Vista logica sugli eventi di un EventDataset, con maschera immutabile.

    La vista non copia le colonne. ``data`` materializza le righe selezionate.
    I grafici operano su vettori e conservano gli indici originali per i clic.
    """

    def __init__(self, source: EventDataset, mask):
        self.source = source
        self.mask = np.asarray(mask, bool).copy()
        if self.mask.shape != (len(source.df),):
            raise ValueError("Maschera con numero di eventi non valido")

    @property
    def data(self) -> pd.DataFrame:
        """DataFrame con sole righe selezionate (materializzato)."""
        return self.source.df.loc[self.mask]

    @property
    def count(self) -> int:
        """Numero di eventi selezionati."""
        return int(self.mask.sum())

    def select(self, condition) -> "EventView":
        """Aggiunge un taglio, combinandolo con AND alla vista corrente."""
        result = evaluate(self.source.df, condition)
        return EventView(self.source, self.mask & as_mask(result))

    where = select

    def eval(self, expression) -> np.ndarray:
        """Valuta l'espressione e restituisce i soli valori selezionati."""
        return evaluate(self.source.df, expression)[self.mask]

    def _values(self, expression, mask=None):
        active = self.mask if mask is None else mask
        return np.asarray(evaluate(self.source.df, expression))[active]

    def hist(self, expression: str, *, cut="", groups: dict[str, str] | None = None,
             bins=100, range=None, logx=False, logy=False, norm=False, density=False,
             xlabel=None, ylabel=None, title=None, color=None, alpha=None,
             linewidth=None, kind="step", xlim=None, ylim=None,
             grid=None, ax=None, figsize=None):
        """Istogramma 1D con selezioni e sovrapposizioni.

        ``cut`` agisce su tutte le serie. ``groups`` è un dizionario
        {nome_in_legenda: condizione}, applicato dopo il taglio comune.
        """
        selected = self.mask & as_mask(evaluate(self.source.df, cut))
        vals = evaluate(self.source.df, expression)
        masks = ({label: selected & as_mask(evaluate(self.source.df, c))
                  for label, c in groups.items()} if groups else {expression: selected})
        series = {name: np.asarray(vals[mask], float) for name, mask in masks.items()}
        return plotting.histogram(series, bins=bins, range=range, logx=logx, logy=logy,
                                  norm=norm, density=density, xlabel=xlabel or expression,
                                  ylabel=ylabel, title=title, color=color, alpha=alpha,
                                  linewidth=linewidth, kind=kind, xlim=xlim, ylim=ylim,
                                  grid=grid, ax=ax, figsize=figsize)

    def scatter(self, x: str, y: str, *, cut="", groups: dict[str, str] | None = None,
                show_rest=False, click=True, click_fields=None, click_formatter=None,
                xlabel=None, ylabel=None, title=None, logx=False, logy=False,
                xlim=None, ylim=None, color=None, s=None, alpha=None,
                grid=None, ax=None, figsize=None,
                color_by_density=False, density_bins=60, density_log=True,
                cmap=None):
        """Scatter di due branch/espressioni con identificazione degli eventi al clic.

        ``click_fields`` è una lista di colonne o {colonna: etichetta}.
        ``click_formatter`` può essere una funzione (riga)->testo.
        I campi predefiniti sono timestamp.timestamp e timestamp.timefromstartrun.
        """
        df = self.source.df
        all_x = np.asarray(evaluate(df, x), float)
        all_y = np.asarray(evaluate(df, y), float)
        common = self.mask & as_mask(evaluate(df, cut))
        masks = ({label: common & as_mask(evaluate(df, cond))
                  for label, cond in groups.items()} if groups else {"selezionati": common})
        series = {name: (all_x[mask], all_y[mask], np.flatnonzero(mask))
                  for name, mask in masks.items()}
        rest = None
        if show_rest:
            union = np.zeros(len(df), bool)
            for mask in masks.values():
                union |= mask
            other = ~union
            rest = (all_x[other], all_y[other], np.flatnonzero(other))
        return plotting.scatter(series, df=df, click=click,
                                click_fields=click_fields, click_formatter=click_formatter,
                                show_rest=rest, xlabel=xlabel or x, ylabel=ylabel or y,
                                title=title, logx=logx, logy=logy, xlim=xlim, ylim=ylim,
                                color=color, cmap=cmap, s=s, alpha=alpha, grid=grid,
                                ax=ax, figsize=figsize, color_by_density=color_by_density,
                                density_bins=density_bins, density_log=density_log)

    def hist2d(self, x: str, y: str, *, cut="", bins=(100, 100), range=None,
               logx=False, logy=False, logz=True, cmap=None, xlabel=None,
               ylabel=None, title=None, xlim=None, ylim=None,
               ax=None, figsize=None):
        """Istogramma 2D di espressioni dopo tutti i tagli."""
        m = self.mask & as_mask(evaluate(self.source.df, cut))
        xx = evaluate(self.source.df, x)[m]
        yy = evaluate(self.source.df, y)[m]
        return plotting.histogram2d(xx, yy, bins=bins, range=range, logx=logx,
                                    logy=logy, logz=logz, cmap=cmap,
                                    xlabel=xlabel or x, ylabel=ylabel or y, title=title,
                                    xlim=xlim, ylim=ylim, ax=ax, figsize=figsize)

    def profile(self, x: str, y: str, *, cut="", bins=30, range=None,
                stat="median", min_events=5, xlabel=None, ylabel=None,
                title=None, logx=False, logy=False, color=None,
                ax=None, figsize=None):
        """Profilo della media o della mediana di y al variare di x."""
        m = self.mask & as_mask(evaluate(self.source.df, cut))
        xx, yy = evaluate(self.source.df, x)[m], evaluate(self.source.df, y)[m]
        return plotting.profile(xx, yy, bins=bins, range=range, stat=stat,
                                min_events=min_events, xlabel=xlabel or x,
                                ylabel=ylabel or y, title=title, logx=logx,
                                logy=logy, color=color, ax=ax, figsize=figsize)

    def draw(self, expression: str, *, y: str | None = None, cut="", groups=None,
             kind="auto", **kwargs):
        """Disegna 'x' o 'y:x', come ROOT TTree::Draw.

        - una variabile: istogramma 1D;
        - due variabili: scatter (default), hist2d o profile.
        - ``kind``: auto, hist, scatter, hist2d, profile.
        """
        if y is None and isinstance(expression, str):
            parts = re.split(r"(?<!:):(?!:)", expression, maxsplit=1)
            if len(parts) == 2:
                y, expression = parts[0].strip(), parts[1].strip()
        if y is None:
            if kind not in ("auto", "hist"):
                raise ValueError("Un grafico 1D richiede kind='hist' o 'auto'")
            return self.hist(expression, cut=cut, groups=groups, **kwargs)
        if kind in ("auto", "scatter"):
            return self.scatter(expression, y, cut=cut, groups=groups, **kwargs)
        if kind == "hist2d":
            if groups:
                raise ValueError("hist2d non supporta gruppi: effettuare un plot per selezione")
            return self.hist2d(expression, y, cut=cut, **kwargs)
        if kind == "profile":
            if groups:
                raise ValueError("profile non supporta gruppi: effettuare un plot per selezione")
            return self.profile(expression, y, cut=cut, **kwargs)
        raise ValueError(f"Tipo di grafico non riconosciuto: {kind}")

    def __len__(self):
        return self.count

    def __repr__(self):
        return f"EventView(selected={self.count}, total={len(self.source)})"
