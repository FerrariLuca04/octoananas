# API completa (versione 0.1)

**Come usare questa pagina.** Questo è un riferimento tecnico delle funzioni pubbliche; per chi inizia è consigliato partire dalla [Guida rapida](guida-rapida.md) e dai [Concetti fondamentali](concetti.md). Per ciascuna funzione, le parentesi della firma mostrano gli argomenti obbligatori e i valori di default. Per spiegazioni estese dei parametri, con esempi e risultati attesi, consulta [Lettura ROOT](lettura-root.md), [Tagli](tagli.md), [Grafici](grafici.md), [Analisi fisica](analisi.md), [Pipeline](pipeline.md) e [Terminale](terminale.md).

Questa pagina elenca **tutti i simboli pubblici** esposti direttamente da `import octoananas as oa`, con le firme effettive del codice e le docstring. Per un'introduzione ai parametri di uso comune consultare le altre pagine della Wiki.

Le firme includono parametri facoltativi e valori predefiniti. Le proprietà sono elencate sotto la rispettiva classe.

## `open`

```python
oa.open(path: 'str | Path', *, settings: 'Settings | None' = None) -> 'RootFile'
```

Apre un file ROOT; alias pubblico ``octoananas.open``.

## `open_root`

```python
oa.open_root(path: 'str | Path', *, settings: 'Settings | None' = None) -> 'RootFile'
```

Apre un file ROOT; alias pubblico ``octoananas.open``.

## `RootFile`

```python
oa.RootFile(path: 'str | Path', *, settings: 'Settings | None' = None)
```

File ROOT aperto, con gruppi di TTree e oggetti istogramma.

Parameters
----------
path:
    Percorso al file ROOT.
settings:
    Impostazioni locali opzionali; se assenti usa una copia di quelle globali.

Notes
-----
``file.datasets`` è un dizionario {numero_entries: EventDataset}. I TTree
con lo stesso numero di entries sono allineati per posizione. Il programma
non prova a unire file differenti né ad allineare alberi di lunghezze diverse.

### Proprietà e metodi pubblici

```python
.branches(self, *, entries: 'int | None' = None, tree: 'str | None' = None) -> 'pd.DataFrame'
```

Elenca i branch (senza leggere gli eventi).

``entries`` limita l'elenco a un gruppo. ``tree`` seleziona un TTree.
Le colonne ``name`` seguono la convenzione albero.ramo.

```python
.close(self) -> 'None'
```

Chiude il file ROOT. I dataset già caricati restano utilizzabili.

```python
.dataset(self, entries: 'int | None' = None, *, columns: 'list[str] | None' = None, apply_defaults: 'bool' = True, default_cuts: 'dict[str, str] | None' = None)
```

Restituisce un EventDataset per un gruppo di TTree.

Senza ``entries``, usa il gruppo con ``module`` (se presente); altrimenti
il gruppo con più entries. ``columns`` consente la lettura selettiva per
file grandi; comprende sempre ``file.entry``. ``apply_defaults=False``
disattiva i tagli automatici senza alterare i dati originali.

**`.datasets`** (proprietà)

Dataset lazy, uno per ciascun numero di entries presente nel file.

```python
.draw(self, expression: 'str', *, entries: 'int | None' = None, **kwargs)
```

Disegna un'espressione sul gruppo principale o su quello selezionato.

```python
.graph(self, name: 'str') -> 'RootGraph'
```

Legge un TGraph salvato nel file.

```python
.hist(self, name: 'str') -> 'Hist1D | Hist2D'
```

Legge un istogramma TH1 o TH2; per TGraph usare ``object`` o ``graph``.

```python
.metadata(self) -> 'dict'
```

Estrae TNamed/TParameter dalle cartelle metadata, senza modificarle.

I metadati non interpretati restano accessibili tramite gli oggetti uproot.

```python
.object(self, name: 'str')
```

Legge un TH1, TH2 o TGraph per nome (anche percorso completo).

I nomi parziali univoci sono accettati. I nomi ambigui sollevano un errore.
I tipi non riconosciuti generano NotImplementedError.

