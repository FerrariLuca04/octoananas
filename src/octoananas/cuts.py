"""Tagli nominati, rapporti CutFlow e maschere di qualità."""

from __future__ import annotations

from collections import OrderedDict

import numpy as np
import pandas as pd
from .expressions import as_mask, evaluate


class CutFlow:
    """Sequenza ordinata di tagli su un DataFrame.

    ``add`` con un nome già presente sostituisce il taglio senza spostarlo.
    ``mask(exclude=['chi2'])`` facilita gli studi N-1. La tabella registra
    gli eventi sopravvissuti a ogni passaggio.
    """

    def __init__(self, df: pd.DataFrame, name: str = "selezione"):
        self.df = df
        self.name = name
        self._cuts: dict[str, np.ndarray] = OrderedDict()

    def add(self, name: str, condition) -> "CutFlow":
        """Aggiunge/sostituisce un taglio: stringa, Series o array booleano."""
        if isinstance(condition, str):
            raw = evaluate(self.df, condition)
        elif isinstance(condition, pd.Series):
            raw = condition.reindex(self.df.index, fill_value=False).to_numpy()
        else:
            raw = np.asarray(condition)
        mask = as_mask(raw)
        if mask.shape != (len(self.df),):
            raise ValueError(f"Taglio '{name}' con forma {mask.shape}, attesa ({len(self.df)},)")
        self._cuts[name] = mask.copy()
        return self

    def drop(self, name: str) -> None:
        """Elimina un taglio nominato."""
        self._cuts.pop(name, None)

    @property
    def labels(self) -> list[str]:
        """Etichette dei tagli nell'ordine di applicazione."""
        return list(self._cuts)

    def mask(self, *, until: str | None = None, exclude=(), before: str | None = None) -> np.ndarray:
        """Maschera AND cumulativa; ``before`` esclude il taglio indicato e i successivi."""
        if until is not None and until not in self._cuts:
            raise KeyError(until)
        if before is not None and before not in self._cuts:
            raise KeyError(before)
        mask = np.ones(len(self.df), bool)
        for name, current in self._cuts.items():
            if name == before:
                break
            if name not in exclude:
                mask &= current
            if name == until:
                break
        return mask

    @property
    def df_sel(self) -> pd.DataFrame:
        """Eventi che passano tutti i tagli."""
        return self.df.loc[self.mask()]

    @property
    def n(self) -> int:
        """Numero di eventi selezionati."""
        return int(self.mask().sum())

    def table(self) -> pd.DataFrame:
        """Tabella taglio/eventi/% rispetto al precedente/% iniziale."""
        rows = [{"taglio": "inizio", "eventi": len(self.df), "% precedente": 100.0,
                 "% iniziale": 100.0}]
        active = np.ones(len(self.df), bool)
        for name, condition in self._cuts.items():
            prev = int(active.sum())
            active &= condition
            after = int(active.sum())
            rows.append({"taglio": name, "eventi": after,
                         "% precedente": 100 * after / prev if prev else np.nan,
                         "% iniziale": 100 * after / len(self.df) if len(self.df) else np.nan})
        return pd.DataFrame(rows)


def quality_mask(df: pd.DataFrame, *, adc_min=None, adc_max=None, tol=1e-3) -> np.ndarray:
    """Taglio opzionale su RMS non nullo e saturazione ADC.

    I limiti ADC non vengono assunti: vanno passati esplicitamente.
    I campi assenti vengono ignorati.
    """
    valid = np.ones(len(df), bool)
    if "baseline.RMS" in df:
        valid &= np.isfinite(df["baseline.RMS"].to_numpy(float)) & (df["baseline.RMS"] > 0)
    if adc_min is not None and "maxminusbaseline.minvalue" in df:
        valid &= df["maxminusbaseline.minvalue"].to_numpy(float) > adc_min + tol
    if adc_max is not None and "maxminusbaseline.maxvalue" in df:
        valid &= df["maxminusbaseline.maxvalue"].to_numpy(float) < adc_max - tol
    return valid


def outside_intervals(t, intervals) -> np.ndarray:
    """True per tempi esterni agli intervalli inclusivi [(inizio, fine), ...]."""
    times = np.asarray(t, float)
    valid = np.ones(len(times), bool)
    for lo, hi in intervals or []:
        if hi < lo:
            raise ValueError("L'estremo finale precede quello iniziale")
        valid &= ~((times >= lo) & (times <= hi))
    return valid


def live_time(run_seconds: float, intervals) -> float:
    """Durata utile: intervalli esclusi sovrapposti contati una sola volta."""
    if run_seconds < 0:
        raise ValueError("La durata non può essere negativa")
    merged = sorted((max(0, float(a)), min(float(b), run_seconds)) for a, b in (intervals or [])
                    if a < b and b > 0 and a < run_seconds)
    removed = 0.0
    end = 0.0
    for lo, hi in merged:
        if hi > end:
            removed += hi - max(lo, end)
            end = hi
    return max(0.0, run_seconds - removed)


def suggest_bad_intervals(t, bad, *, pad=120.0, gap=600.0) -> list[tuple[float, float]]:
    """Raggruppa eventi cattivi vicini nel tempo ed espande gli intervalli."""
    t = np.asarray(t, float)
    bad = np.asarray(bad, bool)
    if len(t) != len(bad):
        raise ValueError("Tempo e maschera devono avere la stessa lunghezza")
    times = np.sort(t[bad & np.isfinite(t)])
    if len(times) == 0:
        return []
    groups, start, prev = [], float(times[0]), float(times[0])
    for x in times[1:]:
        if x - prev > gap:
            groups.append((max(0.0, start - pad), prev + pad))
            start = x
        prev = x
    groups.append((max(0.0, start - pad), prev + pad))
    return groups
