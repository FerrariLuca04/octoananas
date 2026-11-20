# Funzioni di analisi fisica

Le funzioni di questa pagina ricevono **array NumPy**, colonne pandas, istogrammi ROOT o oggetti Octoananas. Non sei obbligato a utilizzare una pipeline: puoi invocarle una alla volta da normali script `.py`.

**Importante:** tutti i numeri degli esempi (soglie, frequenze di campionamento, finestre, ampiezze) sono illustrativi. Prima di applicarli a una run reale controlla le unità e i parametri del sistema di acquisizione.

## 1. Fit di un picco: `oa.fit_hist`

Obiettivo: stimare posizione, larghezza, area, fondo e incertezze di un picco.

```python
import octoananas as oa

with oa.open("dati/misura.root") as root:
    data = root.dataset()
    ampiezze = data.select("module.issignal").eval("optimumfilter.amplitude")
    fit = oa.fit_hist(ampiezze, model="gauss_flat", bins=100,
                      range=(0.15, 0.27))
    print(fit.table())
    print("FWHM (valore, errore):", fit.fwhm())
    fig = fit.plot(xlabel="Ampiezza OF")
    fig.save("results/fit_ampiezza.png")
    fig.close()
```

**Firma:** `oa.fit_hist(x, *, model="gauss_flat", bins=80, range=None, p0=None, fixed=None, bounds=None)`.

| Parametro | Default | Spiegazione |
|---|---|---|
| `x` | obbligatorio | Array con i valori degli eventi **oppure** `Hist1D` già costruito. |
| `model` | `"gauss_flat"` | Modello statistico; vedere tabella seguente. |
| `bins` | `80` | Numero di bin oppure bordi espliciti; non viene utilizzato se `x` è già un `Hist1D`. |
| `range` | `None` | Intervallo `(min, max)` del fit. Con array grezzi costruisce i bin in quell'intervallo; con `Hist1D` include soltanto i bin **interamente contenuti**. |
| `p0` | `None` | Dizionario di valori iniziali, per esempio `{"mu": 0.2, "sigma": 0.01}`. Gli altri vengono stimati automaticamente. |
| `fixed` | `None` | Parametri da tenere fissi, per esempio `{"mu": 0.2}`. L'errore di un parametro fissato viene riportato come zero. |
| `bounds` | `None` | Vincoli specifici sui parametri, per esempio `{"sigma": (0.001, 0.02)}`. |

**Restituisce:** `FitResult`, un oggetto con parametri, incertezze, matrice di covarianza e grafico del fit. Il modello usa una likelihood per conteggi di Poisson (deviance di Baker–Cousins). Non utilizzare istogrammi con conteggi negativi o senza eventi.

### Modelli disponibili

| `model` | Descrizione | Parametri |
|---|---|---|
| `gauss` | Gaussiana senza fondo | `N`, `mu`, `sigma` |
| `gauss_flat` | Gaussiana e fondo costante | `N`, `mu`, `sigma`, `B` |
| `gauss_lin` | Gaussiana e fondo lineare | `N`, `mu`, `sigma`, `B`, `B1` |
| `gauss_step` | Gaussiana e gradino sotto il picco | `N`, `mu`, `sigma`, `B`, `S` |
| `cb` | Crystal Ball con coda a sinistra | `N`, `mu`, `sigma`, `alpha`, `n`, `B` |
| `dcb` | Crystal Ball con code a sinistra e destra | `N`, `mu`, `sigma`, `alphaL`, `nL`, `alphaR`, `nR`, `B` |
| `double_gauss` | Due gaussiane con una sola `sigma` condivisa | `N1`, `mu1`, `N2`, `mu2`, `sigma`, `B` |
| `gumbel` | Distribuzione Gumbel | `N`, `mu`, `sigma` |
| `gumbel_flat` | Gumbel con fondo costante | `N`, `mu`, `sigma`, `B` |

### Significato dei parametri fisici