```python
.objects(self, *, kind: 'str | None' = None) -> 'pd.DataFrame'
```

Inventario degli oggetti del file e delle sottodirectory.

``kind`` può essere: tree, hist1d, hist2d, graph, directory, other.

```python
.select(self, cut: 'str', *, entries: 'int | None' = None)
```

Seleziona eventi nel gruppo scelto.

```python
.summary(self) -> 'str'
```

Riepilogo testuale di alberi, gruppi e tipi di oggetto.

```python
.trees(self) -> 'pd.DataFrame'
```

Tabella con nome del TTree, numero di entries e gruppo corrispondente.

## `find_processed`

```python
oa.find_processed(data_dir, run: 'str', channel: 'int', prefix: 'str | None' = None) -> 'Path'
```

Trova un file ``Processed_<prefix>_<run>_<channel>.root``.

Parameters
----------
data_dir : str o Path
    Directory contenente i file Processed.
run : str
    Identificativo della run, compresi gli zeri iniziali se presenti.
channel : int
    Numero del canale.
prefix : str, opzionale
    Prefisso temporale; se assente deve esistere un unico file compatibile.

Returns
-------
Path
    Percorso al file trovato. Nessun file viene modificato.

## `toml_select_inside`

```python
oa.toml_select_inside(tree: 'str', variable: 'str', lo: 'float', hi: 'float', digits: 'int' = 4) -> 'str'
```

Restituisce il testo di una selezione SelectInside per modules.toml.

La funzione genera soltanto una stringa; non apre né modifica il file TOML.

Parameters
----------
tree : str
    Nome del modulo/TTree Octopus.
variable : str
    Nome del ramo nel modulo.
lo, hi : float
    Estremi della finestra di selezione, con lo <= hi.
digits : int
    Cifre significative da usare per gli estremi.

## `Settings`

```python
oa.Settings(default_cuts: 'dict[str, str]' = <factory>, strict_default_cuts: 'bool' = False, skip_non_scalar: 'bool' = True) -> None
```

Impostazioni di lettura e selezione.

Attributes
----------
default_cuts:
    Tagli nominati applicati per default ai dataset, se i branch esistono.
    Il DataFrame originale non viene modificato.
strict_default_cuts:
    Se True, l'assenza di un branch richiesto da un taglio genera un errore.
skip_non_scalar:
    Se True, i rami vettoriali e a oggetti non vengono caricati nella tabella.

## `configure`

```python
oa.configure(*, default_cuts: 'Mapping[str, str] | None' = None, strict_default_cuts: 'bool | None' = None, skip_non_scalar: 'bool | None' = None) -> 'Settings'
```

Modifica le impostazioni usate dalle nuove aperture di file.

``default_cuts={}`` disattiva i filtri automatici. Le modifiche non
alterano i file aperti in precedenza.

## `get_settings`

```python
oa.get_settings() -> 'Settings'
```

Restituisce una copia indipendente delle impostazioni attuali.

## `reset_settings`

```python
oa.reset_settings() -> 'Settings'
```

Ripristina la configurazione iniziale.

## `EventDataset`

```python
oa.EventDataset(*, loader: 'Callable[[], pd.DataFrame] | None' = None, frame: 'pd.DataFrame | None' = None, entries: 'int | None' = None, root=None, default_cuts: 'dict[str, str] | None' = None, strict_default_cuts=False)
```

Tabella unificata dei TTree con lo stesso numero di entries.

L'origine viene letta solo al primo utilizzo di ``df``. I tagli automatici
non rimuovono righe: sono maschere applicate alle viste. ``raw`` contiene
sempre tutti gli eventi letti nel gruppo.

### Proprietà e metodi pubblici

```python
.add_cut(self, name: 'str', condition) -> "'EventDataset'"
```

Aggiunge o sostituisce un taglio nominato sul dataset.

**`.columns`** (proprietà)

Nomi dei branch disponibili nella tabella caricata.

**`.cutflow`** (proprietà)

Tagli automatici e aggiunti manualmente, con conteggi progressivi.

