# Analisi fisica: fit, calibrazione, segnali

Le funzioni di questa sezione sono indipendenti dai ROOT file: ricevono array NumPy, colonne di DataFrame o contenitori di istogrammi. Il pacchetto non fissa soglie specifiche di un esperimento.

## Fit dei picchi

```python
fit = oa.fit_hist(
    data.select("module.issignal").eval("optimumfilter.amplitude"),
    model="gauss_flat", bins=100, range=(0.15, 0.27),
)
print(fit.table())
print("FWHM:", fit.fwhm())
fit.plot(xlabel="ampiezza OF").save("results/fit.png")
```

`fit_hist(x, *, model="gauss_flat", bins=80, range=None, p0=None, fixed=None, bounds=None)`:

| Argomento | Descrizione |
|---|---|
| `x` | Campioni reali/array oppure un `Hist1D` già istogrammato |
| `model` | Modello statistico tra quelli elencati sotto |
| `bins` | Numero o bordi dei bin, ignorato per `Hist1D` |
| `range` | Intervallo da fittare; per `Hist1D` include solo bin interamente contenuti |
| `p0` | Dizionario dei parametri iniziali, es. `{"mu": 0.2, "sigma": 0.01}` |
| `fixed` | Parametri da fissare, es. `{"mu": 0.2}` |
| `bounds` | Limiti personalizzati, es. `{"sigma": (0.001, 0.02)}` |

Modelli (i parametri `N` e `N1/N2` rappresentano il numero di eventi nel picco, `B` è il fondo per unità di x):

| Modello | Parametri liberi previsti | Forma |
|---|---|---|
| `gauss` | N, mu, sigma | Gaussiana |
| `gauss_flat` | N, mu, sigma, B | Gaussiana + fondo costante |
| `gauss_lin` | N, mu, sigma, B, B1 | Gaussiana + fondo lineare positivo nell'intervallo |
| `gauss_step` | N, mu, sigma, B, S | Gaussiana + fondo + gradino |
| `cb` | N, mu, sigma, alpha, n, B | Crystal Ball con coda sinistra |
| `dcb` | N, mu, sigma, alphaL, nL, alphaR, nR, B | Crystal Ball con due code |
| `double_gauss` | N1, mu1, N2, mu2, sigma, B | Due gaussiane con sigma comune |
| `gumbel` | N, mu, sigma | Gumbel per il massimo del rumore |
| `gumbel_flat` | N, mu, sigma, B | Gumbel + fondo piatto |

Il modello viene integrato in ogni bin per ottenere i conteggi previsti e viene minimizzata la deviance di Poisson (chi-quadro di Baker–Cousins). La covarianza è ricavata dal Jacobiano del fit: controllare sempre convergenza, ndf e intervallo. I modelli non accettano istogrammi con conteggi negativi.

`FitResult` espone `.model`, `.params`, `.errors`, `.covariance`, `.chi2`, `.ndf`, `.pvalue`, `.edges`, `.counts`, `.fixed`, `.success`, `.message`. Metodi: `result["mu"]`, `.err("mu")`, `.expected_counts()`, `.components(x)`, `.fwhm()`, `.table()`, `.plot(xlabel="x", title=None, logy=False, residuals=True, show_components=True, figsize=(9, 6.2))`. Per Gumbel la funzione `.fwhm()` non assume un andamento gaussiano e segnala che non è definita in quel contesto.

Funzioni matematiche pubbliche `oa.gauss_pdf(x, mu, sigma)` e `octoananas.fitting.crystalball_pdf`, `double_crystalball_pdf`, `model_components` sono utilizzabili per costruire ulteriori modelli.

### Individuazione preliminare dei picchi

`oa.suggest_peaks(x, bins=500, range=None, smooth=2, prominence=5, max_peaks=15)` crea lo spettro, lo liscia con una gaussiana di larghezza `smooth` bin, individua i massimi con prominenza almeno `prominence` e restituisce un DataFrame con `position`, `height` e `prominence`. È un ausilio esplorativo e non assegna automaticamente righe fisiche.

## Calibrazione energetica

Le energie della calibrazione devono provenire da righe identificate sperimentalmente:

```python
ampiezze = [0.10, 0.20, 0.31, 0.42]
errori = [0.001, 0.001, 0.001, 0.001]
energie_note = [10.0, 20.0, 31.0, 42.0]  # valori solo dimostrativi
cal = oa.fit_calibration(ampiezze, errori, energie_note, model="lin0")
energie_calibrate = cal(data.df["optimumfilter.amplitude"])
cal.plot().save("results/calibrazione.png")
```

`fit_calibration(amplitude, error_amplitude, energy, *, model="quad0")` fitta E(A) con pesi ricavati per iterazione dalla derivata della curva. Modelli disponibili: `lin0` = aA, `quad0` = aA+bA², `lin` = c+aA, `quad` = c+aA+bA², `cubic0` = aA+bA²+dA³. Nei modelli `*0` la curva passa per l'origine senza inserire uno pseudo-punto `(0,0)`.

`Calibration` è chiamabile (`cal(A)`), contiene `.model`, `.params`, `.errors`, `.covariance`, `.chi2`, `.ndf`, `.amplitude`, `.error_amplitude`, `.energy`, ed espone `.deriv(A, step=1e-6)`, `.residuals()`, `.table()` e `.plot(title=..., figsize=...)`.

`oa.fit_resolution_curve(energy, fwhm, error_fwhm, quadratic=False)` stima FWHM(E) = sqrt(p0²+p1E) o sqrt(p0²+p1E+p2E²). Restituisce `(funzione, parametri, errori)`; i coefficienti sono vincolati non negativi.

