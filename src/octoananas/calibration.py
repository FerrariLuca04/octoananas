"""Calibrazione energetica e risoluzione del rivelatore."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
import pandas as pd
from scipy import optimize
import matplotlib.pyplot as plt
from .plotting import PlotResult, STYLE

CALIBRATION_MODELS = {
    "lin0": (["a"], lambda A, a: a * A),
    "quad0": (["a", "b"], lambda A, a, b: a*A + b*A*A),
    "lin": (["c", "a"], lambda A, c, a: c + a*A),
    "quad": (["c", "a", "b"], lambda A, c, a, b: c+a*A+b*A*A),
    "cubic0": (["a", "b", "d"], lambda A, a, b, d: a*A+b*A*A+d*A*A*A),
}


@dataclass
class Calibration:
    """Curva E(A), parametri, errori e punti di calibrazione."""

    model: str
    params: dict[str, float]
    errors: dict[str, float]
    covariance: np.ndarray
    chi2: float
    ndf: int
    amplitude: np.ndarray
    error_amplitude: np.ndarray
    energy: np.ndarray

    def __call__(self, amplitude):
        """Converte ampiezze in energia secondo il modello scelto."""
        names, func = CALIBRATION_MODELS[self.model]
        return func(np.asarray(amplitude, float), *[self.params[k] for k in names])

    def deriv(self, amplitude, *, step=1e-6):
        """Derivata dE/dA per propagare le incertezze."""
        x = np.asarray(amplitude, float)
        dx = step * np.maximum(1., np.abs(x))
        return (self(x+dx)-self(x-dx))/(2*dx)

    def residuals(self):
        """Residui E_fit(A)-E_nota."""
        return self(self.amplitude)-self.energy

    def table(self) -> pd.DataFrame:
        """Tabella parametri/valori/errori."""
        return pd.DataFrame([{"parameter": n, "value": self.params[n], "error": self.errors[n]}
                             for n in CALIBRATION_MODELS[self.model][0]])

    def plot(self, *, title="Calibrazione energetica", figsize=(9, 6)) -> PlotResult:
        """Disegna punti, calibrazione e residui."""
        fig, (ax, axr) = plt.subplots(2, 1, figsize=figsize, sharex=True,
                                       gridspec_kw={"height_ratios": [3, 1]})
        ax.errorbar(self.amplitude, self.energy, xerr=self.error_amplitude, fmt="o",
                    ms=5, color=STYLE["colors"][0], label="righe note")
        lo, hi = float(np.min(self.amplitude)), float(np.max(self.amplitude))
        grid = np.linspace(min(0, lo), hi*1.05 if hi > 0 else hi, 500)
        (artist,) = ax.plot(grid, self(grid), color=STYLE["colors"][1], label=self.model)
        ax.set_ylabel("energia [keV]")
        ax.set_title(f"{title}  χ²/ndf={self.chi2:.2f}/{self.ndf}")
        ax.legend()
        ax.grid(alpha=.25)
        axr.errorbar(self.amplitude, self.residuals(),
                     yerr=np.abs(self.deriv(self.amplitude))*self.error_amplitude,
                     fmt="o", color=STYLE["colors"][0])
        axr.axhline(0, color="#555", lw=.8)
        axr.set_xlabel("ampiezza")
        axr.set_ylabel("residui [keV]")
        fig.tight_layout()
        return PlotResult(fig, ax, artist=artist)


def fit_calibration(amplitude, error_amplitude, energy, *, model="quad0") -> Calibration:
    """Fit E(A) con propagazione iterativa degli errori sull'ampiezza.

    Richiede almeno il numero di punti corrispondente ai parametri liberi.
    I modelli che terminano con 0 passano per l'origine senza inserire il
    punto artificiale (0,0) tra le osservazioni.
    """
    if model not in CALIBRATION_MODELS:
        raise ValueError(f"Modello non riconosciuto: {model}")
    names, func = CALIBRATION_MODELS[model]
    a, sa, en = [np.asarray(x, float) for x in (amplitude, error_amplitude, energy)]
    if not (a.ndim == sa.ndim == en.ndim == 1 and len(a) == len(sa) == len(en)):
        raise ValueError("Gli array della calibrazione devono essere 1D e della stessa lunghezza")
    if len(a) < len(names) or not np.all(np.isfinite(a) & np.isfinite(sa) & np.isfinite(en)):
        raise ValueError("Punti insufficienti o non finiti")
    if np.any(sa <= 0):
        raise ValueError("Gli errori di ampiezza devono essere positivi")
    if not np.any(a != 0):
        raise ValueError("Ampiezze tutte nulle")
    p = np.zeros(len(names))
    p[names.index("a")] = float(np.median(en[a != 0]/a[a != 0]))
    sE = np.ones_like(en)
    for _ in range(7):
        delta = 1e-6 * np.maximum(1., np.abs(a))
        derivative = (func(a+delta, *p)-func(a-delta, *p))/(2*delta)
        sE = np.maximum(np.abs(derivative)*sa, 1e-9)
        p, cov = optimize.curve_fit(func, a, en, p0=p, sigma=sE,
                                     absolute_sigma=True, maxfev=30000)
    chi2 = float(np.sum(((func(a, *p)-en)/sE)**2))
    err = np.sqrt(np.maximum(np.diag(cov), 0))
    return Calibration(model, dict(zip(names, map(float, p))), dict(zip(names, map(float, err))),
                       cov, chi2, len(a)-len(names), a, sa, en)


def fit_resolution_curve(energy, fwhm, error_fwhm, *, quadratic=False):
    """Fit FWHM(E)=sqrt(p0²+p1·E[+p2·E²]). Restituisce (funzione, parametri, errori).

    I parametri statistici p1 e p2 sono vincolati non negativi.
    """
    x, y, sy = [np.asarray(v, float) for v in (energy, fwhm, error_fwhm)]
    if len(x) < (3 if quadratic else 2) or np.any(sy <= 0):
        raise ValueError("Punti insufficienti o errori non positivi")
    if quadratic:
        fn = lambda z, p0, p1, p2: np.sqrt(p0*p0 + p1*z + p2*z*z)
        start = [float(np.min(y)), 0., 0.]
    else:
        fn = lambda z, p0, p1: np.sqrt(p0*p0 + p1*z)
        start = [float(np.min(y)), 0.]
    pars, cov = optimize.curve_fit(fn, x, y, p0=start, sigma=sy,
                                    absolute_sigma=True, bounds=(0, np.inf), maxfev=30000)
    return fn, pars, np.sqrt(np.maximum(np.diag(cov), 0))


def peak_cut_efficiency(before, after, window, sidebands) -> dict:
    """Stima l'efficienza di un taglio sottraendo il fondo dalle bande laterali.

    L'errore binomiale è approssimato: la sottrazione di fondo introduce
    correlazioni non incluse nella formula. La stima può uscire da [0,1].
    """
    width = sum(b-a for a, b in sidebands)
    if width <= 0:
        raise ValueError("Le sidebands devono avere larghezza positiva")
    scale = (window[1]-window[0])/width

    def net(arr):
        z = np.asarray(arr, float)
        nwin = int(np.sum((z >= window[0]) & (z <= window[1])))
        nbg = sum(int(np.sum((z >= a) & (z <= b))) for a, b in sidebands)
        return nwin-scale*nbg

    n0, n1 = net(before), net(after)
    eff = n1/n0 if n0 > 0 else float("nan")
    err = np.sqrt(max(eff*(1-eff), 0)/n0) if n0 > 0 else float("nan")
    return {"signal_before": n0, "signal_after": n1,
            "efficiency": float(eff), "approx_error": float(err)}