- `mu` / `mu1` / `mu2`: posizione dei massimi (o parametri di posizione), nelle unità della variabile X.
- `sigma`: scala/larghezza caratteristica. Per una gaussiana rappresenta la deviazione standard; per altri modelli non coincide necessariamente con la deviazione standard globale.
- `N` / `N1` / `N2`: numero di eventi integrati nella componente di picco, non il valore massimo del bin.
- `B`: densità di fondo, in conteggi **per unità di X**.
- `B1`: variazione relativa del fondo lineare all'interno della finestra.
- `S`: ampiezza della componente a gradino del fondo.
- `alpha`, `n`: parametri che controllano l'inizio e la forma della coda Crystal Ball.

### `FitResult`: interpretare il risultato

| Attributo / metodo | Contenuto |
|---|---|
| `.model` | Nome del modello utilizzato. |
| `.params` | Dizionario `{parametro: valore}`. |
| `.errors` | Dizionario delle incertezze dei parametri liberi. |
| `.covariance` | Matrice di covarianza in un DataFrame. |
| `.chi2`, `.ndf`, `.pvalue` | Deviance, gradi di libertà e p-value stimato. |
| `.success`, `.message` | Esito e messaggio dell'ottimizzatore. Controllali sempre. |
| `.counts`, `.edges` | Conteggi e bordi dei bin utilizzati nel fit. |
| `.fixed` | Dizionario dei parametri fissati. |
| `fit["mu"]` | Accesso rapido al valore di `mu`. |
| `fit.err("mu")` | Incertezza di `mu`; zero se il parametro è fissato. |
| `fit.fwhm()` | Coppia `(FWHM, errore)`, per i modelli supportati. Per Gumbel solleva `ValueError`. |
| `fit.table()` | Tabella `parameter`, `value`, `error`, `fixed`. |
| `fit.expected_counts()` | Conteggi previsti dal modello in ciascun bin. |
| `fit.components(x)` | Tre array: densità totale, picco e fondo nei punti `x`. |
| `fit.plot(xlabel="x", title=None, logy=False, residuals=True, show_components=True, figsize=(9,6.2))` | Figura con dati, modello, fondo ed eventuali residui. Restituisce `PlotResult`. |

La **FWHM** è la larghezza a metà altezza del picco (senza fondo); per una gaussiana è circa `2.355 * sigma`. Un fit che restituisce un risultato numerico non è automaticamente un buon fit: controlla `success`, il grafico, i residui e i vincoli dei parametri.

### Ricerca preliminare di picchi

`oa.suggest_peaks(x, bins=500, range=None, smooth=2., prominence=5., max_peaks=15)` propone i massimi di uno spettro:

| Parametro | Significato |
|---|---|
| `x` | Campione di valori (array). |
| `bins` | Numero o bordi dei bin dello spettro di ricerca. |
| `range` | Intervallo da analizzare. |
| `smooth` | Larghezza del filtro gaussiano in **numero di bin**. |
| `prominence` | Prominenza minima del picco, nei conteggi dello spettro lisciato. |
| `max_peaks` | Numero massimo di candidati restituiti. |

**Restituisce:** DataFrame con `position`, `height`, `prominence`. Non attribuisce da solo nomi o energie fisiche alle righe.

## 2. Calibrazione energetica

La calibrazione trasforma un'ampiezza strumentale `A` in un'energia `E(A)` utilizzando righe di energia nota e posizioni misurate sperimentalmente.

```python
ampiezze = [0.10, 0.20, 0.31, 0.42]
errori_amp = [0.001, 0.001, 0.001, 0.001]
energie_note = [10., 20., 31., 42.]  # dati SOLO illustrativi

cal = oa.fit_calibration(ampiezze, errori_amp, energie_note,
                         model="lin0")
print(cal.table())
energie_convertite = cal([0.15, 0.25])
p = cal.plot()
p.save("results/calibrazione.png")
p.close()
```

**Firma:** `oa.fit_calibration(amplitude, error_amplitude, energy, *, model="quad0")`.

| Parametro | Default | Significato |
|---|---|---|
| `amplitude` | obbligatorio | Posizione misurata dei picchi di riferimento, in ampiezza. |
| `error_amplitude` | obbligatorio | Incertezza **positiva** su ciascuna posizione. |
| `energy` | obbligatorio | Energia nota corrispondente a ciascun picco, nello **stesso ordine**. |
| `model` | `"quad0"` | Legge la forma della curva dalla tabella seguente. |

