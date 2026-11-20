"""Calcoli relativi a impulsi e rumore di Octopus."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
import pandas as pd
from .histograms import Hist1D
from .plotting import PlotResult


def add_pileup_column(df: pd.DataFrame, *, fs: float, window: float,
                      pretrigger: float, count_mask=None, extra_before=0.,
                      column="pileup.n_altri") -> pd.Series:
    """Conta i trigger aggiuntivi nella finestra temporale di ogni evento.

    Conta solo gli eventi di ``count_mask`` (di default tutti). L'evento
    stesso viene escluso dal conteggio. Usa ``module.triggersample``.
    Modifica il DataFrame fornito aggiungendo la colonna indicata.
    """
    samples = df["module.triggersample"].to_numpy(np.int64)
    if fs <= 0 or window <= 0 or not 0 <= pretrigger <= window:
        raise ValueError("fs, window e pretrigger non validi")
    if count_mask is None:
        allowed = np.ones(len(df), bool)
    else:
        allowed = np.asarray(count_mask, bool)
        if allowed.shape != (len(df),):
            raise ValueError("count_mask con dimensione errata")
    sort = np.sort(samples[allowed])
    n_before = int(round((pretrigger + extra_before)*fs))
    n_after = int(round((window-pretrigger)*fs))
    count = np.searchsorted(sort, samples+n_after, side="right") - \
            np.searchsorted(sort, samples-n_before, side="left") - allowed.astype(int)
    df[column] = count
    return df[column]


def robust_sigma(x) -> float:
    """Sigma robusta stimata come 1.4826 * MAD."""
    a = np.asarray(x, float)
    a = a[np.isfinite(a)]
    if not len(a):
        return float("nan")
    return float(1.4826 * np.median(np.abs(a-np.median(a))))


@dataclass
class Stabilization:
    """Modello per la correzione moltiplicativa della deriva del guadagno."""

    method: str
    x_ref: float
    amp_ref: float
    polynomial: np.poly1d | None = None
    nodes_x: np.ndarray | None = None
    nodes_amp: np.ndarray | None = None
    used: np.ndarray | None = None

    def line(self, x):
        """Ampiezza prevista della riga monocromatica per il valore x."""
        z = np.asarray(x, float)
        return self.polynomial(z) if self.method == "baseline" else np.interp(z, self.nodes_x, self.nodes_amp)

    def gain(self, x):
        """Fattore da applicare all'ampiezza."""
        y = self.line(x)
        with np.errstate(divide="ignore", invalid="ignore"):
            return self.amp_ref/y

    def apply(self, amplitude, x):
        """Restituisce le ampiezze stabilizzate, senza modificare gli input."""
        return np.asarray(amplitude, float) * self.gain(x)


