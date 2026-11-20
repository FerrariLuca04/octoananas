# Espressioni, selezioni e tagli nominati

Una **condizione di selezione** identifica gli eventi ammessi in un calcolo. Octoananas non elimina le entries dal dataset sorgente: calcola maschere booleane, con un valore `True` o `False` per entry. La stessa condizione può avere effetti diversi in base all’interfaccia che la riceve.

## Ambito e semantica delle interfacce

| API | Applicazione della condizione | Persistenza | Valore restituito |
|---|---|---|---|
| `data.select(condition, include_defaults=True)` | AND tra tagli registrati e `condition` | Vista autonoma; non aggiorna il CutFlow | `EventView` |
| `data.add_cut(name, condition)` | Registra o sostituisce una maschera nominata | Permane nel dataset finché non viene rimossa/sostituita | Lo stesso `EventDataset` |
| `view.select(condition)` | AND con la maschera della vista esistente | Nuova vista, senza modificare la precedente | `EventView` |
| `data.hist(..., cut=condition)` | AND sul solo grafico corrente | Non persistente | `PlotResult` |
| `analysis.add_cut(name, condition)` | Inserisce un passo nella sequenza di analisi | Si applica quando viene eseguito `run()` | Lo stesso `Analysis` |

Le condizioni condividono il formato ma **non sono intercambiabili**: la scelta dipende dalla necessità di avere una selezione nominata e documentabile, un sottoinsieme indipendente oppure un filtro locale al grafico.

### Firme dei metodi di selezione

```text
data.select(condition, *, include_defaults=True)
data.view(*, include_defaults=True)
data.add_cut(name, condition)
data.drop_cut(name)
view.select(condition)
cutflow.add(name, condition)
cutflow.mask(*, until=None, exclude=(), before=None)
```

| Argomento | Tipo atteso | Significato |
|---|---|---|
| `condition` | Stringa ROOT-like, array booleano/numerico, o Series pandas | Definisce il criterio per una entry. Le maschere devono riferirsi allo stesso numero di entries del dataset. |
| `name` | `str` | Etichetta univoca del taglio nel CutFlow; utilizzare lo stesso nome sostituisce il criterio precedente. |
| `include_defaults` | `bool` (`True`) | In `data.select` e `data.view`, decide se usare **tutti** i tagli attualmente registrati. `False` non significa «solo senza module.good»: ignora l'intero CutFlow. |
| `until` | `str` o `None` | In `CutFlow.mask`, comprende i tagli fino al nome indicato, incluso. Un nome inesistente genera `KeyError`. |
| `before` | `str` o `None` | In `CutFlow.mask`, comprende solo i tagli che precedono il nome indicato, escludendolo. Un nome inesistente genera `KeyError`. |
| `exclude` | sequenza di stringhe | In `CutFlow.mask`, ignora alcuni nomi nell'AND finale, anche per studi N-1. |

Una vista creata prima di `data.add_cut` **non viene aggiornata** dalla nuova registrazione: conserva la propria maschera. Per usare i tagli correnti crea `data.view()` o `data.select(...)` nuovamente.

## 1. Scrivere una condizione

```python
"module.issignal && baseline.RMS < 0.01"
```

L'evento passa se è di segnale **e** la sua RMS è inferiore a `0.01`. Le due variabili possono appartenere a TTree diversi, purché si trovino nello stesso dataset (cioè nel gruppo con lo stesso numero di entries).

### Sintassi delle espressioni ROOT-like

| Operazione | Scrittura | Spiegazione |
|---|---|---|
| Leggere un branch | `baseline.RMS` | Valore della colonna per ogni entry. |
| Costante o calcolo | `risetime.risetime * 1000` | Moltiplica il tempo di salita per 1000. |
| Minore/maggiore | `baseline.RMS < 0.01` | True dove il valore è minore di 0.01. |
| Intervallo | `0 < optimumfilter.amplitude < 3` | Limite inferiore e superiore contemporaneamente. |
| Uguale | `module.isnoise == 1` | `==` confronta; `=` non è un confronto. |
| Diverso | `module.good != 0` | Vero quando il valore non è zero. |
| AND logico | `condizione1 && condizione2` | Devono essere vere entrambe. |
| OR logico | `condizione1 || condizione2` | Ne basta una. |
| NOT logico | `!module.isnoise` | Inverte vero/falso. |
| Potenza | `optimumfilter.amplitude ** 2` | Usa `**`, non `^`. |
| Valore assoluto | `abs(baselineslope.slope)` | Rimuove il segno del valore. |
| Funzione ROOT | `TMath::Sqrt(baseline.RMS)` | Alcuni alias ROOT sono riconosciuti. |