| Modello | Formula | Quando può servire |
|---|---|---|
| `lin0` | `E = a*A` | Relazione proporzionale senza offset. |
| `quad0` | `E = a*A + b*A²` | Debole non linearità, imponendo l'origine. |
| `lin` | `E = c + a*A` | Relazione lineare con offset. |
| `quad` | `E = c + a*A + b*A²` | Curva quadratica con offset. |
| `cubic0` | `E = a*A + b*A² + d*A³` | Curva cubica vincolata all'origine. |

I modelli con suffisso `0` passano per l'origine **per costruzione**: non aggiungere fittiziamente il punto `(0,0)` all'elenco delle righe misurate. Il numero di righe deve essere sufficiente rispetto ai parametri del modello.

`fit_calibration` restituisce un oggetto **`Calibration`**:

| Proprietà / metodo | Significato |
|---|---|
| `.model`, `.params`, `.errors` | Nome della curva, coefficienti e incertezze. |
| `.covariance`, `.chi2`, `.ndf` | Covarianza e statistiche della calibrazione. |
| `.amplitude`, `.error_amplitude`, `.energy` | Dati di input utilizzati per la stima. |
| `cal(A)` | Applica la curva a nuove ampiezze; restituisce energie. |
| `cal.deriv(A, step=1e-6)` | Calcola numericamente `dE/dA`, utile per propagare l'errore. |
| `cal.residuals()` | Differenza `energia_calcolata - energia_nota` sui punti iniziali. |
| `cal.table()` | Tabella dei parametri. |
| `cal.plot(title=..., figsize=(9,6))` | Grafico di calibrazione e residui. |

### Curva della risoluzione

`oa.fit_resolution_curve(energy, fwhm, error_fwhm, *, quadratic=False)` stima una dipendenza della risoluzione dall'energia.

| Parametro | Significato |
|---|---|
| `energy` | Energie dei punti di misura. |
| `fwhm` | Risoluzioni FWHM ai punti di energia. |
| `error_fwhm` | Incertezze positive sulle FWHM. |
| `quadratic` | `False`: modello `sqrt(p0² + p1*E)`; `True`: aggiunge `p2*E²`. |

**Restituisce una tupla:** `(funzione, parametri, errori)`; `funzione(E, *parametri)` calcola il modello. I coefficienti del modello sono vincolati non negativi.

### Efficienza di un taglio su un picco

`oa.peak_cut_efficiency(before, after, window, sidebands)` stima l'efficienza sul segnale sottraendo un fondo locale.

| Parametro | Significato |
|---|---|
| `before` | Array dei valori **prima** del taglio. |
| `after` | Array dei valori **dopo** il taglio, idealmente sottoinsieme del precedente. |
| `window` | Coppia `(min,max)` che delimita il picco. |
| `sidebands` | Lista di intervalli laterali per stimare il fondo, es. `[(1.0,1.1),(1.4,1.5)]`. |

**Restituisce:** dizionario con `signal_before`, `signal_after`, `efficiency`, `approx_error`. L'errore è una stima binomiale approssimata: non include tutte le correlazioni dovute alla sottrazione del fondo. La stima può risultare anche fuori da `[0,1]`.

## 3. Pile-up: contare i trigger nella finestra

Un evento può contenere altri trigger nella propria finestra di acquisizione. `oa.add_pileup_column` calcola quanti altri trigger cadono nell'intervallo attorno al campione di trigger, senza contare l'evento stesso.

```python
df = data.df.copy()
segnali = df["module.issignal"].to_numpy(bool)

oa.add_pileup_column(
    df, fs=25000, window=0.5, pretrigger=0.15,
    count_mask=segnali, extra_before=0.0,
    column="pileup.n_altri",
)
print(df[["file.entry", "pileup.n_altri"]].head())
```

**Firma:** `oa.add_pileup_column(df, *, fs, window, pretrigger, count_mask=None, extra_before=0., column="pileup.n_altri")`.

