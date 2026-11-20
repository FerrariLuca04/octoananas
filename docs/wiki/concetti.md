# Modello dei dati e responsabilità delle API

Questa sezione presenta i tipi pubblici e le regole che determinano l'ambito delle operazioni. Per le firme complete consultare il [riferimento API](API.md).

## 1. Oggetti e flusso dei dati

```text
file ROOT
  └─ RootFile
       ├─ Hist1D / Hist2D / RootGraph  (oggetti ROOT già aggregati)
       └─ EventDataset                (gruppo di TTree con entries uguali)
            ├─ CutFlow                (registro di maschere nominate)
            └─ EventView              (selezione materializzabile)
                 └─ PlotResult        (figura e dati del grafico)

EventDataset / EventView / DataFrame
  └─ Analysis → AnalysisResult         (trasformazioni e selezioni in sequenza)
```

| Tipo | Si ottiene tramite | Responsabilità | Risultato usuale |
|---|---|---|---|
| `RootFile` | `oa.open(path)` | Inventario ROOT, lettura di oggetti, gruppi di TTree | `root.dataset()`, `root.hist()` |
| `EventDataset` | `root.dataset()` | Tabella unificata, colonne derivate e registro tagli | `data.select()`, `data.hist()` |
| `EventView` | `data.select(...)`, `data.view()` | Sottoinsieme con maschera fissata alla creazione | `view.data`, `view.hist()` |
| `CutFlow` | `data.cutflow` | Tagli nominati, maschere cumulative e rendicontazione | `cutflow.mask()`, `cutflow.table()` |
| `PlotResult` | `data.hist(...)`, `fit.plot(...)` | Figura, assi e risultati numerici grafici | `plot.save()`, `plot.ax` |
| `Analysis` | `oa.Analysis(data)` | Definizione ordinata di operazioni | `analysis.run()` |
| `AnalysisResult` | `analysis.run()` | Dati trasformati, selezione finale e modelli | `result.selected`, `result.save_events()` |

## 2. Corrispondenza fra TTree

I TTree con il **medesimo numero di entries**, presenti **nello stesso file**, vengono raggruppati per posizione. Ogni colonna mantiene il prefisso del TTree: `baseline.RMS`, `module.issignal`, `optimumfilter.amplitude`. L'entry con indice `i` corrisponde all'entry `i` degli altri TTree del gruppo.

Il metodo non controlla timestamp o identificatori univoci. Il presupposto di allineamento è adatto ai file Octopus che rispettano tale convenzione; non è una garanzia generica per qualunque file ROOT. I gruppi con numeri differenti di entries restano distinti.

Per ogni gruppo esiste un `EventDataset`. I branch non scalari non fanno parte delle colonne supportate dal lettore standard. Consulta [Lettura ROOT](lettura-root.md).

## 3. Stato delle selezioni

Le operazioni sui dati seguono regole differenti a seconda dell'interfaccia.

| Interfaccia | Ambito | Modifica `EventDataset`? | Risultato |
|---|---|---|---|
| `data.add_cut(nome, condizione)` | Registro dei tagli del dataset | **Sì**, aggiorna il CutFlow | Lo stesso `EventDataset` |
| `data.drop_cut(nome)` | Registro dei tagli del dataset | **Sì**, rimuove il taglio | Lo stesso `EventDataset` |
| `data.select(condizione)` | Nuova selezione a partire dai tagli correnti | No | Nuovo `EventView` |
| `view.select(condizione)` | Nuova selezione ristretta alla vista | No | Nuovo `EventView` |
| `data.view(include_defaults=False)` | Tutte le entries, senza tagli registrati | No | Nuovo `EventView` |
| `data.hist(..., cut=condizione)` | Soltanto quel grafico | No | `PlotResult` |
| `data.with_column(nome, espressione)` | Dataset derivato | Non modifica il dataset di origine | Nuovo `EventDataset` |
| `analysis.add_cut(...)` | Procedura ancora da eseguire | No | Lo stesso `Analysis` |

`data.df` contiene la tabella completa. `data.selected` materializza la selezione corrente del CutFlow. `data.eval(...)` valuta su tutte le entries, anche su quelle escluse. Un `EventView` conserva un riferimento ai dati e una **copia della maschera**: i tagli registrati successivamente non aggiornano retroattivamente la vista.

## 4. Criteri di scelta dell'interfaccia

La distinzione non riguarda il tipo di condizione, che può essere identica, ma **la durata e l'effetto** della selezione:

- **`select()`** crea una popolazione da usare o confrontare, senza modificare la selezione comune del dataset. È appropriato per analisi esplorative e confronti fra sottoinsiemi.
- **`add_cut()`** registra un criterio nominato che incide su tutte le operazioni successive del dataset che usano la selezione attiva. È appropriato per selezioni cumulative controllate dal CutFlow.
- **`cut=` nei metodi grafici** limita una singola rappresentazione. È appropriato se il criterio non deve persistere oltre il grafico corrente.
- **`Analysis`** coordina anche trasformazioni e modelli, non soltanto maschere; permette di specificare l'ordine dei calcoli e produrre un risultato separato.

Esempio dell'ambito delle operazioni:

```python
# Il registro è comune ai grafici creati successivamente dal dataset.
data.add_cut("validi", "module.good")

# La vista aggiunge una condizione senza registrarla nel CutFlow.
segnali = data.select("module.issignal")

# Il filtro 'cut' riguarda esclusivamente il grafico corrente.
plot = segnali.hist("baseline.RMS", cut="baseline.RMS < 0.01")
plot.close()

print(data.cutflow.labels)   # include i tagli automatici e 'validi'
```

I nomi dei tagli mostrati dipendono dalla configurazione. Registrare con un nome già presente **sostituisce** il taglio senza spostarlo nella sequenza. I dettagli e gli esempi N-1 sono in [Espressioni e selezioni](tagli.md).

## 5. Materializzazione e gestione delle risorse

`root.dataset()` è lazy rispetto al caricamento degli eventi. L'accesso a `data.df`, `data.columns` o la costruzione di un grafico può avviare la lettura delle colonne. I dati caricati rimangono in memoria come pandas DataFrame.

Usa preferibilmente il contesto `with oa.open(...) as root`: il file viene chiuso al termine del blocco. Materializza il dataset prima di chiudere il file se intendi utilizzarlo dopo. Gli istogrammi ROOT già aggregati si leggono direttamente da `RootFile`, senza costruire un dataset.

## 6. Risultati grafici e numerici

Le funzioni di disegno restituiscono `PlotResult`, non l'immagine salvata su disco. `plot.fig` e `plot.ax` permettono ulteriori personalizzazioni Matplotlib; `plot.save(path)` salva la figura. I contenuti numerici disponibili si trovano in `plot.counts` e `plot.edges` per gli istogrammi. La [guida ai grafici](grafici.md) descrive le differenze tra calcolo dei bin e limiti degli assi.
