# Selezione degli eventi e CutFlow

## Sintassi delle espressioni

`oa.evaluate(df, expr)` interpreta un sottoinsieme sicuro delle espressioni ROOT-like. Non chiama `eval()` di Python e non permette accesso arbitrario a funzioni/metodi.

| Operazione | Esempio |
|---|---|
| Branch | `baseline.RMS` |
| Aritmetica | `risetime.risetime * 1000` |
| Confronti | `0 < optimumfilter.amplitude < 10` |
| AND, OR, NOT | `module.good && !module.isnoise` |
| Booleani Python | `module.good and baseline.RMS < 0.1` |
| Funzioni matematiche | `sqrt`, `abs`, `log`, `log10`, `exp`, `sin`, `cos`, `tan`, `arcsin`, `arctan`, `arctan2`, `floor`, `ceil`, `minimum`, `maximum`, `where`, `clip`, `isfinite`, `isnan`, `pow` |
| Alias ROOT | `TMath::Abs`, `TMath::Sqrt`, `TMath::Power`, `fabs` |
| Potenza | `optimumfilter.amplitude ** 2` |

Sono supportati anche `sinh`, `cosh`, `tanh`, `arccos`. Una stringa vuota o `None` equivale a tutte le entries. Le espressioni possono essere colonne direttamente, o array compatibili con la lunghezza del DataFrame. **Non usare `^` per la potenza:** in Python non è l'operatore di elevamento; usare `**`.

```python
m = oa.evaluate(data.df, "module.issignal && baseline.RMS < 0.01")
amp = oa.evaluate(data.df, "optimumfilter.amplitude * 1000")
```

`oa.as_mask(result)` converte un array numerico in booleano: zero, NaN e valori infiniti non passano; i valori finiti diversi da zero passano. `oa.referenced_branches(expression)` restituisce i nomi richiesti da un'espressione.

## `EventDataset`

`EventDataset.from_dataframe(frame, default_cuts=None)` permette analisi anche senza ROOT. I suoi metodi sono:

| Metodo / proprietà | Parametri principali | Risultato |
|---|---|---|
| `.df`, `.raw` | — | Tutti gli eventi, senza filtri |
| `.columns` | — | Elenco delle colonne caricate |
| `.cutflow` | — | Oggetto CutFlow dei tagli attivi |
| `.add_cut(name, condition)` | nome, espressione/array | Registra un taglio nel dataset |
| `.drop_cut(name)` | nome | Rimuove un taglio |
| `.view(include_defaults=True)` | flag | Vista sui tagli attivi o su tutti gli eventi |
| `.select(condition, include_defaults=True)` | stringa/array | Vista con un nuovo taglio; alias `.where()` |
| `.selected` | — | DataFrame materializzato degli eventi selezionati |
| `.eval(expression)` | stringa/array | Valuta su tutti gli eventi |
| `.with_column(name, expression)` | nome, formula/funzione(df) | Nuovo dataset con colonna derivata |
| `.draw`, `.hist`, `.scatter`, `.hist2d`, `.profile` | vedere Wiki grafici | Grafici con i tagli correnti |
| `.info()` | — | Dizionario numero entries, selezionate, colonne, tagli |

`EventView` espone `.source`, `.mask`, `.count`, `.data`, `.select()`, `.where()`, `.eval()` e gli stessi metodi grafici. La vista conserva una maschera e il riferimento all'originale; la proprietà `.data` materializza un sottoinsieme solo quando richiesta.

## `CutFlow`

```python
cuts = oa.CutFlow(data.df, "qualità")
cuts.add("segnale", "module.issignal")
cuts.add("baseline", "baseline.RMS < 0.01")
print(cuts.table())

maschera = cuts.mask()
senza_baseline = cuts.mask(exclude=["baseline"])
prima_baseline = cuts.mask(before="baseline")
```

| Metodo / proprietà | Parametri | Descrizione |
|---|---|---|
| `CutFlow(df, name="selezione")` | DataFrame, etichetta | Inizializza i tagli |
| `.add(name, condition)` | stringa, Series o array | Aggiunge/sostituisce un taglio; conserva la posizione originale |
| `.drop(name)` | nome | Rimuove il taglio |
| `.labels` | — | Ordine dei tagli |
| `.mask(until=None, exclude=(), before=None)` | nome/filtro di nomi | AND cumulativo, con inclusione/esclusione selettiva |
| `.df_sel` | — | Eventi selezionati |
| `.n` | — | Numero eventi selezionati |
| `.table()` | — | Eventi e percentuali rispetto al passo precedente e agli iniziali |

`until="nome"` include il taglio indicato e ferma la sequenza. `before="nome"` applica solo i tagli precedenti. `exclude=["nome"]` omette un taglio, utile per verifiche N-1.

## Funzioni di qualità

- `oa.quality_mask(df, *, adc_min=None, adc_max=None, tol=1e-3)` seleziona RMS positivi e, se indicati, eventi lontani dai limiti ADC. Non impone limiti ADC arbitrari.
- `oa.outside_intervals(t, intervals)` restituisce True fuori dagli intervalli chiusi `[(inizio, fine), ...]` in secondi.
- `oa.suggest_bad_intervals(t, bad, pad=120., gap=600.)` raggruppa eventi cattivi vicini meno di `gap` secondi e aggiunge `pad` secondi ai bordi.
- `oa.live_time(run_seconds, intervals)` sottrae dall'esposizione la durata dell'unione degli intervalli esclusi, senza contare due volte sovrapposizioni.

Tutte le funzioni sono utilizzabili direttamente su array NumPy, oltre che su colonne di DataFrame.
