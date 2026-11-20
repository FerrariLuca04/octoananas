"""Fit di spettri con likelihood di Poisson e modelli normalizzati."""

from __future__ import annotations

from dataclasses import dataclass, field
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import optimize, special, stats
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

from .histograms import Hist1D
from .plotting import PlotResult, STYLE

FWHM_GAUSS = 2 * np.sqrt(2 * np.log(2))
SQ2 = np.sqrt(2.)
SQ2PI = np.sqrt(2 * np.pi)

MODEL_PARAMS = {
    "gauss": ["N", "mu", "sigma"],
    "gauss_flat": ["N", "mu", "sigma", "B"],
    "gauss_lin": ["N", "mu", "sigma", "B", "B1"],
    "gauss_step": ["N", "mu", "sigma", "B", "S"],
    "cb": ["N", "mu", "sigma", "alpha", "n", "B"],
    "dcb": ["N", "mu", "sigma", "alphaL", "nL", "alphaR", "nR", "B"],
    "double_gauss": ["N1", "mu1", "N2", "mu2", "sigma", "B"],
    "gumbel": ["N", "mu", "sigma"],
    "gumbel_flat": ["N", "mu", "sigma", "B"],
}


def gauss_pdf(x, mu, sigma):
    """Gaussiana normalizzata sull'intera retta."""
    return np.exp(-0.5 * ((x - mu) / sigma) ** 2) / (SQ2PI * sigma)


def crystalball_pdf(x, mu, sigma, alpha, n):
    """Crystal Ball normalizzata con coda di potenza verso basse energie."""
    a = abs(alpha)
    t = (x - mu) / sigma
    C = n / a / (n - 1) * np.exp(-0.5 * a**2)
    D = np.sqrt(np.pi / 2) * (1 + special.erf(a / SQ2))
    norm = 1 / (sigma * (C + D))
    z = np.maximum(n / a - a - t, 1e-300)
    with np.errstate(over="ignore"):
        tail = np.exp(n * np.log(n / a) - 0.5 * a*a - n * np.log(z))
    return norm * np.where(t > -a, np.exp(-0.5 * t*t), tail)


def double_crystalball_pdf(x, mu, sigma, aL, nL, aR, nR):
    """Crystal Ball con una coda su entrambi i lati."""
    aL, aR = abs(aL), abs(aR)
    t = (x - mu) / sigma
    core = np.sqrt(np.pi / 2) * (special.erf(aR / SQ2) + special.erf(aL / SQ2))
    left = nL / aL / (nL - 1) * np.exp(-0.5 * aL*aL)
    right = nR / aR / (nR - 1) * np.exp(-0.5 * aR*aR)
    norm = 1 / (sigma * (core + left + right))
    with np.errstate(over="ignore"):
        l = np.exp(nL * np.log(nL/aL) - 0.5*aL*aL - nL*np.log(np.maximum(nL/aL - aL - t, 1e-300)))
        r = np.exp(nR * np.log(nR/aR) - 0.5*aR*aR - nR*np.log(np.maximum(nR/aR - aR + t, 1e-300)))
    return norm * np.where(t <= -aL, l, np.where(t >= aR, r, np.exp(-0.5*t*t)))