Le parentesi aiutano a rendere univoche le condizioni complesse:

```python
condizione = (
    "module.issignal && "
    "(baseline.RMS < 0.01 || optimumfilter.Chi2 < 1000)"
)
```

Sono disponibili funzioni matematiche come `abs`, `sqrt`, `log`, `log10`, `exp`, `sin`, `cos`, `tan`, `minimum`, `maximum`, `where`, `clip`, `isfinite`, `isnan`, `pow` e altre elencate in [API](API.md). Le espressioni vengono interpretate con un parser dedicato, non eseguono codice Python arbitrario.

**Attenzione:** `^` non indica la potenza; usa `**`. Le stringhe di selezione non contengono istruzioni Python come `df["colonna"]`; devi scrivere direttamente `nome_TTree.nome_branch`.

## 2. Valutare una formula senza applicare tagli

```python
import octoananas as oa

ampiezze = data.eval("optimumfilter.amplitude * 1000")
maschera = oa.evaluate(data.df, "module.issignal && baseline.RMS < 0.01")
```

- `data.eval(expression)` restituisce un array NumPy calcolato su **tutte** le entries, anche quelle che non passano i tagli del dataset.
- `oa.evaluate(df, expression)` esegue lo stesso calcolo su un DataFrame specificato.
- `oa.as_mask(values)` trasforma risultati numerici in valori booleani: zero, NaN e infiniti sono falsi; i numeri finiti diversi da zero sono veri.
- `oa.referenced_branches(expression)` estrae i branch citati nella stringa; serve anche a controllare se un taglio automatico può essere applicato.

## 3. Selezioni mediante `EventView`

`data.select(condition)` restituisce una **vista di eventi selezionati**. Non cambia i tagli del dataset originale e non cancella le sue righe.

```python
segnali = data.select("module.issignal")
puliti = segnali.select("baseline.RMS < 0.01")

print("Segnali:", segnali.count)
print("Segnali con RMS basso:", puliti.count)

plot = puliti.hist("optimumfilter.amplitude", bins=120)
plot.save("results/ampiezze_pulite.png")
plot.close()
```

`puliti` applica entrambe le condizioni (AND). `segnali` rimane invariata. `puliti.data` restituisce un DataFrame con le sole righe selezionate, mentre `puliti.mask` è la maschera booleana di dimensione pari al dataset originale.

### `EventView`: proprietà e metodi

| Nome | Input | Output | Quando usarlo |
|---|---|---|---|
| `.source` | — | `EventDataset` | Raggiungere i dati originali. |
| `.mask` | — | `ndarray` booleano | Riutilizzare la selezione in altri calcoli. |
| `.count` | — | `int` | Numero eventi nella vista. |
| `.data` | — | `DataFrame` | Lavorare sulle sole righe selezionate in pandas. |
| `.select(condition)` / `.where(condition)` | espressione/array | nuova `EventView` | Aggiungere una condizione temporanea in AND. |
| `.eval(expression)` | formula/array | `ndarray` selezionato | Calcolare un valore solo per le entries della vista. |
| `.hist`, `.scatter`, `.hist2d`, `.profile`, `.draw` | parametri dei grafici | `PlotResult` | Disegnare direttamente gli eventi selezionati. |

Quando crei `data.select(...)`, vengono considerati anche i tagli nominati già presenti nel `CutFlow`. Per ignorarli puoi partire da `data.view(include_defaults=False)`; **questa opzione ignora tutti i tagli attualmente registrati, non solo quello iniziale `module.good`**.

## 4. Registro dei tagli mediante `CutFlow`

Il `CutFlow` è il **registro dei tagli nominati**, in ordine. Permette di controllare quanti eventi sopravvivono a ogni passaggio. Si trova in `data.cutflow`.

```python
data.add_cut("segnali", "module.issignal")
data.add_cut("RMS", "baseline.RMS < 0.01")
data.add_cut("Chi2", "optimumfilter.Chi2 < 1000")

print(data.cutflow.table().to_string(index=False))
```

Supponiamo di partire da 1000 entries. Una tabella *illustrativa* potrebbe essere:

| taglio | eventi | % precedente | % iniziale |
|---|---:|---:|---:|
| inizio | 1000 | 100 | 100 |
| eventi_validi | 990 | 99 | 99 |
| segnali | 600 | 60.61 | 60 |
| RMS | 540 | 90 | 54 |
| Chi2 | 500 | 92.59 | 50 |

