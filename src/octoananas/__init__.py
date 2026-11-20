"""Octoananas: analisi e grafici ROOT in puro Python, senza Jupyter."""

from .root import open_root, RootFile
from .octopus import find_processed, toml_select_inside
from .config import Settings, configure, get_settings, reset_settings
from .dataset import EventDataset, EventView
from .cuts import CutFlow, quality_mask, outside_intervals, live_time, suggest_bad_intervals
from .expressions import evaluate, as_mask, referenced_branches
from .histograms import Hist1D, Hist2D, RootGraph
from .plotting import PlotResult, set_style, STYLE
from .fitting import fit_hist, FitResult, suggest_peaks, MODEL_PARAMS, gauss_pdf
from .calibration import Calibration, fit_calibration, fit_resolution_curve, peak_cut_efficiency
from .signals import (add_pileup_column, robust_sigma, Stabilization, fit_stabilization,
                      BandCut, fit_band, expected_of_resolution, plot_average_pulse,
                      plot_noise_spectrum)
from .pipeline import Analysis, AnalysisResult

__version__ = "0.1.0"
open = open_root

__all__ = [
    "open", "open_root", "RootFile", "find_processed", "toml_select_inside", "Settings", "configure", "get_settings", "reset_settings",
    "EventDataset", "EventView", "CutFlow", "quality_mask", "outside_intervals", "live_time",
    "suggest_bad_intervals", "evaluate", "as_mask", "referenced_branches", "Hist1D", "Hist2D",
    "RootGraph", "PlotResult", "set_style", "STYLE", "fit_hist", "FitResult", "suggest_peaks",
    "MODEL_PARAMS", "gauss_pdf", "Calibration", "fit_calibration", "fit_resolution_curve",
    "peak_cut_efficiency", "add_pileup_column", "robust_sigma", "Stabilization",
    "fit_stabilization", "BandCut", "fit_band", "expected_of_resolution",
    "plot_average_pulse", "plot_noise_spectrum", "Analysis", "AnalysisResult",
]
