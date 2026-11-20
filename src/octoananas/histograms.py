"""Contenitori e disegno degli istogrammi e dei grafici salvati in ROOT."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm, Normalize
from .plotting import PlotResult, STYLE, _axes, _get_ax


@dataclass
class Hist1D:
    """Istogramma TH1 con contenuti, bordi e varianze opzionali."""

    name: str
    values: np.ndarray
    edges: np.ndarray
    variances: np.ndarray | None = None

    @property
    def centers(self) -> np.ndarray:
        """Centri dei bin."""
        return 0.5 * (self.edges[1:] + self.edges[:-1])

    @property
    def widths(self) -> np.ndarray:
        """Larghezze dei bin."""
        return np.diff(self.edges)

    @property
    def errors(self) -> np.ndarray:
        """Errori dalla Sumw2, altrimenti sqrt(max(values,0))."""
        return np.sqrt(np.maximum(self.variances if self.variances is not None else self.values, 0))

    def plot(self, *, mode="stairs", logx=False, logy=False, color=None,
             xlabel=None, ylabel=None, title=None, xlim=None, ylim=None,
             label=None, linewidth=None, marker=None, grid=None, ax=None,
             figsize=None, errors=False) -> PlotResult:
        """Disegna TH1 come linea, gradini o punti con errori.

        ``mode``: 'stairs', 'line' o 'points'. Per sovrapporre più TH1 usare
        lo stesso ``ax``. Le opzioni ``logx`` e ``logy`` impostano gli assi.
        """
        fig, ax = _get_ax(ax, figsize)
        c = color or STYLE["colors"][0]
        if mode == "stairs":
            artist = ax.stairs(self.values, self.edges, color=c, label=label,
                               linewidth=linewidth or STYLE["linewidth"])
        elif mode == "line":
            (artist,) = ax.plot(self.centers, self.values, color=c, label=label,
                                lw=linewidth or STYLE["linewidth"], marker=marker)
        elif mode == "points":
            artist = ax.errorbar(self.centers, self.values, yerr=self.errors if errors else None,
                                 fmt=marker or "o", ms=4, color=c, label=label)
        else:
            raise ValueError("mode deve essere stairs, line oppure points")
        _axes(ax, xlabel=xlabel or "x", ylabel=ylabel or "contenuto", title=title or self.name,
              xscale="log" if logx else "linear", yscale="log" if logy else "linear",
              xlim=xlim, ylim=ylim, grid=grid, legend=bool(label))
        fig.tight_layout()
        return PlotResult(fig, ax, self.values, self.edges, artist)


@dataclass
class Hist2D:
    """Istogramma TH2 con matrice di valori di forma (n_x, n_y)."""

    name: str
    values: np.ndarray
    xedges: np.ndarray
    yedges: np.ndarray
    variances: np.ndarray | None = None

    def plot(self, *, logx=False, logy=False, logz=True, cmap="viridis",
             xlabel=None, ylabel=None, title=None, xlim=None, ylim=None,
             vmin=None, vmax=None, ax=None, figsize=None) -> PlotResult:
        """Disegna TH2 con pcolormesh e barra colori; supporta z logaritmico."""
        fig, ax = _get_ax(ax, figsize)
        positive = self.values[self.values > 0]
        default_max = float(positive.max()) if len(positive) else 1.0
        norm = (LogNorm(vmin=vmin or (float(positive.min()) if len(positive) else 1),
                        vmax=vmax or default_max) if logz and len(positive)
                else Normalize(vmin=vmin, vmax=vmax))
        z = np.ma.masked_less_equal(self.values.T, 0) if logz else self.values.T
        artist = ax.pcolormesh(self.xedges, self.yedges, z, shading="auto", cmap=cmap, norm=norm)
        fig.colorbar(artist, ax=ax, label="contenuto del bin")
        _axes(ax, xlabel=xlabel or "x", ylabel=ylabel or "y", title=title or self.name,
              xscale="log" if logx else "linear", yscale="log" if logy else "linear",
              xlim=xlim, ylim=ylim, grid=False)
        fig.tight_layout()
        return PlotResult(fig, ax, self.values, (self.xedges, self.yedges), artist)


@dataclass
class RootGraph:
    """Coppie di array x/y estratte da un TGraph."""

    name: str
    x: np.ndarray
    y: np.ndarray

    def plot(self, *, logx=False, logy=False, color=None, marker=None,
             xlabel=None, ylabel=None, title=None, label=None, ax=None,
             figsize=None, linewidth=None) -> PlotResult:
        """Disegna il TGraph mantenendo gli array originali."""
        fig, ax = _get_ax(ax, figsize)
        (artist,) = ax.plot(self.x, self.y, color=color or STYLE["colors"][0],
                            marker=marker, lw=linewidth or STYLE["linewidth"], label=label)
        _axes(ax, xlabel=xlabel or "x", ylabel=ylabel or "y", title=title or self.name,
              xscale="log" if logx else "linear", yscale="log" if logy else "linear",
              legend=bool(label))
        fig.tight_layout()
        return PlotResult(fig, ax, artist=artist)