**`.df`** (proprietà)

DataFrame integrale (nessuna selezione applicata).

```python
.draw(self, expression: 'str', **kwargs)
```

Grafico diretto, con tagli attivi e sintassi 'y:x' alla ROOT.

```python
.drop_cut(self, name: 'str') -> "'EventDataset'"
```

Rimuove un taglio nominato.

```python
.eval(self, expression) -> 'np.ndarray'
```

Calcola un'espressione su tutti gli eventi del gruppo.

```python
.hist(self, expression: 'str', **kwargs)
```

Istogramma di un branch o di un'espressione.

```python
.hist2d(self, x: 'str', y: 'str', **kwargs)
```

Istogramma 2D delle due variabili.

```python
.info(self) -> 'dict'
```

Informazioni su numero totale, selezionato e filtri attivi.

```python
.profile(self, x: 'str', y: 'str', **kwargs)
```

Profilo binned delle due variabili.

**`.raw`** (proprietà)

Alias esplicito di df: contiene tutti gli eventi, anche quelli esclusi.

```python
.scatter(self, x: 'str', y: 'str', **kwargs)
```

Grafico a dispersione di due variabili, anche da TTree differenti.

```python
.select(self, condition, *, include_defaults=True)
```

Crea una vista selezionata con un'espressione o una maschera.

**`.selected`** (proprietà)

DataFrame materializzato degli eventi che passano i tagli.

```python
.view(self, *, include_defaults=True)
```

Vista su tutti gli eventi che passano i tagli attualmente attivi.

```python
.where(self, condition, *, include_defaults=True)
```

Crea una vista selezionata con un'espressione o una maschera.

```python
.with_column(self, name: 'str', expression) -> "'EventDataset'"
```

Restituisce un nuovo dataset con una colonna derivata, senza mutare l'originale.

expression: espressione ROOT-like, funzione(df)->array o array.

## `EventView`

```python
oa.EventView(source: 'EventDataset', mask)
```

Vista logica sugli eventi di un EventDataset, con maschera immutabile.

La vista non copia le colonne. ``data`` materializza le righe selezionate.
I grafici operano su vettori e conservano gli indici originali per i clic.

### Proprietà e metodi pubblici

**`.count`** (proprietà)

Numero di eventi selezionati.

**`.data`** (proprietà)

DataFrame con sole righe selezionate (materializzato).

```python
.draw(self, expression: 'str', *, y: 'str | None' = None, cut='', groups=None, kind='auto', **kwargs)
```

Disegna 'x' o 'y:x', come ROOT TTree::Draw.

- una variabile: istogramma 1D;
- due variabili: scatter (default), hist2d o profile.
- ``kind``: auto, hist, scatter, hist2d, profile.

```python
.eval(self, expression) -> 'np.ndarray'
```

Valuta l'espressione e restituisce i soli valori selezionati.

```python
.hist(self, expression: 'str', *, cut='', groups: 'dict[str, str] | None' = None, bins=100, range=None, logx=False, logy=False, norm=False, density=False, xlabel=None, ylabel=None, title=None, color=None, alpha=None, linewidth=None, kind='step', xlim=None, ylim=None, grid=None, ax=None, figsize=None)
```

Istogramma 1D con selezioni e sovrapposizioni.

``cut`` agisce su tutte le serie. ``groups`` è un dizionario
{nome_in_legenda: condizione}, applicato dopo il taglio comune.

```python
.hist2d(self, x: 'str', y: 'str', *, cut='', bins=(100, 100), range=None, logx=False, logy=False, logz=True, cmap=None, xlabel=None, ylabel=None, title=None, xlim=None, ylim=None, ax=None, figsize=None)
```

Istogramma 2D di espressioni dopo tutti i tagli.

```python
.profile(self, x: 'str', y: 'str', *, cut='', bins=30, range=None, stat='median', min_events=5, xlabel=None, ylabel=None, title=None, logx=False, logy=False, color=None, ax=None, figsize=None)
```

Profilo della media o della mediana di y al variare di x.

