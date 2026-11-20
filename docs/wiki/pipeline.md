# Pipeline, esportazione e applicazioni da terminale

## Analisi riproducibili

```python
import octoananas as oa

with oa.open("Processed_run.root") as root:
    data = root.dataset()
    analysis = oa.Analysis(data)
    analysis.add_cut("segnali", "module.issignal")
    analysis.add_cut("rms", "baseline.RMS < 0.01")
    analysis.add_column("rise_ms", "risetime.risetime*1000")
    result = analysis.run()

    print(result.table())
    result.draw("rise_ms", bins=80).save("results/rise_ms.png")
    result.save_events("results/segnali.csv")
    result.save_summary("results/analisi.json")
    analysis.save_recipe("results/ricetta.json")
```

`Analysis(source)` accetta un `EventDataset`, una `EventView` o un DataFrame. I passaggi vengono registrati in ordine e applicati solo con `.run()`. L'analisi crea un DataFrame di lavoro indipendente: non modifica le colonne originali del file ROOT.

### Metodi di `Analysis`

| Metodo | Parametri | Effetto |
|---|---|---|
| `add_cut(name, condition)` | nome + espressione, maschera o funzione(df) | Filtra logicamente gli eventi; i tagli possono usare colonne definite prima |
| `add_column(name, expression)` | nome + formula o funzione(df) | Aggiunge una colonna derivata |
| `add_stabilization(name, *, amplitude, reference, select, method="baseline", **kwargs)` | colonna d'uscita, ramo ampiezza, ramo baseline/tempo, condizione sulla riga di riferimento, parametri di `fit_stabilization` | Stima e applica la correzione; salva il modello nel risultato |
| `add_calibration(name, *, amplitude, calibration)` | nome della colonna energia, branch di ampiezza, oggetto `Calibration` | Converte ampiezza in energia |
| `run()` | — | Esegue in ordine e restituisce `AnalysisResult` |
| `save_recipe(path)` | percorso JSON | Esporta i passi e i coefficienti di calibrazione, ma non il codice di funzioni Python fornite dall'utente |

Un taglio `add_cut` registra solo la maschera, senza cancellare gli eventi dal DataFrame di lavoro. I passi di stabilizzazione usano anche la maschera cumulativa precedente. I parametri specifici di `fit_stabilization` (come `deg`, `nsigma` e `events_per_node`) si passano alla pipeline con `**kwargs`.

### `AnalysisResult`

`result.df` contiene il DataFrame elaborato con tutti gli eventi; `result.selected` contiene il sottoinsieme selezionato; `result.cutflow` è l'oggetto con i contatori; `result.models` conserva calibrazioni e stabilizzazioni.

| Metodo | Parametri | Risultato |
|---|---|---|
| `table()` | — | Riepilogo dei tagli, con frazioni di eventi sopravvissuti |
| `dataset()` | — | Nuovo EventDataset con le colonne elaborate e il taglio finale |
| `draw(expression, **kwargs)` | sintassi ROOT-like e impostazioni grafiche | Plot sugli eventi finali |
| `save_events(path)` | `.csv`, `.parquet` o `.pkl` | Salva eventi selezionati; Parquet richiede pyarrow/fastparquet |
| `save_summary(path)` | JSON | Salva conteggi, CutFlow e parametri principali dei modelli |

Una ricetta JSON salvata con `save_recipe` è una descrizione dei passi, non uno script eseguibile. Per riprodurre un'analisi eseguire lo script Python che costruisce e lancia l'oggetto `Analysis` oppure implementare un lettore delle ricette. Questa distinzione evita di trattare una serializzazione come codice eseguibile.

## Esplorazione in terminale

```bash
python -m octoananas inspect /percorso/Processed_run.root --branches
python -m octoananas plot /percorso/Processed_run.root \
  'baseline.RMS:optimumfilter.amplitude' --kind hist2d --logz \
  --cut 'module.issignal' --bins 100 --save results/scatter2d.png
```

`octoananas` e `python -m octoananas` equivalgono. `inspect` richiede il percorso del file, e accetta `--branches`. `plot` richiede file ed espressione, e accetta `--group <numero_entries>`, `--cut`, `--kind`, `--bins`, `--logx`, `--logy`, `--logz` (hist2d), `--raw`, `--title`, `--save <file>` e `--show`. Per un plot 2D con `--kind auto`, viene scelto uno scatter; per una heatmap specificare `--kind hist2d`.

## Test e collaborazione

```bash
python -m pytest -q
OCTOANANAS_SAMPLE_ROOT=/percorso/file.root python -m pytest -rs
```

I test unitari utilizzano dataset sintetici, Matplotlib Agg e un backend ROOT simulato per verificare anche il raggruppamento di TTree di lunghezza diversa. Il test con il ROOT reale richiede l'installazione di `uproot` e il percorso di esempio. Il progetto è estensibile aggiungendo moduli e test nei percorsi `src/octoananas/` e `tests/`, aggiornando la Wiki.