`oa.peak_cut_efficiency(before, after, window, sidebands)` calcola l'efficienza netta in una finestra di picco dopo sottrazione delle bande laterali. Restituisce `signal_before`, `signal_after`, `efficiency` e `approx_error`; l'errore è una **stima binomiale approssimata** che non include tutta la correlazione introdotta dalla sottrazione del fondo.

## Pile-up da trigger

`oa.add_pileup_column(df, *, fs, window, pretrigger, count_mask=None, extra_before=0, column="pileup.n_altri")` usa `module.triggersample`, la frequenza `fs` [Hz], la durata `window` [s] e il pretrigger [s] per contare altri trigger nell'intorno di ogni evento. `count_mask` limita quali trigger vengono contati (ad esempio solo segnali); `extra_before` estende all'indietro la finestra. Aggiunge la colonna direttamente al DataFrame passato e restituisce la Series.

```python
df = data.df.copy()
oa.add_pileup_column(df, fs=25000, window=0.5, pretrigger=0.15,
                     count_mask=df["module.issignal"].to_numpy(bool))
```

**Le frequenze e le finestre qui sopra sono dimostrative.** Usare i valori letti dai metadati del proprio file, non quelli di un'altra run.

## Stabilizzazione della deriva

`oa.fit_stabilization(x, amplitude, select, *, method="baseline", deg=1, nsigma=3, n_iter=10, events_per_node=40)` costruisce un modello su una riga di riferimento selezionata. Per `method="baseline"`, fitta un polinomio di grado `deg` con esclusione iterativa degli outlier oltre `nsigma` volte la sigma robusta. Per `method="time"`, interpola mediane di blocchi da `events_per_node` eventi ordinati temporalmente.

`Stabilization` contiene `method`, `x_ref`, `amp_ref`, `polynomial` oppure `nodes_x/nodes_amp`, `used`; espone `.line(x)`, `.gain(x)` e `.apply(amplitude, x)`. La correzione è moltiplicativa: A_corr = A * A_ref / A_riga(x).

```python
x = data.df["baseline.baseline"].to_numpy()
amp = data.df["optimumfilter.amplitude"].to_numpy()
linea = (amp > 0.15) & (amp < 0.25)  # scegliere una riga adatta
stab = oa.fit_stabilization(x, amp, linea, method="baseline", deg=1)
amp_stab = stab.apply(amp, x)
```

`oa.robust_sigma(x)` restituisce `1.4826 * median(|x-median(x)|)` dopo aver escluso valori non finiti; per un array senza valori validi restituisce NaN.

## Tagli di forma a banda

`oa.fit_band(x, y, select, x_range, *, nbins=10, deg_center=1, deg_width=1, nsigma=3, side="both", extrapolate="clamp", min_per_bin=15)` calcola mediane e MAD di y in bin quantili di x, fitta i polinomi per il centro e la dispersione e restituisce un `BandCut`.

- `x_range=(xmin,xmax)`: intervallo utile del fit.
- `nbins`, `min_per_bin`: numerosità delle sottopopolazioni.
- `deg_center`, `deg_width`: gradi dei due polinomi.
- `nsigma`: ampiezza della banda rispetto alla sigma robusta.
- `side`: `both`, `upper`, `lower` per tagli a doppio o singolo limite.
- `extrapolate`: `clamp` ferma il modello agli estremi dei nodi; `poly` lo prolunga.

`BandCut` espone `.center(x)`, `.width(x)`, `.upper(x)`, `.lower(x)`, `.mask(x,y)` e le informazioni `nodes_x`, `nodes_y`, `nodes_sigma`.

## Rumore e impulso medio

- `oa.expected_of_resolution(ap_power, noise_power, noise_median_power=None)` riceve istogrammi TH1 letti con `root.hist()`, usa AP² e lo spettro del rumore per stimare `sigma_OF_mean`, ed eventualmente `sigma_OF_median_ln2`. Richiede identici bordi dei bin. La correzione mediana/ln(2) presuppone rumore gaussiano.
- `oa.plot_average_pulse(root_file, *, name="AP", **kwargs)` disegna il TH1 dell'impulso medio come linea nel tempo. Le opzioni vengono passate a `Hist1D.plot`.
- `oa.plot_noise_spectrum(root_file, *, name="ANPS", gain=1., **kwargs)` disegna sqrt(power)/gain su scala log-log. Le unità finali dipendono dalle convenzioni di Octopus. Accetta `ax`, `figsize`, `color`, `xlabel`, `ylabel`, `title`.

## Controlli dopo il primo passaggio di Octopus

I controlli di slope, baseline e ampiezza possono essere avviati da un normale
script Python. Il progetto include l'esempio `examples/07_controllo_octopus.py`:

```bash
python examples/07_controllo_octopus.py /percorso/Processed_run.root --out results/controlli
```

Il programma salva alcune figure in PNG senza utilizzare Jupyter. La scelta
delle soglie resta affidata alla valutazione dei dati della run.

### Preparare una selezione da copiare in `modules.toml`

```python
import octoananas as oa

s = oa.toml_select_inside("baselineslope", "slope", -0.01, 0.01, digits=4)
print(s)
# ["module","baselineslope","slope",[-0.01],[0.01]]
```

`toml_select_inside(tree, variable, lo, hi, digits=4)` genera soltanto il testo
di una selezione `SelectInside`. Non legge né modifica il file `modules.toml`.

Per cercare un file Processed usando run e canale si può chiamare
`find_processed(data_dir, run, channel, prefix=None)`; la funzione segnala
esplicitamente quando la ricerca trova zero file o più di uno.