```python
.scatter(self, x: 'str', y: 'str', *, cut='', groups: 'dict[str, str] | None' = None, show_rest=False, click=True, click_fields=None, click_formatter=None, xlabel=None, ylabel=None, title=None, logx=False, logy=False, xlim=None, ylim=None, color=None, s=None, alpha=None, grid=None, ax=None, figsize=None, color_by_density=False, density_bins=60, density_log=True, cmap=None)
```

Scatter di due branch/espressioni con identificazione degli eventi al clic.

``click_fields`` è una lista di colonne o {colonna: etichetta}.
``click_formatter`` può essere una funzione (riga)->testo.
I campi predefiniti sono timestamp.timestamp e timestamp.timefromstartrun.

``color_by_density`` colora i marker in base al numero di eventi per cella di
una griglia 2D. ``density_bins`` determina il numero di celle e
``density_log`` la scala della barra colori; ``cmap`` sceglie la mappa cromatica.
Il risultato ``PlotResult`` espone ``counts`` ed ``edges`` quando la densità è
attiva. Gli eventi di gruppi sovrapposti vengono conteggiati una sola volta.
Il label della colorbar indica la forma della griglia e la dimensione dei bin
(o il loro fattore di scala quando l'asse è logaritmico).

```python
.select(self, condition) -> "'EventView'"
```

Aggiunge un taglio, combinandolo con AND alla vista corrente.

```python
.where(self, condition) -> "'EventView'"
```

Aggiunge un taglio, combinandolo con AND alla vista corrente.

## `CutFlow`

```python
oa.CutFlow(df: 'pd.DataFrame', name: 'str' = 'selezione')
```

Sequenza ordinata di tagli su un DataFrame.

``add`` con un nome già presente sostituisce il taglio senza spostarlo.
``mask(exclude=['chi2'])`` facilita gli studi N-1. La tabella registra
gli eventi sopravvissuti a ogni passaggio.

### Proprietà e metodi pubblici

```python
.add(self, name: 'str', condition) -> "'CutFlow'"
```

Aggiunge/sostituisce un taglio: stringa, Series o array booleano.

**`.df_sel`** (proprietà)

Eventi che passano tutti i tagli.

```python
.drop(self, name: 'str') -> 'None'
```

Elimina un taglio nominato.

**`.labels`** (proprietà)

Etichette dei tagli nell'ordine di applicazione.

```python
.mask(self, *, until: 'str | None' = None, exclude=(), before: 'str | None' = None) -> 'np.ndarray'
```

Maschera AND cumulativa; ``before`` esclude il taglio indicato e i successivi.

**`.n`** (proprietà)

Numero di eventi selezionati.

```python
.table(self) -> 'pd.DataFrame'
```

Tabella taglio/eventi/% rispetto al precedente/% iniziale.

## `quality_mask`

```python
oa.quality_mask(df: 'pd.DataFrame', *, adc_min=None, adc_max=None, tol=0.001) -> 'np.ndarray'
```

Taglio opzionale su RMS non nullo e saturazione ADC.

I limiti ADC non vengono assunti: vanno passati esplicitamente.
I campi assenti vengono ignorati.

## `outside_intervals`

```python
oa.outside_intervals(t, intervals) -> 'np.ndarray'
```

True per tempi esterni agli intervalli inclusivi [(inizio, fine), ...].

## `live_time`

```python
oa.live_time(run_seconds: 'float', intervals) -> 'float'
```

Durata utile: intervalli esclusi sovrapposti contati una sola volta.

## `suggest_bad_intervals`

```python
oa.suggest_bad_intervals(t, bad, *, pad=120.0, gap=600.0) -> 'list[tuple[float, float]]'
```

Raggruppa eventi cattivi vicini nel tempo ed espande gli intervalli.

## `evaluate`

```python
oa.evaluate(df: 'pd.DataFrame', expr: 'str | np.ndarray | pd.Series | None') -> 'np.ndarray'
```

Valuta espressioni numeriche o booleane su un DataFrame.

I branch si scrivono ``albero.ramo``. Sono supportati ``&&``, ``||``, ``!``,
confronti concatenati, aritmetica e funzioni matematiche selezionate.
Espressione vuota o None restituisce una maschera di soli True.
Esempi: ``"module.issignal && baseline.RMS < 0.01"``;
``"sqrt(optimumfilter.Chi2)"``; ``"2 < baseline.RMS*1000 < 5"``.

## `as_mask`

```python
oa.as_mask(result) -> 'np.ndarray'
```

Converte il risultato in una maschera; valori non finiti non passano.

## `referenced_branches`

```python
oa.referenced_branches(expression: 'str') -> 'set[str]'
```

Elenca i riferimenti a branch presenti nell'espressione.

I nomi delle funzioni non vengono restituiti. Utile per verificare i tagli
automatici prima di applicarli a un gruppo di TTree.

## `Hist1D`

```python
oa.Hist1D(name: 'str', values: 'np.ndarray', edges: 'np.ndarray', variances: 'np.ndarray | None' = None) -> None
```

Istogramma TH1 con contenuti, bordi e varianze opzionali.

### Proprietà e metodi pubblici

**`.centers`** (proprietà)

Centri dei bin.

**`.errors`** (proprietà)

Errori dalla Sumw2, altrimenti sqrt(max(values,0)).

```python
.plot(self, *, mode='stairs', logx=False, logy=False, color=None, xlabel=None, ylabel=None, title=None, xlim=None, ylim=None, label=None, linewidth=None, marker=None, grid=None, ax=None, figsize=None, errors=False) -> 'PlotResult'
```

Disegna TH1 come linea, gradini o punti con errori.

``mode``: 'stairs', 'line' o 'points'. Per sovrapporre più TH1 usare
lo stesso ``ax``. Le opzioni ``logx`` e ``logy`` impostano gli assi.

**`.widths`** (proprietà)

Larghezze dei bin.

## `Hist2D`

```python
oa.Hist2D(name: 'str', values: 'np.ndarray', xedges: 'np.ndarray', yedges: 'np.ndarray', variances: 'np.ndarray | None' = None) -> None
```

Istogramma TH2 con matrice di valori di forma (n_x, n_y).

### Proprietà e metodi pubblici

```python
.plot(self, *, logx=False, logy=False, logz=True, cmap='viridis', xlabel=None, ylabel=None, title=None, xlim=None, ylim=None, vmin=None, vmax=None, ax=None, figsize=None) -> 'PlotResult'
```

Disegna TH2 con pcolormesh e barra colori; supporta z logaritmico.

## `RootGraph`

```python
oa.RootGraph(name: 'str', x: 'np.ndarray', y: 'np.ndarray') -> None
```

Coppie di array x/y estratte da un TGraph.

### Proprietà e metodi pubblici

```python
.plot(self, *, logx=False, logy=False, color=None, marker=None, xlabel=None, ylabel=None, title=None, label=None, ax=None, figsize=None, linewidth=None) -> 'PlotResult'
```

Disegna il TGraph mantenendo gli array originali.

## `PlotResult`

```python
oa.PlotResult(fig: 'object', ax: 'object', counts: 'np.ndarray | dict | None' = None, edges: 'np.ndarray | tuple | None' = None, artist: 'object | None' = None, _callbacks: 'list' = <factory>) -> None
```

Contenitore del grafico; espone figura, assi e dati numerici.

Attributes
----------
fig, ax: oggetti Matplotlib modificabili direttamente.
counts, edges: array per istogrammi 1D (se disponibili).
artist: artista principale (linea, PathCollection, QuadMesh).

### Proprietà e metodi pubblici

```python
.close(self) -> 'None'
```

Chiude la figura e libera le risorse grafiche.

```python
.save(self, path: 'str | Path', *, dpi: 'int' = 200, **kwargs) -> 'Path'
```

Salva il grafico (PNG, PDF, SVG, ecc.) e restituisce il percorso.

```python
.show(self, *, block: 'bool | None' = None) -> 'None'
```

Apre la finestra Matplotlib nel backend grafico attivo.

## `set_style`

```python
oa.set_style(**kwargs) -> 'dict'
```

Aggiorna lo stile per i grafici creati successivamente.

Parametri: ``figsize``, ``font_size``, ``grid``, ``colors``, ``discarded_color``,
``linewidth``, ``scatter_size``, ``alpha``, ``cmap``.

## `STYLE`

Valore esportato: `dict`.

## `fit_hist`

```python
oa.fit_hist(x, *, model='gauss_flat', bins=80, range=None, p0: 'dict | None' = None, fixed: 'dict | None' = None, bounds: 'dict | None' = None) -> 'FitResult'
```

Fit binned per likelihood di Poisson (chi² di Baker-Cousins).

``x``: campioni grezzi oppure ``Hist1D`` già binned. ``bins``: numero
di bin o bordi espliciti. ``range``: intervallo (min, max). ``p0``:
valori iniziali; ``fixed``: valori da bloccare; ``bounds``: limiti.
I modelli sono elencati in ``MODEL_PARAMS``. N è l'integrale del picco
e B la densità del fondo; il risultato non dipende dalla larghezza del bin.

## `FitResult`

```python
oa.FitResult(model: 'str', params: 'dict[str, float]', errors: 'dict[str, float]', covariance: 'pd.DataFrame', chi2: 'float', ndf: 'int', pvalue: 'float', edges: 'np.ndarray', counts: 'np.ndarray', fixed: 'dict' = <factory>, success: 'bool' = True, message: 'str' = '') -> None
```

Parametri, covarianza, qualità del fit e istogramma utilizzato.

### Proprietà e metodi pubblici

```python
.components(self, x)
```

Densità (totale, segnale, fondo) nei punti x.

```python
.err(self, parameter: 'str') -> 'float'
```

Errore standard di un parametro (zero se fissato).

```python
.expected_counts(self) -> 'np.ndarray'
```

Conteggi integrati previsti bin per bin.

```python
.fwhm(self) -> 'tuple[float, float]'
```

FWHM ed errore stimato per il picco (non per il fondo).

```python
.plot(self, *, xlabel='x', title=None, logy=False, residuals=True, show_components=True, figsize=(9, 6.2)) -> 'PlotResult'
```

Disegna dati, curva di fit, fondo ed eventualmente i residui di deviance.

```python
.table(self) -> 'pd.DataFrame'
```

Tabella completa dei parametri, errori e valori fissati.

## `suggest_peaks`

```python
oa.suggest_peaks(x, *, bins=500, range=None, smooth=2.0, prominence=5.0, max_peaks=15) -> 'pd.DataFrame'
```

Ricerca preliminare dei massimi di uno spettro, senza identificarne la fisica.

## `MODEL_PARAMS`

Valore esportato: `dict`.

## `gauss_pdf`

```python
oa.gauss_pdf(x, mu, sigma)
```

Gaussiana normalizzata sull'intera retta.

## `Calibration`

```python
oa.Calibration(model: 'str', params: 'dict[str, float]', errors: 'dict[str, float]', covariance: 'np.ndarray', chi2: 'float', ndf: 'int', amplitude: 'np.ndarray', error_amplitude: 'np.ndarray', energy: 'np.ndarray') -> None
```

Curva E(A), parametri, errori e punti di calibrazione.

### Proprietà e metodi pubblici

```python
.deriv(self, amplitude, *, step=1e-06)
```

Derivata dE/dA per propagare le incertezze.

```python
.plot(self, *, title='Calibrazione energetica', figsize=(9, 6)) -> 'PlotResult'
```

Disegna punti, calibrazione e residui.

```python
.residuals(self)
```

Residui E_fit(A)-E_nota.

```python
.table(self) -> 'pd.DataFrame'
```

Tabella parametri/valori/errori.

## `fit_calibration`

```python
oa.fit_calibration(amplitude, error_amplitude, energy, *, model='quad0') -> 'Calibration'
```

Fit E(A) con propagazione iterativa degli errori sull'ampiezza.

Richiede almeno il numero di punti corrispondente ai parametri liberi.
I modelli che terminano con 0 passano per l'origine senza inserire il
punto artificiale (0,0) tra le osservazioni.

## `fit_resolution_curve`

```python
oa.fit_resolution_curve(energy, fwhm, error_fwhm, *, quadratic=False)
```

Fit FWHM(E)=sqrt(p0²+p1·E[+p2·E²]). Restituisce (funzione, parametri, errori).

I parametri statistici p1 e p2 sono vincolati non negativi.

## `peak_cut_efficiency`

```python
oa.peak_cut_efficiency(before, after, window, sidebands) -> 'dict'
```

Stima l'efficienza di un taglio sottraendo il fondo dalle bande laterali.

L'errore binomiale è approssimato: la sottrazione di fondo introduce
correlazioni non incluse nella formula. La stima può uscire da [0,1].

## `add_pileup_column`

```python
oa.add_pileup_column(df: 'pd.DataFrame', *, fs: 'float', window: 'float', pretrigger: 'float', count_mask=None, extra_before=0.0, column='pileup.n_altri') -> 'pd.Series'
```

Conta i trigger aggiuntivi nella finestra temporale di ogni evento.

Conta solo gli eventi di ``count_mask`` (di default tutti). L'evento
stesso viene escluso dal conteggio. Usa ``module.triggersample``.
Modifica il DataFrame fornito aggiungendo la colonna indicata.

## `robust_sigma`

```python
oa.robust_sigma(x) -> 'float'
```

Sigma robusta stimata come 1.4826 * MAD.

## `Stabilization`

```python
oa.Stabilization(method: 'str', x_ref: 'float', amp_ref: 'float', polynomial: 'np.poly1d | None' = None, nodes_x: 'np.ndarray | None' = None, nodes_amp: 'np.ndarray | None' = None, used: 'np.ndarray | None' = None) -> None
```

Modello per la correzione moltiplicativa della deriva del guadagno.

### Proprietà e metodi pubblici

```python
.apply(self, amplitude, x)
```

Restituisce le ampiezze stabilizzate, senza modificare gli input.

```python
.gain(self, x)
```

Fattore da applicare all'ampiezza.

```python
.line(self, x)
```

Ampiezza prevista della riga monocromatica per il valore x.

## `fit_stabilization`

```python
oa.fit_stabilization(x, amplitude, select, *, method='baseline', deg=1, nsigma=3.0, n_iter=10, events_per_node=40) -> 'Stabilization'
```

Fit della deriva su una riga nota: funzione di baseline o tempo.

method='baseline': polinomio con clipping iterativo basato sulla MAD.
method='time': mediane mobili su blocchi di ``events_per_node`` eventi.
La maschera ``select`` individua la riga di riferimento.

## `BandCut`

```python
oa.BandCut(center_poly: 'np.poly1d', width_poly: 'np.poly1d', x_range: 'tuple[float, float]', nsigma: 'float', side: 'str', extrapolate: 'str', nodes_x: 'np.ndarray', nodes_y: 'np.ndarray', nodes_sigma: 'np.ndarray') -> None
```

Banda centro ± nsigma·largo(x) per una variabile di forma.

### Proprietà e metodi pubblici

```python
.center(self, x)
```

Posizione della banda.

```python
.lower(self, x)
```

Limite inferiore.

```python
.mask(self, x, y)
```

Seleziona i punti contenuti nella banda/semibanda.

```python
.upper(self, x)
```

Limite superiore.

```python
.width(self, x)
```

Larghezza robusta stimata della banda.

## `fit_band`

```python
oa.fit_band(x, y, select, x_range, *, nbins=10, deg_center=1, deg_width=1, nsigma=3.0, side='both', extrapolate='clamp', min_per_bin=15) -> 'BandCut'
```

Costruisce un taglio di forma che segue centro e dispersione in ampiezza.

Divide i dati in bin quantili, calcola mediana e MAD e fitta due polinomi.
``side``: both, upper, lower. ``extrapolate``: clamp o poly.

## `expected_of_resolution`

```python
oa.expected_of_resolution(ap_power: 'Hist1D', noise_power: 'Hist1D', noise_median_power: 'Hist1D | None' = None) -> 'dict'
```

Stima sigma_OF usando |AP(f)|² e lo spettro di potenza del rumore.

Salta la componente DC e richiede bin allineati. La seconda stima
corregge la mediana per ln(2), assumendo rumore gaussiano stazionario.

## `plot_average_pulse`

```python
oa.plot_average_pulse(root_file, *, name='AP', **kwargs) -> 'PlotResult'
```

Disegna un impulso medio TH1 come curva nel tempo.

## `plot_noise_spectrum`

```python
oa.plot_noise_spectrum(root_file, *, name='ANPS', gain=1.0, **kwargs) -> 'PlotResult'
```

Disegna lo spettro di rumore in sqrt(power)/gain con assi log-log.

La convenzione delle unità dipende da quella dei TH1 prodotti da Octopus.

## `Analysis`

```python
oa.Analysis(source: 'EventDataset | EventView | pd.DataFrame')
```

Sequenza di operazioni applicata in ordine a una sorgente di eventi.

Utilizzo:

    analysis = Analysis(dataset)
    analysis.add_cut("signal", "module.issignal")
    analysis.add_column("amp_ms", "risetime.risetime*1000")
    result = analysis.run()

La sorgente conserva i dati originali; ad ogni esecuzione si crea un
DataFrame di lavoro indipendente. I tagli possono dipendere da colonne
aggiunte ai passi precedenti. Le funzioni anonime sono ammesse, ma il
relativo codice non è serializzabile in una ricetta JSON.

### Proprietà e metodi pubblici

```python
.add_calibration(self, name: 'str', *, amplitude: 'str', calibration: 'Calibration') -> "'Analysis'"
```

Converte un ramo di ampiezza in energia usando una Calibration.

```python
.add_column(self, name: 'str', expression) -> "'Analysis'"
```

Definisce una colonna derivata da espressione o funzione(df).

```python
.add_cut(self, name: 'str', condition) -> "'Analysis'"
```

Aggiunge o sostituisce un taglio: stringa ROOT-like, maschera o funzione(df).

```python
.add_stabilization(self, name: 'str', *, amplitude: 'str', reference: 'str', select: 'str', method='baseline', **kwargs) -> "'Analysis'"
```

Fitta la deriva e aggiunge la colonna stabilizzata ``name``.

``amplitude``: colonna di ampiezza; ``reference``: baseline o tempo;
``select``: condizione che seleziona gli eventi della riga di riferimento.
I parametri aggiuntivi vengono inoltrati a ``fit_stabilization``.

```python
.run(self) -> 'AnalysisResult'
```

Esegue tutte le operazioni in ordine e restituisce AnalysisResult.

```python
.save_recipe(self, path) -> 'Path'
```

Salva una ricetta JSON con passi riproducibili basati su espressioni.

Le funzioni Python e le maschere array non si possono serializzare in
questa modalità e provocano un errore. Il modello di calibrazione viene
registrato tramite il nome e i coefficienti.

## `AnalysisResult`

```python
oa.AnalysisResult(df: 'pd.DataFrame', cutflow: 'CutFlow', models: 'dict' = <factory>) -> None
```

Risultato di una pipeline; dati originali non modificati.

### Proprietà e metodi pubblici

```python
.dataset(self) -> 'EventDataset'
```

Dataset con le colonne derivate e il taglio finale.

```python
.draw(self, expression: 'str', **kwargs)
```

Grafico sui soli eventi selezionati dalla pipeline.

```python
.save_events(self, path) -> 'Path'
```

Salva gli eventi selezionati in CSV, Parquet o pickle.

Parquet richiede un motore aggiuntivo (pyarrow o fastparquet).

```python
.save_summary(self, path) -> 'Path'
```

Salva in JSON il CutFlow e i parametri di calibrazione/stabilizzazione.

**`.selected`** (proprietà)

Eventi sopravvissuti a tutti i tagli.

```python
.table(self) -> 'pd.DataFrame'
```

Tabella degli eventi rimasti dopo ciascun taglio.
