# Grafici Matplotlib, ROOT Draw ed etichette al clic

## Regole comuni

Tutti i grafici restituiscono un `PlotResult`, con `.fig` (figura Matplotlib), `.ax` (assi), `.counts`, `.edges` e `.artist` se pertinenti. La finestra viene aperta solo con `.show()` o `matplotlib.pyplot.show()`; il file si salva con `.save("nome.png", dpi=200)`; `.close()` libera la figura. È sempre possibile usare gli oggetti Matplotlib restituiti per aggiungere curve, linee, etichette, limiti personalizzati e annotazioni.

```python
result = data.hist("optimumfilter.amplitude", bins=100, logy=True)
result.ax.axvline(1.0, color="red", linestyle="--", label="soglia")
result.ax.legend()
result.save("results/ampiezza.svg")
result.close()
```

### Sintassi ROOT-like `data.draw`

```python
# Un branch: istogramma
data.draw("optimumfilter.amplitude", bins=100)

# Due branch: y:x significa baseline in ordinata, ampiezza in ascissa
data.draw("baseline.RMS:optimumfilter.amplitude",
          cut="module.issignal && baseline.RMS < 0.01")

# Stessi branch, densità 2D
data.draw("baseline.RMS:optimumfilter.amplitude",
          kind="hist2d", bins=(120, 80), logz=True)
```

Con `draw(expression, y=None, cut="", groups=None, kind="auto", **kwargs)`:

- `expression`: ramo, espressione numerica oppure `"y:x"`.
- `y`: espressione per l'ordinata; prevale sul parsing del separatore `:`.
- `cut`: selezione comune a tutte le serie, espressa come in ROOT.
- `groups`: mappa `{etichetta_legenda: condizione}` per confrontare selezioni sul medesimo grafico (istogrammi o scatter).
- `kind`: `auto` (1D = hist, 2D = scatter), `hist`, `scatter`, `hist2d`, `profile`.
- Le opzioni restanti vengono passate alla funzione grafica specifica.

I metodi `root.draw(expression, entries=None, ...)`, `EventDataset.draw(...)` e `EventView.draw(...)` usano le stesse regole. L'interfaccia strutturata `.hist`, `.scatter`, `.hist2d` e `.profile` evita di dover ricordare la sintassi delle stringhe.

## Istogrammi 1D

`data.hist(expression, *, cut="", groups=None, bins=100, range=None, logx=False, logy=False, norm=False, density=False, xlabel=None, ylabel=None, title=None, color=None, alpha=None, linewidth=None, kind="step", xlim=None, ylim=None, grid=None, ax=None, figsize=None)`.

| Parametro | Funzione |
|---|---|
| `expression` | Formula del valore istogrammato |
| `cut` | Taglio comune oltre a quelli già attivi |
| `groups` | Selezioni sovrapposte con bin condivisi |
| `bins` | Numero di bin oppure array dei bordi |
| `range` | `(min, max)` dell'istogramma; automatico se None |
| `logx` | Scala x logaritmica **e bin logaritmici** |
| `logy` | Scala y logaritmica |
| `norm` | Divide per gli eventi finiti selezionati; la somma può essere minore di uno se il range ne esclude alcuni |
| `density` | Normalizza l'integrale per unità di x a uno; esclusivo rispetto a `norm` |
| `kind` | `step`, `filled`/`stepfilled` o `bar` |
| `color`, `alpha`, `linewidth` | Colore, trasparenza e spessore; per più serie si usa la palette globale |
| `xlabel`, `ylabel`, `title` | Testi degli assi e della figura |
| `xlim`, `ylim` | Limiti della regione visualizzata (non modificano il binning) |
| `grid`, `ax`, `figsize` | Griglia, assi esterni, dimensione in pollici |

```python
data.hist("optimumfilter.amplitude", bins=200, range=(0, 1),
          groups={"segnali": "module.issignal", "rumore": "module.isnoise"},
          norm=True, logy=False)
```

## Scatter plot

`data.scatter(x, y, *, cut="", groups=None, show_rest=False, click=True, click_fields=None, click_formatter=None, xlabel=None, ylabel=None, title=None, logx=False, logy=False, xlim=None, ylim=None, color=None, s=None, alpha=None, grid=None, ax=None, figsize=None)`.

- `x`, `y`: espressioni che possono appartenere a TTree differenti del medesimo gruppo.
- `show_rest=True`: mostra in grigio gli eventi non inclusi nelle serie, senza renderli cliccabili.
- `s`: dimensione dei marker in punti quadrati.
- `click=True`: abilita l'identificazione dei punti nel backend Matplotlib interattivo.
- `click_fields=None`: mostra per default `timestamp.timestamp` e `timestamp.timefromstartrun` se disponibili.
- `click_fields=["baseline.RMS", "file.entry"]`: elenco dei dati del punto.
- `click_fields={"baseline.RMS": "RMS [V]"}`: nomi personalizzati delle etichette.
- `click_formatter=funzione`: riceve la riga pandas originale e restituisce il testo dell'etichetta; prevale su `click_fields`.
- `groups`: più categorie disegnate con colori distinti, ognuna identificabile al clic.
- `logx`, `logy`: accettano anche `"symlog"` per scale simmetriche nei grafici scatter.

