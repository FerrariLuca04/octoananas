# Pipeline: eseguire un'analisi in passi riproducibili

Una **pipeline** descrive una sequenza ordinata di operazioni: tagli, calcolo di nuove colonne, stabilizzazione e calibrazione. È utile quando una procedura deve essere eseguita su più run o quando vuoi ricordare precisamente quale trasformazione hai applicato.

## 1. Esempio completo

```python
import octoananas as oa

with oa.open("dati/misura.root") as root:
    data = root.dataset()

    analysis = oa.Analysis(data)
    analysis.add_cut("segnali", "module.issignal")
    analysis.add_cut("RMS", "baseline.RMS < 0.01")
    analysis.add_column("rise_ms", "risetime.risetime * 1000")

    result = analysis.run()

    print(result.table().to_string(index=False))
    plot = result.draw("rise_ms", bins=80)
    plot.save("results/rise_time.png")
    plot.close()

    result.save_events("results/eventi.csv")
    result.save_summary("results/risultato.json")
    analysis.save_recipe("results/ricetta.json")
```

**Che cosa succede, in ordine?**

1. `oa.Analysis(data)` registra la sorgente. Non esegue ancora i passi.
2. Ogni `add_*` aggiunge un'operazione alla lista, nell'ordine scritto.
3. `analysis.run()` crea un **DataFrame di lavoro indipendente** e applica le operazioni.
4. `result` conserva dati elaborati, tagli e modelli. I dati nel file ROOT non vengono modificati.
5. Il grafico e i file di output utilizzano la selezione finale.

Il valore `0.01` è dimostrativo e deve essere scelto in base ai dati reali.

## 2. La classe `Analysis`

**Firma:** `oa.Analysis(source)`.

| Parametro | Tipo ammesso | Spiegazione |
|---|---|---|
| `source` | `EventDataset`, `EventView`, `pandas.DataFrame` | Origine delle entries. Se è un dataset o una vista, la pipeline parte dalla relativa selezione; con un DataFrame parte da tutte le righe. |

### Tutti i metodi principali

| Metodo | Input | Output e comportamento |
|---|---|---|
| `add_cut(name, condition)` | Nome e condizione ROOT-like, array o funzione `f(df)` | Registra un taglio. **Non elimina subito righe**. Le condizioni possono utilizzare colonne create da passi precedenti. |
| `add_column(name, expression)` | Nome e formula ROOT-like, array oppure funzione `f(df)` | Registra una colonna derivata. Viene calcolata su tutte le righe al momento dell'esecuzione. |
| `add_stabilization(name, *, amplitude, reference, select, method="baseline", **kwargs)` | Nome colonna di output, colonna ampiezza, riferimento baseline/tempo, selezione della riga, opzioni del fit | Registra la stima di una stabilizzazione e l'aggiunta della colonna corretta. |
| `add_calibration(name, *, amplitude, calibration)` | Nome colonna energia, espressione di ampiezza, oggetto `Calibration` | Registra la conversione ampiezza → energia. |
| `run()` | Nessuno | Esegue i passi nell'ordine definito e restituisce `AnalysisResult`. |
| `save_recipe(path)` | Percorso `.json` | Salva una descrizione dei passi serializzabili; **non** salva un programma Python eseguibile. |

I metodi `add_*` restituiscono la stessa `Analysis`, permettendo la scrittura concatenata:

```python
analysis = (oa.Analysis(data)
            .add_cut("segnali", "module.issignal")
            .add_column("rise_ms", "risetime.risetime * 1000"))
```

### Significato dei parametri della stabilizzazione in pipeline

```python
analysis.add_stabilization(
    "amp_stab",                            # nome della nuova colonna
    amplitude="optimumfilter.amplitude",   # ampiezza di partenza
    reference="baseline.baseline",         # variabile rispetto a cui correggere
    select="optimumfilter.amplitude > 0.1 && optimumfilter.amplitude < 0.2",
    method="baseline",                     # stabilizzazione in funzione della baseline
    deg=1,                                  # parametro inoltrato a fit_stabilization
    nsigma=3,
)
```