def model_components(model: str, x, p: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Densità totale, segnale e fondo (conteggi per unità di x)."""
    x = np.asarray(x, float)
    zeros = np.zeros_like(x)
    B = p.get("B", 0.)
    if model in ("gauss", "gauss_flat", "gauss_lin", "gauss_step"):
        peak = p["N"] * gauss_pdf(x, p["mu"], p["sigma"])
        if model == "gauss_lin":
            background = B * (1 + p["B1"] * (x - p.get("_x0", p["mu"])) / p.get("_dx", 1))
        elif model == "gauss_step":
            background = B + p["S"] * 0.5 * special.erfc((x - p["mu"]) / (SQ2 * p["sigma"]))
        else:
            background = zeros + (B if model == "gauss_flat" else 0)
    elif model == "cb":
        peak = p["N"] * crystalball_pdf(x, p["mu"], p["sigma"], p["alpha"], p["n"])
        background = zeros + B
    elif model == "dcb":
        peak = p["N"] * double_crystalball_pdf(x, p["mu"], p["sigma"], p["alphaL"], p["nL"],
                                                p["alphaR"], p["nR"])
        background = zeros + B
    elif model == "double_gauss":
        peak = p["N1"] * gauss_pdf(x, p["mu1"], p["sigma"]) + p["N2"] * gauss_pdf(x, p["mu2"], p["sigma"])
        background = zeros + B
    elif model in ("gumbel", "gumbel_flat"):
        z = np.clip((x - p["mu"]) / p["sigma"], -50, 700)
        peak = p["N"] / p["sigma"] * np.exp(-(z + np.exp(-z)))
        background = zeros + (B if model == "gumbel_flat" else 0)
    else:
        raise ValueError(f"Modello sconosciuto '{model}'. Disponibili: {list(MODEL_PARAMS)}")
    return peak + background, peak, background


def _expected_counts(model: str, edges: np.ndarray, params: dict, nsub: int = 9) -> np.ndarray:
    width = np.diff(edges)
    fraction = (np.arange(nsub) + 0.5) / nsub
    grid = edges[:-1, None] + width[:, None] * fraction
    total, _, _ = model_components(model, grid, params)
    return total.mean(axis=1) * width


def _guess(model, centers, counts, widths) -> dict:
    k = max(1, len(counts) // 10)
    background = max(0, 0.5 * (counts[:k].mean() + counts[-k:].mean())) / np.mean(widths)
    smooth = gaussian_filter1d(counts.astype(float), 1)
    idx = int(np.argmax(smooth))
    mu = centers[idx]
    half = smooth[idx] - 0.5 * (smooth[idx] - background * np.mean(widths))
    left = right = idx
    while left > 0 and smooth[left] > half:
        left -= 1
    while right < len(smooth)-1 and smooth[right] > half:
        right += 1
    sigma = max((centers[right] - centers[left]) / FWHM_GAUSS, np.mean(widths))
    n = max(counts.sum() - background * widths.sum(), 1)
    guess = {"N": n, "mu": mu, "sigma": sigma, "B": background, "B1": 0.0,
             "S": max(background * 0.1, 0), "alpha": 1.5, "n": 3,
             "alphaL": 1.5, "nL": 3, "alphaR": 1.5, "nR": 3}
    if model == "double_gauss":
        peaks, _ = find_peaks(smooth, distance=max(1, int(2 * sigma / np.mean(widths))))
        peaks = peaks[np.argsort(smooth[peaks])[::-1]]
        if len(peaks) >= 2:
            m1, m2 = sorted(centers[peaks[:2]])
        else:
            mid = len(centers) // 2
            m1, m2 = centers[np.argmax(smooth[:mid])], centers[mid + np.argmax(smooth[mid:])]
        guess.update(N1=n/2, N2=n/2, mu1=m1, mu2=m2)
    return guess


@dataclass
class FitResult:
    """Parametri, covarianza, qualità del fit e istogramma utilizzato."""

    model: str
    params: dict[str, float]
    errors: dict[str, float]
    covariance: pd.DataFrame
    chi2: float
    ndf: int
    pvalue: float
    edges: np.ndarray
    counts: np.ndarray
    fixed: dict = field(default_factory=dict)
    success: bool = True
    message: str = ""

    def __getitem__(self, parameter: str) -> float:
        """Valore di un parametro del modello."""
        return self.params[parameter]

    def err(self, parameter: str) -> float:
        """Errore standard di un parametro (zero se fissato)."""
        return self.errors.get(parameter, 0.0)

    def expected_counts(self) -> np.ndarray:
        """Conteggi integrati previsti bin per bin."""
        return _expected_counts(self.model, self.edges, self.params)

    def components(self, x):
        """Densità (totale, segnale, fondo) nei punti x."""
        return model_components(self.model, x, self.params)

    def fwhm(self) -> tuple[float, float]:
        """FWHM ed errore stimato per il picco (non per il fondo)."""
        if self.model in ("gauss", "gauss_flat", "gauss_lin", "gauss_step", "double_gauss"):
            return FWHM_GAUSS * self["sigma"], FWHM_GAUSS * self.err("sigma")
        if self.model.startswith("gumbel"):
            raise ValueError("La FWHM gaussiana non è definita per una Gumbel")
        x = np.linspace(self["mu"] - 20*self["sigma"], self["mu"] + 20*self["sigma"], 20001)
        _, peak, _ = self.components(x)
        above = x[peak >= peak.max()/2]
        width = above[-1] - above[0]
        return float(width), float(width / self["sigma"] * self.err("sigma"))

    def table(self) -> pd.DataFrame:
        """Tabella completa dei parametri, errori e valori fissati."""
        return pd.DataFrame([{"parameter": name, "value": self.params[name],
                              "error": self.err(name), "fixed": name in self.fixed}
                             for name in MODEL_PARAMS[self.model]])

    def plot(self, *, xlabel="x", title=None, logy=False, residuals=True,
             show_components=True, figsize=(9, 6.2)) -> PlotResult:
        """Disegna dati, curva di fit, fondo ed eventualmente i residui di deviance."""
        if residuals:
            fig, (ax, axr) = plt.subplots(2, 1, figsize=figsize, sharex=True,
                                           gridspec_kw={"height_ratios": [3, 1]})
        else:
            fig, ax = plt.subplots(figsize=figsize)
            axr = None
        centers = 0.5 * (self.edges[1:] + self.edges[:-1])
        widths = np.diff(self.edges)
        ax.errorbar(centers, self.counts, yerr=np.sqrt(np.maximum(self.counts, 0)),
                    fmt="o", markersize=3, label="dati", color="#222222")
        xs = np.linspace(self.edges[0], self.edges[-1], 1000)
        total, peak, background = self.components(xs)
        mean_width = float(widths.mean())
        (artist,) = ax.plot(xs, total * mean_width, color=STYLE["colors"][1], lw=2, label=self.model)
        if show_components and np.any(background > 0):
            ax.plot(xs, background * mean_width, "--", color="#666666", label="fondo")
        ax.set_ylabel("conteggi / bin")
        ax.set_title(title or f"Fit {self.model}   χ²/ndf={self.chi2:.2f}/{self.ndf}")
        if logy:
            ax.set_yscale("log")
            ax.set_ylim(bottom=0.5)
        ax.grid(alpha=0.25)
        ax.legend()
        if axr is not None:
            expected = np.maximum(self.expected_counts(), 1e-12)
            with np.errstate(divide="ignore", invalid="ignore"):
                term = expected - self.counts + np.where(self.counts > 0,
                            self.counts * np.log(np.where(self.counts > 0, self.counts, 1) / expected), 0)
            pulls = np.sign(self.counts-expected) * np.sqrt(2 * np.maximum(term, 0))
            axr.axhspan(-2, 2, color="#eeeeee")
            axr.axhspan(-1, 1, color="#dddddd")
            axr.axhline(0, color="#666666", lw=0.8)
            axr.plot(centers, pulls, "o", markersize=3, color="#222222")
            axr.set_ylabel("residui [σ]")
            axr.set_xlabel(xlabel)
            axr.grid(False)
        else:
            ax.set_xlabel(xlabel)
        fig.tight_layout()
        return PlotResult(fig, ax, self.counts, self.edges, artist)


def fit_hist(x, *, model="gauss_flat", bins=80, range=None,
             p0: dict | None = None, fixed: dict | None = None,
             bounds: dict | None = None) -> FitResult:
    """Fit binned per likelihood di Poisson (chi² di Baker-Cousins).

    ``x``: campioni grezzi oppure ``Hist1D`` già binned. ``bins``: numero
    di bin o bordi espliciti. ``range``: intervallo (min, max). ``p0``:
    valori iniziali; ``fixed``: valori da bloccare; ``bounds``: limiti.
    I modelli sono elencati in ``MODEL_PARAMS``. N è l'integrale del picco
    e B la densità del fondo; il risultato non dipende dalla larghezza del bin.
    """
    if model not in MODEL_PARAMS:
        raise ValueError(f"Modello sconosciuto: {model}; usare {list(MODEL_PARAMS)}")
    if isinstance(x, Hist1D):
        counts = np.asarray(x.values, float)
        edges = np.asarray(x.edges, float)
        if range is not None:
            if range[0] >= range[1]:
                raise ValueError("Intervallo di fit non valido")
            keep = (edges[:-1] >= range[0]) & (edges[1:] <= range[1])
            if not np.any(keep):
                raise ValueError("Nessun bin interamente nell'intervallo di fit")
            loc = np.flatnonzero(keep)
            if loc[-1]-loc[0]+1 != len(loc):
                raise ValueError("I bin del fit devono essere consecutivi")
            counts, edges = counts[keep], edges[loc[0]:loc[-1]+2]
    else:
        values = np.asarray(x, float)
        values = values[np.isfinite(values)]
        if len(values) == 0:
            raise ValueError("Nessun evento finito nel campione")
        counts, edges = np.histogram(values, bins=bins, range=range)
    if len(counts) < 5 or counts.sum() <= 0:
        raise ValueError("Fit impossibile: pochi bin o nessun conteggio")
    if np.any(counts < 0):
        raise ValueError("La likelihood di Poisson non gestisce conteggi negativi")
    centers = 0.5 * (edges[1:] + edges[:-1])
    widths = np.diff(edges)
    low, high = float(edges[0]), float(edges[-1])
    start = _guess(model, centers, counts, widths)
    start.update(p0 or {})
    fixed = dict(fixed or {})
    if model == "gauss_lin":
        fixed.update(_x0=0.5*(low+high), _dx=0.5*(high-low))
    start.update(fixed)
    limits = {"N": (0, np.inf), "N1": (0, np.inf), "N2": (0, np.inf),
              "mu": (low, high), "mu1": (low, high), "mu2": (low, high),
              "sigma": (min(widths)/20, high-low), "B": (0, np.inf),
              "B1": (-1, 1), "S": (0, np.inf), "alpha": (0.05, 10),
              "n": (1.01, 200), "alphaL": (0.05, 10), "nL": (1.01, 200),
              "alphaR": (0.05, 10), "nR": (1.01, 200)}
    limits.update(bounds or {})
    free = [name for name in MODEL_PARAMS[model] if name not in fixed]
    if not free:
        raise ValueError("Almeno un parametro deve essere libero")
    lo = np.array([limits[k][0] for k in free])
    hi = np.array([limits[k][1] for k in free])
    init = np.array([start[k] for k in free], float)
    init = np.maximum(init, np.where(np.isfinite(lo), lo + 1e-8, init))
    init = np.minimum(init, np.where(np.isfinite(hi), hi - 1e-8, init))

    def parameters(v):
        return dict(fixed, **dict(zip(free, v)))

    def deviance(v):
        expected = np.maximum(_expected_counts(model, edges, parameters(v)), 1e-12)
        with np.errstate(divide="ignore", invalid="ignore"):
            term = expected - counts + np.where(counts > 0,
                    counts * np.log(np.where(counts > 0, counts, 1) / expected), 0)
        return np.sign(counts-expected) * np.sqrt(2 * np.maximum(term, 0))

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        result = optimize.least_squares(deviance, init, bounds=(lo, hi),
                                         x_scale="jac", max_nfev=15000)
    cov = np.linalg.pinv(result.jac.T @ result.jac)
    errors = dict(zip(free, np.sqrt(np.maximum(np.diag(cov), 0))))
    chi2 = float(np.sum(result.fun**2))
    ndf = len(counts) - len(free)
    return FitResult(model, {k: float(v) for k, v in parameters(result.x).items()},
                     {k: float(v) for k, v in errors.items()},
                     pd.DataFrame(cov, index=free, columns=free), chi2, ndf,
                     float(stats.chi2.sf(chi2, ndf)) if ndf > 0 else float("nan"),
                     edges, counts, fixed, bool(result.success), str(result.message))


def suggest_peaks(x, *, bins=500, range=None, smooth=2., prominence=5., max_peaks=15) -> pd.DataFrame:
    """Ricerca preliminare dei massimi di uno spettro, senza identificarne la fisica."""
    arr = np.asarray(x, float)
    arr = arr[np.isfinite(arr)]
    if len(arr) == 0:
        return pd.DataFrame(columns=["position", "height", "prominence"])
    counts, edges = np.histogram(arr, bins=bins, range=range)
    ys = gaussian_filter1d(counts.astype(float), smooth)
    peaks, properties = find_peaks(ys, prominence=prominence)
    selected = np.argsort(properties["prominences"])[::-1][:max_peaks]
    centers = 0.5 * (edges[1:] + edges[:-1])
    return pd.DataFrame({"position": centers[peaks[selected]],
                         "height": ys[peaks[selected]],
                         "prominence": properties["prominences"][selected]}).sort_values("position").reset_index(drop=True)