```python
import matplotlib.pyplot as plt

fig = data.scatter(
    x="optimumfilter.amplitude", y="baselineslope.slope",
    cut="module.issignal", s=5, show_rest=True,
    click_fields={
        "timestamp.timestamp": "timestamp Unix [s]",
        "timestamp.timefromstartrun": "tempo dalla partenza [s]",
        "baseline.RMS": "RMS [V]",
        "file.entry": "entry",
    },
)
plt.show()
```

**Nota sull'interazione:** `Agg`, PNG, SVG e PDF non conservano l'interazione; selezionare un backend GUI (TkAgg, QtAgg). Se il cursore ricade su più punti sovrapposti, viene selezionato quello più vicino in coordinate schermo.

## Istogrammi 2D

`data.hist2d(x, y, *, cut="", bins=(100, 100), range=None, logx=False, logy=False, logz=True, cmap=None, xlabel=None, ylabel=None, title=None, xlim=None, ylim=None, ax=None, figsize=None)`.

- `bins` può essere una coppia di numeri o due array di bordi, uno per asse.
- `range` è una coppia `((xmin, xmax), (ymin, ymax))`.
- `logx` e `logy` creano anche bin logaritmici sull'asse relativo.
- `logz` mostra la densità dei conteggi su scala di colori logaritmica (zeri mascherati).
- `cmap` usa il nome di una colormap di Matplotlib.

## Profili

`data.profile(x, y, *, cut="", bins=30, range=None, stat="median", min_events=5, xlabel=None, ylabel=None, title=None, logx=False, logy=False, color=None, ax=None, figsize=None)`.

In intervalli di `x`, calcola la mediana (`stat="median"`, errore stimato da MAD) oppure la media (`stat="mean"`, errore standard). `min_events` esclude i bin poco popolati. Il risultato contiene anche `.errors` e `.n_per_bin`.

## TH1, TH2 e TGraph del file

```python
with oa.open("run.root") as root:
    root.hist("ANPS").plot(mode="line", logx=True, logy=True).save("ANPS.png")
    root.hist("averagepowerspectrum_anps_power_freq").plot(logz=True).save("map.png")
    root.graph("FilteredAP").plot().save("filtered.png")
```

| Tipo | Opzioni principali |
|---|---|
| `Hist1D.plot` | `mode="stairs"|"line"|"points"`, `logx`, `logy`, `color`, `xlabel`, `ylabel`, `title`, `xlim`, `ylim`, `label`, `linewidth`, `marker`, `grid`, `ax`, `figsize`, `errors` |
| `Hist2D.plot` | `logx`, `logy`, `logz`, `cmap`, `xlabel`, `ylabel`, `title`, `xlim`, `ylim`, `vmin`, `vmax`, `ax`, `figsize` |
| `RootGraph.plot` | `logx`, `logy`, `color`, `marker`, `xlabel`, `ylabel`, `title`, `label`, `ax`, `figsize`, `linewidth` |

`Hist1D` conserva `values`, `edges`, `variances`; espone `centers`, `widths` e `errors`. `Hist2D` conserva `values`, `xedges`, `yedges`, `variances`. `RootGraph` conserva `x` e `y`. Nessun oggetto modifica il file originale.

## Stile globale

`oa.set_style(**kwargs)` accetta i campi del dizionario `oa.STYLE`: `figsize`, `font_size`, `grid`, `colors`, `discarded_color`, `linewidth`, `scatter_size`, `alpha`, `cmap`. Tutte le opzioni specifiche di un grafico prevalgono sui default disponibili; per le configurazioni Matplotlib avanzate usare `.ax` o `plt.rcParams`.

```python
oa.set_style(figsize=(11, 6), grid=False, scatter_size=3,
             colors=("#1560aa", "#bb3333", "#188850"))
```

`oa.plotting.histogram`, `scatter`, `histogram2d` e `profile` sono funzioni di basso livello per array NumPy. Gli utenti normalmente usano i metodi dei dataset per conservare tagli e associazione degli eventi.


## Disegnare direttamente TH1, TH2 e TGraph dal terminale

```bash
# Istogramma salvato in ROOT: rappresentazione a linea, assi logaritmici
octoananas hist file.root averagepowerspectrum_anps_power --mode line --logx --logy --save anps.png

# Istogramma TH2: scala dei colori logaritmica
octoananas hist file.root averagepowerspectrum_anps_power_freq --logz --save anps_2d.png

# Elenco di tutti gli oggetti prima di sceglierne uno
octoananas inspect file.root
```

Il comando `hist` non richiede un TTree: apre direttamente un oggetto ROOT.
`--mode` si applica soltanto ai TH1 e accetta `stairs`, `line` o `points`.
`--logx` e `--logy` controllano gli assi, mentre `--logz` controlla
la scala cromatica dei TH2. Se `--save` non è specificato, Matplotlib
apre una finestra sul backend grafico disponibile.
