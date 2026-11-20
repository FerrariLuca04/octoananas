"""Pipeline esplicite e riproducibili per trasformazioni e selezioni."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .calibration import Calibration
from .cuts import CutFlow
from .dataset import EventDataset, EventView
from .expressions import evaluate, as_mask
from .signals import fit_stabilization


@dataclass
class AnalysisResult:
    """Risultato di una pipeline; dati originali non modificati."""

    df: pd.DataFrame
    cutflow: CutFlow
    models: dict = field(default_factory=dict)

    @property
    def selected(self) -> pd.DataFrame:
        """Eventi sopravvissuti a tutti i tagli."""
        return self.cutflow.df_sel

    def table(self) -> pd.DataFrame:
        """Tabella degli eventi rimasti dopo ciascun taglio."""
        return self.cutflow.table()

    def dataset(self) -> EventDataset:
        """Dataset con le colonne derivate e il taglio finale."""
        data = EventDataset.from_dataframe(self.df)
        data.add_cut("pipeline", self.cutflow.mask())
        return data

    def draw(self, expression: str, **kwargs):
        """Grafico sui soli eventi selezionati dalla pipeline."""
        return self.dataset().draw(expression, **kwargs)

    def save_events(self, path) -> Path:
        """Salva gli eventi selezionati in CSV, Parquet o pickle.

        Parquet richiede un motore aggiuntivo (pyarrow o fastparquet).
        """
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix.lower() == ".csv":
            self.selected.to_csv(path, index=False)
        elif path.suffix.lower() == ".parquet":
            self.selected.to_parquet(path, index=False)
        elif path.suffix.lower() in (".pickle", ".pkl"):
            self.selected.to_pickle(path)
        else:
            raise ValueError("Estensione ammessa: .csv, .parquet, .pkl")
        return path

    def save_summary(self, path) -> Path:
        """Salva in JSON il CutFlow e i parametri di calibrazione/stabilizzazione."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        models = {}
        for name, model in self.models.items():
            if isinstance(model, Calibration):
                models[name] = {"kind": "calibration", "model": model.model,
                                "params": model.params, "errors": model.errors}
            else:
                models[name] = {"kind": "stabilization", "method": model.method,
                                "x_ref": model.x_ref, "amp_ref": model.amp_ref}
        payload = {"entries": len(self.df), "selected": len(self.selected),
                   "cutflow": self.table().to_dict(orient="records"), "models": models}
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False, default=float), encoding="utf-8")
        return path


class Analysis:
    """Sequenza di operazioni applicata in ordine a una sorgente di eventi.

    Utilizzo:

        analysis = Analysis(dataset)
        analysis.add_cut("signal", "module.issignal")
        analysis.add_column("amp_ms", "risetime.risetime*1000")
        result = analysis.run()

    La sorgente conserva i dati originali; ad ogni esecuzione si crea un
    DataFrame di lavoro indipendente. I tagli possono dipendere da colonne
    aggiunte ai passi precedenti. Le funzioni anonime sono ammesse, ma il
    relativo codice non è serializzabile in una ricetta JSON.
    """

    def __init__(self, source: EventDataset | EventView | pd.DataFrame):
        if not isinstance(source, (EventDataset, EventView, pd.DataFrame)):
            raise TypeError("source deve essere EventDataset, EventView o DataFrame")
        self.source = source
        self.steps: list[dict[str, Any]] = []

    def add_cut(self, name: str, condition) -> "Analysis":
        """Aggiunge o sostituisce un taglio: stringa ROOT-like, maschera o funzione(df)."""
        self.steps.append({"kind": "cut", "name": name, "condition": condition})
        return self

    def add_column(self, name: str, expression) -> "Analysis":
        """Definisce una colonna derivata da espressione o funzione(df)."""
        self.steps.append({"kind": "column", "name": name, "expression": expression})
        return self

    def add_stabilization(self, name: str, *, amplitude: str, reference: str,
                          select: str, method="baseline", **kwargs) -> "Analysis":
        """Fitta la deriva e aggiunge la colonna stabilizzata ``name``.

        ``amplitude``: colonna di ampiezza; ``reference``: baseline o tempo;
        ``select``: condizione che seleziona gli eventi della riga di riferimento.
        I parametri aggiuntivi vengono inoltrati a ``fit_stabilization``.
        """
        self.steps.append({"kind": "stabilization", "name": name, "amplitude": amplitude,
                           "reference": reference, "select": select,
                           "method": method, "kwargs": kwargs})
        return self

    def add_calibration(self, name: str, *, amplitude: str,
                        calibration: Calibration) -> "Analysis":
        """Converte un ramo di ampiezza in energia usando una Calibration."""
        self.steps.append({"kind": "calibration", "name": name, "amplitude": amplitude,
                           "calibration": calibration})
        return self

    def run(self) -> AnalysisResult:
        """Esegue tutte le operazioni in ordine e restituisce AnalysisResult."""
        if isinstance(self.source, EventView):
            frame = self.source.source.df.copy()
            base = self.source.mask
        elif isinstance(self.source, EventDataset):
            frame = self.source.df.copy()
            base = self.source.cutflow.mask()
        else:
            frame = self.source.copy()
            base = np.ones(len(frame), bool)
        cuts = CutFlow(frame, "pipeline")
        cuts.add("selezione_iniziale", base)
        models = {}
        for step in self.steps:
            name = step["name"]
            kind = step["kind"]
            if kind == "cut":
                condition = step["condition"]
                raw = condition(frame) if callable(condition) else condition
                cuts.add(name, raw)
            elif kind == "column":
                expression = step["expression"]
                values = expression(frame) if callable(expression) else evaluate(frame, expression)
                if np.asarray(values).shape != (len(frame),):
                    raise ValueError(f"La colonna '{name}' non corrisponde al numero di eventi")
                frame[name] = values
            elif kind == "stabilization":
                ref = evaluate(frame, step["reference"])
                amp = evaluate(frame, step["amplitude"])
                selection = cuts.mask() & as_mask(evaluate(frame, step["select"]))
                model = fit_stabilization(ref, amp, selection, method=step["method"], **step["kwargs"])
                frame[name] = model.apply(amp, ref)
                models[name] = model
            elif kind == "calibration":
                frame[name] = step["calibration"](evaluate(frame, step["amplitude"]))
                models[name] = step["calibration"]
            else:
                raise ValueError(f"Passo sconosciuto: {kind}")
        return AnalysisResult(frame, cuts, models)

    def save_recipe(self, path) -> Path:
        """Salva una ricetta JSON con passi riproducibili basati su espressioni.

        Le funzioni Python e le maschere array non si possono serializzare in
        questa modalità e provocano un errore. Il modello di calibrazione viene
        registrato tramite il nome e i coefficienti.
        """
        serializable = []
        for step in self.steps:
            data = step.copy()
            if "condition" in data and not isinstance(data["condition"], str):
                raise ValueError("Le condizioni callable/array non sono serializzabili come ricetta")
            if "expression" in data and not isinstance(data["expression"], str):
                raise ValueError("Le colonne callable non sono serializzabili come ricetta")
            if "calibration" in data:
                cal = data.pop("calibration")
                data["calibration"] = {"model": cal.model, "params": cal.params}
            serializable.append(data)
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"version": 1, "steps": serializable}, indent=2,
                                   ensure_ascii=False), encoding="utf-8")
        return path