| Parametro | Significato |
|---|---|
| `df` | DataFrame da aggiornare; deve contenere `module.triggersample`. |
| `fs` | Frequenza di campionamento in Hz (campioni/s), strettamente positiva. |
| `window` | Durata della finestra in secondi. |
| `pretrigger` | Durata prima del trigger, in secondi; deve essere tra `0` e `window`. |
| `count_mask` | Maschera di quali altri trigger sono conteggiabili; `None` significa tutti. |
| `extra_before` | Tempo aggiuntivo in secondi prima della finestra. |
| `column` | Nome della colonna da aggiungere o aggiornare. |

**Modifica `df` in place** e restituisce la `pandas.Series` aggiunta. Per preservare i dati di partenza è consigliato passare `data.df.copy()`, come nell'esempio. Scegli `fs`, `window` e `pretrigger` dai metadati della tua run.

## 4. Stabilizzazione: correggere la deriva del guadagno

L'ampiezza di una riga fisica può dipendere da baseline o tempo. Il modello `Stabilization` stima l'andamento della riga e applica la correzione **moltiplicativa** `A_corr = A * A_ref / A_riga(x)`.

```python
import numpy as np

x = data.df["baseline.baseline"].to_numpy(float)
amp = data.df["optimumfilter.amplitude"].to_numpy(float)
riga = (amp > 0.15) & (amp < 0.25)  # selezione illustrativa

stab = oa.fit_stabilization(x, amp, riga, method="baseline", deg=1)
ampiezze_stabilizzate = stab.apply(amp, x)
```

**Firma:** `oa.fit_stabilization(x, amplitude, select, *, method="baseline", deg=1, nsigma=3., n_iter=10, events_per_node=40)`.

| Parametro | Default | Significato |
|---|---|---|
| `x` | obbligatorio | Baseline (`method="baseline"`) oppure tempo (`method="time"`). |
| `amplitude` | obbligatorio | Ampiezze non corrette. |
| `select` | obbligatorio | Maschera degli eventi che appartengono alla riga di riferimento. |
| `method` | `"baseline"` | `baseline`: polinomio robusto; `time`: mediane in blocchi temporali interpolate. |
| `deg` | `1` | Grado del polinomio con `baseline`; non determina la procedura `time`. |
| `nsigma` | `3.` | Soglia di esclusione iterativa degli outlier in sigma robuste. |
| `n_iter` | `10` | Iterazioni massime del fit robusto per `baseline`. |
| `events_per_node` | `40` | Numero indicativo di eventi della riga per nodo temporale con `time`. |

**Restituisce:** `Stabilization` con `method`, `x_ref`, `amp_ref`, `polynomial` (se baseline), `nodes_x`, `nodes_amp` (se time), `used` (maschera degli eventi usati). Metodi: `stab.line(x)` (posizione attesa della riga), `stab.gain(x)` (fattore correttivo), `stab.apply(amp,x)` (ampiezze corrette). Non modifica gli array in ingresso.

## 5. Tagli di forma a banda: `oa.fit_band`

Una variabile di forma, per esempio Chi2, può cambiare con l'ampiezza. Un taglio a banda stima centro e larghezza della distribuzione di `y` al variare di `x`.

```python
x = data.df["optimumfilter.amplitude"].to_numpy(float)
y = data.df["optimumfilter.Chi2"].to_numpy(float)
mask = np.isfinite(x) & np.isfinite(y) & (x > 0)

banda = oa.fit_band(x, y, mask, x_range=(0.1, 2.0),
                    nbins=10, nsigma=3, side="upper")
passa = banda.mask(x, y)
data.add_cut("banda_Chi2", passa)
```

**Firma:** `oa.fit_band(x, y, select, x_range, *, nbins=10, deg_center=1, deg_width=1, nsigma=3., side="both", extrapolate="clamp", min_per_bin=15)`.

| Parametro | Default | Significato |
|---|---|---|
| `x`, `y` | obbligatori | Variabile di riferimento (spesso ampiezza) e variabile di forma. |
| `select` | obbligatorio | Maschera degli eventi da utilizzare per stimare la banda. |
| `x_range` | obbligatorio | Finestra `(min,max)` utilizzata per il fit della banda. |
| `nbins` | `10` | Suddivisioni per stimare il centro e la larghezza della distribuzione. |
| `deg_center`, `deg_width` | `1`, `1` | Grado del polinomio per centro e dispersione robusta. |
| `nsigma` | `3.` | Distanza della soglia dal centro, in multipli della sigma robusta. |
| `side` | `"both"` | `both`: dentro due limiti; `upper`: sotto il limite superiore; `lower`: sopra quello inferiore. |
| `extrapolate` | `"clamp"` | `clamp`: limita il modello agli estremi dei nodi; `poly`: prolunga il polinomio nella zona superiore. |
| `min_per_bin` | `15` | Numero minimo di eventi per stimare un nodo. |

