"""Grafici Matplotlib per eventi e oggetti ROOT.

Le figure non chiamano automaticamente plt.show(): l'applicazione controlla
la finestra grafica e può salvarla senza un backend interattivo.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm, Normalize
import numpy as np
import pandas as pd


STYLE = {
    "figsize": (9.0, 5.5), "font_size": 11, "grid": True,
    "colors": ("#2878b8", "#df693a", "#329c77", "#b08a29", "#8e64af"),
    "discarded_color": "#b9bbc0", "linewidth": 1.5,
    "scatter_size": 8, "alpha": 0.75, "cmap": "viridis",
}


def set_style(**kwargs) -> dict:
    """Aggiorna lo stile per i grafici creati successivamente.

    Parametri: ``figsize``, ``font_size``, ``grid``, ``colors``, ``discarded_color``,
    ``linewidth``, ``scatter_size``, ``alpha``, ``cmap``.
    """
    unknown = set(kwargs) - STYLE.keys()
    if unknown:
        raise ValueError(f"Impostazioni sconosciute: {sorted(unknown)}")
    STYLE.update(kwargs)
    return STYLE.copy()


@dataclass
class PlotResult:
    """Contenitore del grafico; espone figura, assi e dati numerici.

    Attributes
    ----------
    fig, ax: oggetti Matplotlib modificabili direttamente.
    counts, edges: array per istogrammi 1D (se disponibili).
    artist: artista principale (linea, PathCollection, QuadMesh).
    """

    fig: object
    ax: object
    counts: np.ndarray | dict | None = None
    edges: np.ndarray | tuple | None = None
    artist: object | None = None
    _callbacks: list = field(default_factory=list, repr=False)

    def save(self, path: str | Path, *, dpi: int = 200, **kwargs) -> Path:
        """Salva il grafico (PNG, PDF, SVG, ecc.) e restituisce il percorso."""
        path = Path(path).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        self.fig.savefig(path, dpi=dpi, bbox_inches="tight", **kwargs)
        return path

    def show(self, *, block: bool | None = None) -> None:
        """Apre la finestra Matplotlib nel backend grafico attivo."""
        plt.show(block=block)

    def close(self) -> None:
        """Chiude la figura e libera le risorse grafiche."""
        plt.close(self.fig)


def _get_ax(ax=None, figsize=None):
    if ax is not None:
        return ax.figure, ax
    return plt.subplots(figsize=figsize or STYLE["figsize"])


def _axes(ax, *, xlabel=None, ylabel=None, title=None, xscale="linear", yscale="linear",
          xlim=None, ylim=None, grid=None, legend=False):
    ax.set_xscale("log" if xscale is True else (xscale or "linear"))
    ax.set_yscale("log" if yscale is True else (yscale or "linear"))
    if xlim is not None:
        ax.set_xlim(*xlim)
    if ylim is not None:
        ax.set_ylim(*ylim)
    if xlabel is not None:
        ax.set_xlabel(xlabel)
    if ylabel is not None:
        ax.set_ylabel(ylabel)
    if title is not None:
        ax.set_title(title)
    do_grid = STYLE["grid"] if grid is None else grid
    ax.grid(do_grid)
    if do_grid:
        ax.grid(alpha=0.25)
    font = STYLE["font_size"]
    ax.xaxis.label.set_fontsize(font)
    ax.yaxis.label.set_fontsize(font)
    ax.title.set_fontsize(font + 1)
    ax.tick_params(labelsize=font - 1)
    if legend:
        ax.legend(fontsize=font - 1)


def _finite(*arrays):
    arrs = [np.asarray(a, dtype=float) for a in arrays]
    if not arrs:
        raise ValueError("Nessun array da disegnare")
    same = {len(a) for a in arrs}
    if len(same) != 1:
        raise ValueError("Gli array hanno lunghezze diverse")
    good = np.logical_and.reduce([np.isfinite(a) for a in arrs])
    return [a[good] for a in arrs], good


def _shared_edges(arrays, bins, value_range=None, log_bins=False):
    if np.ndim(bins) != 0:
        edges = np.asarray(bins, dtype=float)
        if edges.ndim != 1 or len(edges) < 2 or not np.all(np.diff(edges) > 0):
            raise ValueError("I bordi dei bin devono essere crescenti")
        return edges
    data = np.concatenate([np.asarray(a, dtype=float) for a in arrays]) if arrays else np.array([])
    data = data[np.isfinite(data)]
    if log_bins:
        data = data[data > 0]
    if value_range is None:
        if len(data) == 0:
            value_range = (1, 10) if log_bins else (0, 1)
        else:
            lo, hi = float(data.min()), float(data.max())
            if hi == lo:
                hi = lo * 1.01 if log_bins else lo + 0.5
                lo = lo * 0.99 if log_bins else lo - 0.5
            value_range = (lo, hi)
    lo, hi = value_range
    if lo is None or hi is None:
        raise ValueError("I limiti dei bin devono essere numeri")
    if not np.isfinite([lo, hi]).all() or hi <= lo or (log_bins and lo <= 0):
        raise ValueError("Intervallo non valido per i bin")
    n = 100 if bins is None else int(bins)
    if n < 1:
        raise ValueError("Il numero di bin deve essere positivo")
    return np.geomspace(lo, hi, n + 1) if log_bins else np.linspace(lo, hi, n + 1)


def histogram(series: dict[str, np.ndarray], *, bins=100, range=None, logx=False,
              logy=False, norm=False, density=False, xlabel=None, ylabel=None, title=None,
              color=None, alpha=None, linewidth=None, kind="step", xlim=None, ylim=None,
              grid=None, ax=None, figsize=None) -> PlotResult:
    """Istogrammi 1D con bin comuni e curve sovrapposte.

    ``norm=True`` divide per gli eventi finiti selezionati; la somma dei bin
    può essere inferiore a uno se ``range`` esclude degli eventi.
    ``density=True`` produce una densità di probabilità (integrale=1).
    Le due normalizzazioni sono mutuamente esclusive. ``kind`` può essere
    'step', 'filled' o 'bar'. ``logx=True`` usa bin logaritmici.
    """
    if norm and density:
        raise ValueError("norm e density non possono essere entrambi True")
    if not series:
        raise ValueError("Nessuna serie selezionata")
    values = {name: np.asarray(x, float) for name, x in series.items()}
    edges = _shared_edges(list(values.values()), bins, range, bool(logx))
    fig, ax = _get_ax(ax, figsize)
    colors = STYLE["colors"]
    all_counts = {}
    artists = []
    for k, (name, arr) in enumerate(values.items()):
        arr = arr[np.isfinite(arr)]
        count, _ = np.histogram(arr, bins=edges, density=density and len(arr) > 0)
        count = count.astype(float)
        if norm and len(arr):
            count /= len(arr)
        c = (color or colors[k % len(colors)]) if len(values) == 1 else colors[k % len(colors)]
        if kind == "step":
            artist = ax.stairs(count, edges, color=c, linewidth=linewidth or STYLE["linewidth"],
                               label=name)
        elif kind in ("filled", "stepfilled"):
            artist = ax.stairs(count, edges, fill=True, color=c, alpha=alpha if alpha is not None else 0.35, label=name)
        elif kind == "bar":
            artist = ax.bar(edges[:-1], count, width=np.diff(edges), align="edge", color=c,
                            alpha=alpha if alpha is not None else 0.7, label=name)
        else:
            raise ValueError("kind deve essere step, filled oppure bar")
        all_counts[name] = count
        artists.append(artist)
    _axes(ax, xlabel=xlabel, ylabel=ylabel or ("densità" if density else "frazione" if norm else "conteggi"),
          title=title, xscale="log" if logx else "linear", yscale="log" if logy else "linear",
          xlim=xlim, ylim=ylim, grid=grid, legend=len(values) > 1)
    fig.tight_layout()
    counts = next(iter(all_counts.values())) if len(all_counts) == 1 else all_counts
    return PlotResult(fig, ax, counts, edges, artists[0] if len(artists) == 1 else artists)


def _label_value(value):
    if isinstance(value, (float, np.floating)):
        return f"{value:.16g}" if np.isfinite(value) else str(value)
    if isinstance(value, (int, np.integer)):
        return str(value)
    return str(value)


def attach_click_labels(result: PlotResult, points: list[tuple], df: pd.DataFrame,
                        fields=None, formatter: Callable | None = None) -> None:
    """Collega le etichette agli scatter con l'evento originale corrispondente.

    ``points`` è una lista di (artista, posizioni DataFrame). ``fields`` può
    essere una lista di nomi di colonna o un dizionario {colonna: etichetta}.
    ``formatter`` ha firma (riga: pd.Series) -> str e prevale su ``fields``.
    """
    if fields is None:
        fields = [x for x in ("timestamp.timestamp", "timestamp.timefromstartrun") if x in df]
    labels = dict(fields) if isinstance(fields, dict) else {x: x for x in fields}
    invalid = [name for name in labels if name not in df]
    if invalid:
        raise KeyError(f"Campi per click non trovati: {invalid}")
    ax = result.ax
    annotation = ax.annotate("", xy=(0, 0), xytext=(12, 12), textcoords="offset points",
                             bbox=dict(boxstyle="round", fc="white", ec="#777", alpha=0.95),
                             arrowprops=dict(arrowstyle="->", color="#555"), fontsize=9)
    annotation.set_visible(False)
    positions = {artist: np.asarray(indices, dtype=int) for artist, indices in points}
    selected_point = None

    def pick(event):
        nonlocal selected_point
        artist = event.artist
        if artist not in positions or len(event.ind) == 0:
            return
        offsets = artist.get_offsets()
        inds = np.asarray(event.ind, dtype=int)
        if event.mouseevent.x is not None and event.mouseevent.y is not None:
            screen = ax.transData.transform(offsets[inds])
            distances = np.sum((screen - [event.mouseevent.x, event.mouseevent.y]) ** 2, axis=1)
            idx = int(inds[np.argmin(distances)])
        else:
            idx = int(inds[0])
        point = (artist, idx)
        if annotation.get_visible() and selected_point == point:
            annotation.set_visible(False)
            selected_point = None
            result.fig.canvas.draw_idle()
            return
        row = df.iloc[int(positions[artist][idx])]
        if formatter:
            label = str(formatter(row))
        else:
            label = "\n".join(f"{alias}: {_label_value(row[name])}" for name, alias in labels.items())
        annotation.xy = offsets[idx]
        annotation.set_text(label or f"entry: {int(positions[artist][idx])}")
        annotation.set_visible(True)
        selected_point = point
        result.fig.canvas.draw_idle()

    def hide_on_empty_click(event):
        nonlocal selected_point
        if any(artist.contains(event)[0] for artist in positions):
            return
        if annotation.get_visible():
            annotation.set_visible(False)
            selected_point = None
            result.fig.canvas.draw_idle()

    cid = result.fig.canvas.mpl_connect("pick_event", pick)
    empty_cid = result.fig.canvas.mpl_connect("button_press_event", hide_on_empty_click)
    result._callbacks.append((cid, pick, annotation, empty_cid, hide_on_empty_click))



def _scatter_density_bins(ax, series, bins, xlim=None, ylim=None):
    """Conta gli eventi unici per cella e restituisce un conteggio per punto.

    La griglia è uniforme nelle coordinate trasformate degli assi (anche log e
    symlog). Gli stessi eventi presenti in più serie vengono contati una sola
    volta; eventi diversi con coordinate identiche rimangono distinti.
    """
    if isinstance(bins, (int, np.integer)):
        bins = (int(bins), int(bins))
    if (not isinstance(bins, (tuple, list)) or len(bins) != 2 or
            any(not isinstance(n, (int, np.integer)) or isinstance(n, (bool, np.bool_)) or n < 2
                for n in bins)):
        raise ValueError("density_bins deve essere un intero >= 2 o una coppia (nx, ny) di interi >= 2")

    if not series or not any(len(ids) for _, _, _, ids in series):
        return [], None, None

    xs = np.concatenate([x for _, x, _, _ in series])
    ys = np.concatenate([y for _, _, y, _ in series])
    ids = np.concatenate([idx for _, _, _, idx in series])
    _, first = np.unique(ids, return_index=True)

    tx = ax.xaxis.get_transform()
    ty = ax.yaxis.get_transform()
    x_all = np.asarray(tx.transform(xs[first]), float)
    y_all = np.asarray(ty.transform(ys[first]), float)
    finite = np.isfinite(x_all) & np.isfinite(y_all)
    x_all, y_all = x_all[finite], y_all[finite]
    if not len(x_all):
        return [], None, None

    def edges(values, limits, transform, n):
        if limits is None:
            low, high = float(values.min()), float(values.max())
            if low == high:
                half = max(0.5, abs(low) * 0.01)
                low, high = low - half, high + half
            else:
                margin = 0.01 * (high - low)
                low, high = low - margin, high + margin
        else:
            lo, hi = np.asarray(limits, dtype=float)
            if not (np.isfinite(lo) and np.isfinite(hi) and lo != hi):
                raise ValueError("I limiti della densità devono essere finiti e distinti")
            low, high = sorted((float(transform.transform(lo)), float(transform.transform(hi))))
            if not np.isfinite([low, high]).all() or low == high:
                raise ValueError("Limiti degli assi non validi per il calcolo della densità")
        return np.linspace(low, high, n + 1)

    ex = edges(x_all, xlim, tx, bins[0])
    ey = edges(y_all, ylim, ty, bins[1])
    counts, _, _ = np.histogram2d(x_all, y_all, bins=(ex, ey))
    if counts.sum() == 0:
        return [], None, None

    point_counts = []
    for _, x, y, _ in series:
        px = np.asarray(tx.transform(x), float)
        py = np.asarray(ty.transform(y), float)
        inside = (np.isfinite(px) & np.isfinite(py) &
                  (px >= ex[0]) & (px <= ex[-1]) &
                  (py >= ey[0]) & (py <= ey[-1]))
        values = np.full(len(x), np.nan)
        ix = np.clip(np.searchsorted(ex, px[inside], side="right") - 1, 0, bins[0] - 1)
        iy = np.clip(np.searchsorted(ey, py[inside], side="right") - 1, 0, bins[1] - 1)
        values[inside] = counts[ix, iy]
        point_counts.append(values)

    # I bordi restituiti sono nelle unità originarie delle variabili x e y.
    original_edges = (tx.inverted().transform(ex), ty.inverted().transform(ey))
    return point_counts, counts, original_edges


def _density_colorbar_label(edges) -> str:
    """Descrive la griglia della densità nel solo label della colorbar.

    Per assi lineari indica la larghezza del bin nelle unità originali.
    Per assi logaritmici indica invece il fattore tra bordi consecutivi.
    """
    ex, ey = (np.asarray(edge, dtype=float) for edge in edges)
    nx, ny = len(ex) - 1, len(ey) - 1

    def bin_size(edge, axis):
        widths = np.diff(edge)
        if np.all(np.isfinite(widths)) and np.allclose(widths, widths[0], rtol=1e-6, atol=0):
            return f"Δ{axis}={widths[0]:.3g}"

        if np.all(edge > 0):
            ratios = edge[1:] / edge[:-1]
            if np.all(np.isfinite(ratios)) and np.allclose(ratios, ratios[0], rtol=1e-6, atol=0):
                return f"{axis}×{ratios[0]:.3g}/bin"

        return f"{axis}: bin variabili"

    return f"Eventi per bin ({nx}×{ny})\n{bin_size(ex, 'x')}; {bin_size(ey, 'y')}"


def scatter(series: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]], *,
            df: pd.DataFrame | None = None, click=True, click_fields=None, click_formatter=None,
            show_rest: tuple | None = None, xlabel=None, ylabel=None, title=None,
            logx=False, logy=False, xlim=None, ylim=None, color=None,
            cmap=None, s=None, alpha=None, grid=None, ax=None, figsize=None,
            color_by_density=False, density_bins=60, density_log=True) -> PlotResult:
    """Scatter con colore per serie oppure per conteggio locale degli eventi.

    ``series`` contiene {nome: (x, y, posizioni nel DataFrame originale)}.
    Quando ``color_by_density=True``, ogni punto assume il colore del numero di
    eventi presenti nella stessa cella di una griglia 2D. Una singola griglia
    comprende tutte le serie selezionate, senza duplicare le entries comuni.
    I punti ``show_rest`` non partecipano alla stima e rimangono grigi.
    """
    if color_by_density and color is not None:
        raise ValueError("color e color_by_density non possono essere utilizzati insieme")

    fig, ax = _get_ax(ax, figsize)
    pickable = []
    styles = STYLE["colors"]
    first_artist = None
    xscale = "log" if logx is True else logx or "linear"
    yscale = "log" if logy is True else logy or "linear"
    # Le trasformazioni degli assi servono per costruire celle uniformi
    # anche in coordinate logaritmiche.
    ax.set_xscale(xscale)
    ax.set_yscale(yscale)
    prepared = []
    for name, (x, y, indices) in series.items():
        (xx, yy), valid = _finite(x, y)
        ids = np.asarray(indices, dtype=int)[valid]
        if color_by_density:
            positive = np.ones(len(xx), dtype=bool)
            if xscale == "log":
                positive &= xx > 0
            if yscale == "log":
                positive &= yy > 0
            xx, yy, ids = xx[positive], yy[positive], ids[positive]
        prepared.append((name, xx, yy, ids))

    point_counts = []
    counts = edges = None
    norm = None
    if color_by_density:
        point_counts, counts, edges = _scatter_density_bins(
            ax, prepared, density_bins, xlim=xlim, ylim=ylim,
        )
        if counts is not None:
            maximum = max(float(counts.max()), 2.0)
            norm = LogNorm(vmin=1, vmax=maximum) if density_log else Normalize(vmin=1, vmax=maximum)

    if show_rest is not None:
        xv, yv, indices = show_rest
        filtered, valid = _finite(xv, yv)
        ax.scatter(*filtered, s=s if s is not None else STYLE["scatter_size"],
                   color=STYLE["discarded_color"], alpha=0.35,
                   linewidths=0, rasterized=True, label="altri eventi")

    markers = ("o", "^", "s", "D", "v", "P", "X")
    for k, (name, xx, yy, ids) in enumerate(prepared):
        options = {}
        if color_by_density and counts is not None:
            options.update(c=point_counts[k], cmap=cmap or STYLE["cmap"], norm=norm)
        else:
            options["color"] = color if len(series) == 1 and color is not None else styles[k % len(styles)]
        artist = ax.scatter(
            xx, yy, s=s if s is not None else STYLE["scatter_size"],
            alpha=alpha if alpha is not None else STYLE["alpha"],
            marker=markers[k % len(markers)] if color_by_density and len(series) > 1 else "o",
            edgecolors="none", rasterized=True, label=name,
            picker=5 if click else None, **options,
        )
        if first_artist is None:
            first_artist = artist
        pickable.append((artist, ids))

    if color_by_density and counts is not None and first_artist is not None:
        fig.colorbar(first_artist, ax=ax, label=_density_colorbar_label(edges))

    _axes(ax, xlabel=xlabel, ylabel=ylabel, title=title,
          xscale=xscale, yscale=yscale,
          xlim=xlim, ylim=ylim, grid=grid, legend=len(series) > 1 or show_rest is not None)
    fig.tight_layout()
    result = PlotResult(fig, ax, counts=counts, edges=edges, artist=first_artist)
    if click and df is not None:
        attach_click_labels(result, pickable, df, click_fields, click_formatter)
    return result


def histogram2d(x, y, *, bins=(100, 100), range=None, logx=False, logy=False,
                logz=True, cmap=None, xlabel=None, ylabel=None, title=None,
                xlim=None, ylim=None, grid=False, ax=None, figsize=None) -> PlotResult:
    """Istogramma 2D con scala di colori lineare o logaritmica."""
    (xx, yy), _ = _finite(x, y)
    if isinstance(bins, int):
        bins = (bins, bins)
    x_range, y_range = (None, None) if range is None else range
    ex = _shared_edges([xx], bins[0], x_range, bool(logx))
    ey = _shared_edges([yy], bins[1], y_range, bool(logy))
    counts, _, _ = np.histogram2d(xx, yy, bins=(ex, ey))
    fig, ax = _get_ax(ax, figsize)
    norm = LogNorm(vmin=1, vmax=max(1, float(counts.max()))) if logz and counts.max() > 0 else Normalize()
    plotdata = np.ma.masked_less_equal(counts.T, 0) if logz else counts.T
    artist = ax.pcolormesh(ex, ey, plotdata, shading="auto", cmap=cmap or STYLE["cmap"], norm=norm)
    fig.colorbar(artist, ax=ax, label="eventi per bin")
    _axes(ax, xlabel=xlabel, ylabel=ylabel, title=title,
          xscale="log" if logx else "linear", yscale="log" if logy else "linear",
          xlim=xlim, ylim=ylim, grid=grid)
    fig.tight_layout()
    return PlotResult(fig, ax, counts, (ex, ey), artist)


def profile(x, y, *, bins=30, range=None, stat="median", min_events=5,
            xlabel=None, ylabel=None, title=None, logx=False, logy=False,
            color=None, ax=None, figsize=None) -> PlotResult:
    """Profilo binned (media o mediana) con errore statistico sul valore centrale."""
    if stat not in ("median", "mean"):
        raise ValueError("stat deve essere 'median' oppure 'mean'")
    (xx, yy), _ = _finite(x, y)
    edges = _shared_edges([xx], bins, range, bool(logx))
    centers, values, errors, numbers = [], [], [], []
    index = np.searchsorted(edges, xx, side="right") - 1
    index[xx == edges[-1]] = len(edges) - 2
    for i in np.arange(len(edges) - 1):
        z = yy[index == i]
        if len(z) < min_events:
            continue
        centers.append((edges[i] + edges[i + 1]) / 2)
        numbers.append(len(z))
        if stat == "mean":
            values.append(float(np.mean(z)))
            errors.append(float(np.std(z, ddof=1) / np.sqrt(len(z))) if len(z) > 1 else 0)
        else:
            med = float(np.median(z))
            sigma = 1.4826 * np.median(np.abs(z - med))
            values.append(med)
            errors.append(float(1.2533 * sigma / np.sqrt(len(z))))
    fig, ax = _get_ax(ax, figsize)
    artist = ax.errorbar(centers, values, yerr=errors, fmt="o-", ms=4,
                         color=color or STYLE["colors"][0], lw=STYLE["linewidth"])
    _axes(ax, xlabel=xlabel, ylabel=ylabel, title=title,
          xscale="log" if logx else "linear", yscale="log" if logy else "linear")
    fig.tight_layout()
    result = PlotResult(fig, ax, np.asarray(values), edges, artist)
    result.errors = np.asarray(errors)
    result.n_per_bin = np.asarray(numbers)
    return result