- **`eventi`**: entries che passano **tutti i tagli fino a quella riga**.
- **`% precedente`**: percentuale rispetto agli eventi sopravvissuti alla riga precedente.
- **`% iniziale`**: percentuale rispetto al numero totale di entries iniziali.
- L'ordine conta per la tabella, ma la selezione finale è un AND di tutte le maschere.

### Modificare e rimuovere tagli

```python
# Sostituisce il taglio RMS già esistente, mantenendone la posizione.
data.add_cut("RMS", "baseline.RMS < 0.005")

# Rimuove il taglio nominato Chi2.
data.drop_cut("Chi2")
```

**A differenza di `EventView`, `CutFlow` è modificabile.** Una vista già ottenuta mantiene la maschera fissata al momento della sua creazione; per applicare i nuovi tagli crea una nuova vista con `data.view()`.

## 5. La maschera finale, i tagli parziali e N-1

```python
cf = data.cutflow

finale = cf.mask()                  # tutti i tagli correnti
fino_a_rms = cf.mask(until="RMS")   # fino al taglio RMS, incluso
prima_di_rms = cf.mask(before="RMS")  # soltanto i precedenti
senza_rms = cf.mask(exclude=["RMS"]) # tutti tranne RMS
```

`mask()` restituisce un array booleano, non un DataFrame. Per trasformarlo in un DataFrame:

```python
selezione_senza_rms = data.df.loc[senza_rms]
```

Oppure in una vista, su cui usare i grafici:

```python
vista_n_meno_1 = oa.EventView(data, senza_rms)
plot = vista_n_meno_1.hist("baseline.RMS", bins=120)
plot.save("results/rms_nmeno1.png")
plot.close()
```

Lo studio **N-1** mostra la distribuzione di una variabile dopo aver applicato tutti gli altri tagli, ma non quello sulla variabile stessa. È utile per decidere se il taglio è adeguato e visualizzare ciò che eliminerebbe.

### Metodi `CutFlow`

| Metodo | Parametri | Effetto |
|---|---|---|
| `oa.CutFlow(df, name="selezione")` | DataFrame e nome facoltativo | Crea un nuovo registro di tagli. |
| `.add(name, condition)` | nome, espressione/maschera/Series | Aggiunge o sostituisce un taglio. |
| `.drop(name)` | nome | Elimina il taglio se presente. |
| `.labels` | nessuno | Nomi dei tagli nell'ordine corrente. |
| `.mask(until=None, exclude=(), before=None)` | inclusione/esclusione | Calcola la maschera AND desiderata. |
| `.df_sel` | nessuno | DataFrame delle entries selezionate. |
| `.n` | nessuno | Conteggio finale. |
| `.table()` | nessuno | Tabella degli eventi sopravvissuti. |

## 6. Maschere di qualità e intervalli temporali

| Funzione | Parametri | Risultato |
|---|---|---|
| `oa.quality_mask(df, adc_min=None, adc_max=None, tol=1e-3)` | DataFrame, eventuali limiti ADC, margine | True per eventi con RMS valida e, se disponibili e richiesti, valori non saturati. |
| `oa.outside_intervals(t, intervals)` | tempi e coppie `(inizio, fine)` | True per eventi fuori dagli intervalli esclusi (estremi inclusi nell'esclusione). |
| `oa.suggest_bad_intervals(t, bad, pad=120., gap=600.)` | tempi, maschera bad, margini [s] | Lista di intervalli proposti per episodi di eventi problematici. |
| `oa.live_time(run_seconds, intervals)` | durata totale e intervalli esclusi [s] | Durata utile in secondi, senza contare due volte gli intervalli sovrapposti. |

Esempio con saturazione ADC, scegliendo **esplicitamente** i limiti dell'hardware:

```python
qualita = oa.quality_mask(data.df, adc_min=-10, adc_max=10)
data.add_cut("qualita_adc", qualita)
```

I limiti `-10` e `10` sono solo illustrativi: non usarli senza verificare il tuo sistema di acquisizione. `quality_mask` ignora i campi assenti, quindi controlla che i branch attesi esistano prima di considerare la verifica completa.

## 7. Scopo del registro rispetto alle pipeline

`CutFlow` gestisce **solo maschere di selezione e conteggi**. `Analysis` può registrare anche trasformazioni (nuove colonne), stabilizzazione e calibrazione, ed eseguire le operazioni in ordine. La descrizione completa è in [Pipeline](pipeline.md).