- `select` sceglie gli eventi della **riga di riferimento** per stimare la correzione; è combinato con i tagli già registrati prima di questo passo.
- `reference` è la variabile X della deriva: di solito `baseline.baseline` oppure un tempo.
- I parametri come `deg`, `nsigma`, `n_iter` ed `events_per_node` vengono passati alla funzione `oa.fit_stabilization`, descritta in [Analisi fisica](analisi.md).
- Per fare una calibrazione in pipeline devi prima ottenere un modello `Calibration` usando `oa.fit_calibration(...)`.

## 3. La classe `AnalysisResult`

Dopo `result = analysis.run()`, l'oggetto espone:

| Proprietà / metodo | Tipo restituito | Contenuto |
|---|---|---|
| `result.df` | DataFrame | **Tutte le entries** del DataFrame elaborato, comprese quelle scartate dai tagli. Include colonne derivate. |
| `result.selected` | DataFrame | Entries che passano tutti i tagli finali. |
| `result.cutflow` | CutFlow | Registro dei tagli e maschere della pipeline. |
| `result.models` | dizionario | Modelli di stabilizzazione e calibrazione costruiti/applicati. |
| `result.table()` | DataFrame | Conteggi e percentuali per ogni taglio. |
| `result.dataset()` | EventDataset | Nuovo dataset con colonne derivate e **selezione finale** applicata come taglio `pipeline`. |
| `result.draw(expression, **kwargs)` | PlotResult | Grafico sugli eventi selezionati, con la sintassi di `data.draw`. |
| `result.save_events(path)` | Path | Esporta solo gli eventi selezionati. |
| `result.save_summary(path)` | Path | JSON con conteggi, tabella CutFlow e informazioni essenziali sui modelli. |

Non confondere `result.df` con `result.selected`: il primo serve quando vuoi conservare tutte le entries insieme ai valori derivati; il secondo serve quando vuoi esportare **solo gli eventi che sopravvivono ai tagli**.

## 4. Salvare gli eventi

`result.save_events(path)` usa l'estensione del percorso per scegliere il formato:

| Estensione | Formato | Note |
|---|---|---|
| `.csv` | Testo CSV | Leggibile con molti programmi, ma può essere voluminoso. |
| `.parquet` | Parquet | Compresso e tipizzato; richiede `pyarrow` o `fastparquet` installato. |
| `.pkl` / `.pickle` | Pickle pandas | Formato Python. Carica file pickle soltanto da fonti affidabili. |

Le cartelle di output vengono create se mancano. Per JSON, `result.save_summary("results/riepilogo.json")` salva il risultato numerico sintetico, non l'intero DataFrame.

## 5. Ricetta JSON: cosa fa e cosa NON fa

`analysis.save_recipe("results/ricetta.json")` crea un documento JSON che descrive le operazioni, comprese le espressioni e gli eventuali coefficienti di una calibrazione.

**Non è presente nella versione 0.1 un esecutore di ricette JSON.** Quindi salvare la ricetta **non significa poter eseguire** in seguito `load_recipe(...)`: quel metodo non è implementato. Per riprodurre un'analisi riesegui lo script `.py` che costruisce la pipeline.

Le condizioni o colonne definite tramite funzioni Python (`lambda`, `def`) e gli array non sono rappresentabili automaticamente nella ricetta e provocano un errore in `save_recipe`. Per ricette serializzabili, preferisci espressioni testuali.

## 6. Interazione con dataset e selezioni

Il registro `CutFlow` del dataset rappresenta lo stato delle selezioni utilizzate nelle analisi dirette. Una `EventView` consente di utilizzare una popolazione già delimitata come sorgente di una procedura. `Analysis` registra invece un programma di passi, inclusi la creazione di colonne e i modelli; `AnalysisResult` conserva lo stato dopo l'esecuzione. La pipeline non sostituisce il CutFlow: ne costruisce uno per la propria sequenza di tagli.

Per gli script da eseguire direttamente in shell, consulta [Comandi da terminale](terminale.md).