**Restituisce:** `BandCut` con metodi `.center(x)`, `.width(x)`, `.upper(x)`, `.lower(x)`, `.mask(x,y)`. Gli attributi `nodes_x`, `nodes_y`, `nodes_sigma` riportano i nodi utilizzati.

## 6. Rumore, impulso medio e risoluzione attesa

### `oa.robust_sigma(x)`

Restituisce `1.4826 * MAD`, dove MAD è la mediana delle deviazioni assolute dalla mediana. È una stima della dispersione meno sensibile agli outlier rispetto alla deviazione standard ordinaria. Riceve un array e restituisce un numero.

### `oa.expected_of_resolution(ap_power, noise_power, noise_median_power=None)`

| Parametro | Significato |
|---|---|
| `ap_power` | `Hist1D` con la potenza dello spettro dell'impulso medio. |
| `noise_power` | `Hist1D` con lo spettro medio di potenza del rumore. |
| `noise_median_power` | Istogramma opzionale dello spettro mediano; la stima assume la correzione per `ln(2)` nel caso di rumore gaussiano. |

Gli istogrammi devono avere bin compatibili; la componente a frequenza zero viene esclusa. **Restituisce** un dizionario con `sigma_OF_mean` e, se viene fornito il terzo istogramma, `sigma_OF_median_ln2`. È una stima teorica, non sostituisce la misura della dispersione dagli eventi reali.

### `oa.plot_average_pulse(root_file, *, name="AP", **kwargs)`

Legge un TH1 dell'impulso medio e lo disegna come linea in funzione del tempo. `name` deve corrispondere a un istogramma presente nel file; `**kwargs` passa opzioni compatibili con `Hist1D.plot`, come `title`, `color` o `figsize`. Restituisce `PlotResult`.

### `oa.plot_noise_spectrum(root_file, *, name="ANPS", gain=1., **kwargs)`

Legge lo spettro di potenza e disegna `sqrt(power)/gain` in scala log-log. `gain` deve essere positivo. Accetta `ax`, `figsize`, `color`, `xlabel`, `ylabel`, `title` (non tutte le opzioni di un `Hist1D.plot`). Restituisce `PlotResult`. Le unità dipendono dalle convenzioni del file ROOT.

## 7. Utilità specifiche di Octopus

### Trovare un file Processed

```python
file = oa.find_processed("dati/", run="000386", channel=14)
```

**Firma:** `find_processed(data_dir, run, channel, prefix=None)`.

- `data_dir`: cartella contenente i `.root`.
- `run`: identificativo come stringa, **con gli eventuali zeri iniziali**.
- `channel`: numero di canale intero.
- `prefix`: stringa facoltativa per selezionare un file esatto quando più file hanno stessa run/canale.

Restituisce un `pathlib.Path`. Se non trova file genera `FileNotFoundError`; se ne trova più di uno senza `prefix`, chiede di specificarlo con un `ValueError`.

### Preparare una riga per `modules.toml`

```python
testo = oa.toml_select_inside("baselineslope", "slope", -0.01, 0.01, digits=4)
print(testo)
```

**Firma:** `toml_select_inside(tree, variable, lo, hi, digits=4)`.

| Parametro | Significato |
|---|---|
| `tree` | Nome del modulo/TTree Octopus, per esempio `baselineslope`. |
| `variable` | Nome del branch di quel modulo, per esempio `slope`. |
| `lo`, `hi` | Estremi numerici ordinati della selezione. |
| `digits` | Cifre significative usate per scrivere gli estremi; default 4. |

Restituisce **soltanto una stringa**. Non apre e non modifica `modules.toml`.

Per una procedura di controllo del primo passaggio, usa il normale script `examples/07_controllo_octopus.py` descritto in [Comandi CLI](terminale.md).