def fit_stabilization(x, amplitude, select, *, method="baseline", deg=1,
                      nsigma=3., n_iter=10, events_per_node=40) -> Stabilization:
    """Fit della deriva su una riga nota: funzione di baseline o tempo.

    method='baseline': polinomio con clipping iterativo basato sulla MAD.
    method='time': mediane mobili su blocchi di ``events_per_node`` eventi.
    La maschera ``select`` individua la riga di riferimento.
    """
    x = np.asarray(x, float)
    amp = np.asarray(amplitude, float)
    initial = np.asarray(select, bool) & np.isfinite(x) & np.isfinite(amp)
    if initial.sum() < max(deg+3, 10):
        raise ValueError("Eventi insufficienti per la stabilizzazione")
    if method == "baseline":
        used = initial.copy()
        for _ in range(n_iter):
            if used.sum() <= deg:
                break
            p = np.poly1d(np.polyfit(x[used], amp[used], deg))
            residual = amp-p(x)
            sigma = robust_sigma(residual[used])
            if sigma == 0 or not np.isfinite(sigma):
                break
            updated = initial & (np.abs(residual) <= nsigma*sigma)
            if np.array_equal(updated, used) or updated.sum() <= deg:
                break
            used = updated
        p = np.poly1d(np.polyfit(x[used], amp[used], deg))
        ref = float(np.median(x[used]))
        return Stabilization(method, ref, float(p(ref)), polynomial=p, used=used)
    if method == "time":
        if events_per_node < 2:
            raise ValueError("events_per_node deve essere almeno 2")
        idx = np.flatnonzero(initial)
        idx = idx[np.argsort(x[idx])]
        centers, peaks = [], []
        used = np.zeros(len(x), bool)
        for start in range(0, len(idx), events_per_node):
            g = idx[start:start+events_per_node]
            if len(g) < max(2, events_per_node//2):
                continue
            med = np.median(amp[g])
            sigma = robust_sigma(amp[g])
            keep = np.abs(amp[g]-med) < nsigma*sigma if sigma > 0 else np.ones(len(g), bool)
            if not np.any(keep):
                continue
            centers.append(float(np.median(x[g[keep]])))
            peaks.append(float(np.median(amp[g[keep]])))
            used[g[keep]] = True
        if not centers:
            raise ValueError("Non è stato possibile stimare la deriva temporale")
        ref = float(np.median(x[used]))
        return Stabilization(method, ref, float(np.interp(ref, centers, peaks)),
                             nodes_x=np.asarray(centers), nodes_amp=np.asarray(peaks), used=used)
    raise ValueError("method deve essere baseline oppure time")


@dataclass
class BandCut:
    """Banda centro ± nsigma·largo(x) per una variabile di forma."""

    center_poly: np.poly1d
    width_poly: np.poly1d
    x_range: tuple[float, float]
    nsigma: float
    side: str
    extrapolate: str
    nodes_x: np.ndarray
    nodes_y: np.ndarray
    nodes_sigma: np.ndarray

    def _x(self, x):
        z = np.maximum(np.asarray(x, float), self.nodes_x[0])
        return np.minimum(z, self.nodes_x[-1]) if self.extrapolate == "clamp" else z

    def center(self, x):
        """Posizione della banda."""
        return self.center_poly(self._x(x))

    def width(self, x):
        """Larghezza robusta stimata della banda."""
        return np.maximum(self.width_poly(self._x(x)), max(np.min(self.nodes_sigma), 1e-12))

    def upper(self, x):
        """Limite superiore."""
        return self.center(x)+self.nsigma*self.width(x)

    def lower(self, x):
        """Limite inferiore."""
        return self.center(x)-self.nsigma*self.width(x)

    def mask(self, x, y):
        """Seleziona i punti contenuti nella banda/semibanda."""
        z = np.asarray(y, float)
        if self.side == "upper":
            return z < self.upper(x)
        if self.side == "lower":
            return z > self.lower(x)
        return (z < self.upper(x)) & (z > self.lower(x))


def fit_band(x, y, select, x_range, *, nbins=10, deg_center=1, deg_width=1,
             nsigma=3., side="both", extrapolate="clamp", min_per_bin=15) -> BandCut:
    """Costruisce un taglio di forma che segue centro e dispersione in ampiezza.

    Divide i dati in bin quantili, calcola mediana e MAD e fitta due polinomi.
    ``side``: both, upper, lower. ``extrapolate``: clamp o poly.
    """
    if side not in ("both", "upper", "lower") or extrapolate not in ("clamp", "poly"):
        raise ValueError("side o extrapolate non riconosciuti")
    xx, yy = np.asarray(x, float), np.asarray(y, float)
    mask = np.asarray(select, bool) & np.isfinite(xx) & np.isfinite(yy) & \
           (xx >= x_range[0]) & (xx <= x_range[1])
    xx, yy = xx[mask], yy[mask]
    if len(xx) < max(2, min_per_bin)*max(deg_center, deg_width, 1)+1:
        raise ValueError("Troppo pochi eventi per la banda")
    n = min(nbins, max(2, len(xx)//min_per_bin))
    edges = np.unique(np.quantile(xx, np.linspace(0, 1, n+1)))
    bx, by, bw, counts = [], [], [], []
    for a, b in zip(edges[:-1], edges[1:]):
        sel = (xx >= a) & (xx <= b)
        if sel.sum() < min_per_bin:
            continue
        bx.append(float(np.median(xx[sel])))
        by.append(float(np.median(yy[sel])))
        bw.append(max(robust_sigma(yy[sel]), 1e-12))
        counts.append(int(sel.sum()))
    if len(bx) <= max(deg_center, deg_width):
        raise ValueError("Troppi parametri per il numero di bin validi")
    xnodes, ynodes, widths, npts = map(np.asarray, (bx, by, bw, counts))
    cen = np.poly1d(np.polyfit(xnodes, ynodes, deg_center,
                                w=np.sqrt(npts)/np.maximum(widths, 1e-12)))
    wid = np.poly1d(np.polyfit(xnodes, widths, deg_width, w=np.sqrt(npts)))
    return BandCut(cen, wid, tuple(x_range), nsigma, side, extrapolate,
                   xnodes, ynodes, widths)


def expected_of_resolution(ap_power: Hist1D, noise_power: Hist1D,
                           noise_median_power: Hist1D | None = None) -> dict:
    """Stima sigma_OF usando |AP(f)|² e lo spettro di potenza del rumore.

    Salta la componente DC e richiede bin allineati. La seconda stima
    corregge la mediana per ln(2), assumendo rumore gaussiano stazionario.
    """
    if len(ap_power.values) != len(noise_power.values) or \
       not np.allclose(ap_power.edges, noise_power.edges):
        raise ValueError("Gli istogrammi AP e rumore non hanno gli stessi bin")
    valid = (ap_power.centers > 0) & (noise_power.values > 0)
    if not np.any(valid):
        raise ValueError("Nessun bin di frequenza valido")
    out = {"sigma_OF_mean": float(1/np.sqrt(np.sum(ap_power.values[valid]/noise_power.values[valid])))}
    if noise_median_power is not None:
        if not np.allclose(ap_power.edges, noise_median_power.edges):
            raise ValueError("La mediana del rumore non ha gli stessi bin")
        use = (ap_power.centers > 0) & (noise_median_power.values > 0)
        out["sigma_OF_median_ln2"] = float(1/np.sqrt(np.sum(
            ap_power.values[use]*np.log(2)/noise_median_power.values[use])))
    return out


def plot_average_pulse(root_file, *, name="AP", **kwargs) -> PlotResult:
    """Disegna un impulso medio TH1 come curva nel tempo."""
    return root_file.hist(name).plot(mode="line", xlabel="tempo nella finestra [s]",
                                     ylabel="ampiezza", **kwargs)


def plot_noise_spectrum(root_file, *, name="ANPS", gain=1., **kwargs) -> PlotResult:
    """Disegna lo spettro di rumore in sqrt(power)/gain con assi log-log.

    La convenzione delle unità dipende da quella dei TH1 prodotti da Octopus.
    """
    from .plotting import _get_ax, _axes, STYLE
    if gain <= 0:
        raise ValueError("gain deve essere positivo")
    h = root_file.hist(name)
    x = h.centers
    y = np.sqrt(np.maximum(h.values, 0))/gain
    ok = (x > 0) & (y > 0)
    fig, ax = _get_ax(kwargs.pop("ax", None), kwargs.pop("figsize", None))
    (artist,) = ax.plot(x[ok], y[ok], color=kwargs.pop("color", STYLE["colors"][0]))
    _axes(ax, xlabel=kwargs.pop("xlabel", "frequenza [Hz]"),
          ylabel=kwargs.pop("ylabel", "sqrt(power) / guadagno"),
          title=kwargs.pop("title", f"Spettro del rumore ({name})"),
          xscale="log", yscale="log")
    if kwargs:
        raise TypeError(f"Opzioni non riconosciute: {list(kwargs)}")
    fig.tight_layout()
    return PlotResult(fig, ax, artist=artist)
