# Grafici Matplotlib: istogrammi, scatter, TH1, TH2 e TGraph

## 1. Prima di tutto: come nasce un grafico

I metodi grafici restituiscono un oggetto **`PlotResult`**. Octoananas prepara i dati e usa Matplotlib per creare la figura, ma **non la apre automaticamente**.

```python
import octoananas as oa

with oa.open("dati/misura.root") as root:
    data = root.dataset()
    plot = data.hist("baseline.RMS", bins=100)
    plot.save("results/rms.png")
    plot.close()
```

Per vedere la finestra anziché salvare:

```python
plot = data.hist("baseline.RMS")
plot.show()  # richiede un backend Matplotlib con finestra grafica
```

`PlotResult` possiede:

| Proprietà o metodo | Tipo / uso | Significato |
|---|---|---|
| `plot.fig` | `matplotlib.figure.Figure` | Intera figura: può avere uno o più assi. |
| `plot.ax` | `matplotlib.axes.Axes` | Assi principali: permettono di aggiungere linee, titoli e limiti. |
| `plot.counts` | array, dizionario oppure `None` | Conteggi o valori calcolati quando disponibili; con uno scatter colorato per densità contiene i conteggi della griglia 2D. |
| `plot.edges` | array, coppia di array oppure `None` | Bordi dei bin quando disponibili; nello scatter colorato per densità contiene i bordi della griglia nelle unità originali degli assi. |
| `plot.artist` | oggetto grafico Matplotlib | Linea, scatter o immagine principale, se presente. |
| `plot.save(path, dpi=200, **kwargs)` | restituisce `Path` | Salva nel formato scelto dall'estensione (`.png`, `.pdf`, `.svg`, ...). Crea la directory se manca. |
| `plot.show(block=None)` | apre una finestra | Visualizza attraverso il backend grafico Matplotlib corrente. |
| `plot.close()` | chiude la figura | Libera le risorse grafiche della figura. |

## 2. `data.draw`: interfaccia simile a ROOT

Il metodo `draw` interpreta una stringa con una o due variabili:

```python
# Una variabile: crea un istogramma 1D.
data.draw("optimumfilter.amplitude", bins=120)

# Due variabili: y:x (RMS sull'asse y, ampiezza sull'asse x).
data.draw("baseline.RMS:optimumfilter.amplitude", click=False)

# Stesse variabili, ma con una mappa a colori 2D.
data.draw("baseline.RMS:optimumfilter.amplitude",
          kind="hist2d", bins=(100, 80), logz=True)
```

**Ordine importante:** la scrittura ROOT-like è `"y:x"`, mentre il metodo esplicito `data.scatter(x, y)` riceve **prima x e poi y**.

**Firma:** `data.draw(expression, *, y=None, cut="", groups=None, kind="auto", **kwargs)`.

| Parametro | Default | Significato |
|---|---|---|
| `expression` | obbligatorio | Un branch o una formula, oppure `"y:x"` per due dimensioni. |
| `y` | `None` | Ordinata passata separatamente; utile se non vuoi usare `"y:x"`. |
| `cut` | `""` | Condizione extra valida per il grafico corrente, oltre ai tagli già attivi nel dataset. |
| `groups` | `None` | Dizionario `{nome_in_legenda: condizione}` per sovrapporre serie nei grafici 1D o scatter. |
| `kind` | `"auto"` | Con una variabile disegna `hist`; con due variabili disegna `scatter`. Opzioni: `auto`, `hist`, `scatter`, `hist2d`, `profile`. |
| `**kwargs` | — | Opzioni specifiche del metodo grafico richiamato, come `bins`, `logy`, `title`, `click_fields`. |

`root.draw(...)`, `data.draw(...)` e `vista.draw(...)` sono scorciatoie per disegnare file, dataset o una selezione di eventi. `hist2d` e `profile` **non supportano** `groups` nel metodo `draw` di questa versione.

## 3. Istogrammi creati dai TTree: `data.hist`

```python
plot = data.hist(
    "optimumfilter.amplitude",
    cut="module.issignal",
    bins=200,
    range=(0, 3),
    logy=True,
    xlabel="Ampiezza OF",
    ylabel="Conteggi",
    title="Spettro degli impulsi",
)
plot.save("results/ampiezze.png")
plot.close()
```

**Firma:** `data.hist(expression, *, cut="", groups=None, bins=100, range=None, logx=False, logy=False, norm=False, density=False, xlabel=None, ylabel=None, title=None, color=None, alpha=None, linewidth=None, kind="step", xlim=None, ylim=None, grid=None, ax=None, figsize=None)`.

| Parametro | Default | Che cosa controlla |
|---|---|---|
| `expression` | obbligatorio | Valore sull'asse X: branch (`"baseline.RMS"`) oppure formula (`"risetime.risetime * 1000"`). |
| `cut` | `""` | Taglio aggiuntivo, **solo per questo grafico**. |
| `groups` | `None` | Più selezioni sullo stesso grafico; condividono gli stessi bordi dei bin. |
| `bins` | `100` | Numero di bin oppure lista/array dei bordi; per esempio `bins=[0, 1, 2, 5]`. |
| `range` | `None` | Intervallo usato per **costruire i bin**, per esempio `(0, 3)`; gli eventi fuori non vengono conteggiati. |
| `logx` | `False` | Con `True`, crea **bin logaritmici** e imposta l'asse X logaritmico. Richiede valori positivi nella regione utile. |
| `logy` | `False` | Con `True`, imposta logaritmica la scala dei conteggi (asse Y); non cambia il binning. |
| `norm` | `False` | Divide i conteggi per il numero di valori finiti selezionati. La somma dei bin può essere minore di 1 se `range` esclude eventi. |
| `density` | `False` | Trasforma i conteggi in densità con integrale 1 sull'intervallo istogrammato; non si può combinare con `norm=True`. |
| `xlabel`, `ylabel`, `title` | `None` | Testi degli assi e titolo. Il nome dell'espressione viene usato di default per X. |
| `color` | `None` | Colore della serie singola; con più gruppi si usa la palette globale. |
| `alpha` | `None` | Trasparenza della rappresentazione riempita (`0` invisibile, `1` opaco). |
| `linewidth` | `None` | Spessore del contorno in Matplotlib. |
| `kind` | `"step"` | `step` (contorno), `filled`/`stepfilled` (riempito) oppure `bar` (barre). |
| `xlim`, `ylim` | `None` | **Solo limiti visivi** degli assi, per esempio `xlim=(0, 2)`. Non cambiano il calcolo dei bin. |
| `grid` | `None` | `True`/`False` per mostrare/nascondere la griglia. `None` usa lo stile globale. |
| `ax` | `None` | Assi Matplotlib esistenti, per aggiungere il grafico a una figura già creata. |
| `figsize` | `None` | Dimensione figura `(larghezza, altezza)` in pollici, se `ax=None`. |

### `range` oppure `xlim`?

- `range=(0, 3)` **esclude dagli istogrammi** i valori esterni e decide i bordi dei bin.
- `xlim=(0, 3)` **ritaglia la visualizzazione**, ma i conteggi possono derivare da un range più ampio.

### Confrontare segnali e rumore sullo stesso istogramma

```python
plot = data.hist(
    "optimumfilter.amplitude",
    groups={
        "segnali": "module.issignal",
        "rumore": "module.isnoise",
    },
    bins=120,
    norm=True,
)
plot.save("results/confronto.png")
plot.close()
```

`groups` non modifica il dataset. Ogni condizione si combina con la selezione comune e con i tagli del `CutFlow`. `norm=True` confronta le **frazioni** anziché il numero assoluto degli eventi. Se vuoi confrontare conteggi effettivi, lascia `norm=False`.

## 4. Scatter plot: `data.scatter`

Uno scatter mostra ogni evento come un punto `(x, y)`:

```python
plot = data.scatter(
    x="timestamp.timefromstartrun",
    y="baseline.RMS",
    cut="module.issignal",
    title="RMS nel corso della run",
    click=True,
)
plot.show()
```

**Firma:** `data.scatter(x, y, *, cut="", groups=None, show_rest=False, click=True, click_fields=None, click_formatter=None, xlabel=None, ylabel=None, title=None, logx=False, logy=False, xlim=None, ylim=None, color=None, s=None, alpha=None, grid=None, ax=None, figsize=None, color_by_density=False, density_bins=60, density_log=True, cmap=None)`.

| Parametro | Default | Significato |
|---|---|---|
| `x`, `y` | obbligatori | Branch o formule rispettivamente per asse orizzontale e verticale. |
| `cut` | `""` | Taglio comune, applicato in aggiunta alla selezione corrente. |
| `groups` | `None` | Serie separate con etichetta e colore diverso, per esempio `{"segnali": "module.issignal"}`. |
| `show_rest` | `False` | Disegna in grigio i punti non appartenenti alle serie mostrate, compresi quelli fuori dalla selezione corrente; questi punti grigi non sono cliccabili. |
| `click` | `True` | Abilita la scelta dell'evento con clic nella finestra Matplotlib interattiva. |
| `click_fields` | `None` | Colonne da stampare nell'etichetta. Default: `timestamp.timestamp` e `timestamp.timefromstartrun`, **se presenti**. |
| `click_formatter` | `None` | Funzione `(riga_pandas) -> testo` che costruisce l'etichetta; ha precedenza su `click_fields`. |
| `xlabel`, `ylabel`, `title` | `None` | Etichette e titolo. In assenza dei primi due vengono usate le espressioni. |
| `logx`, `logy` | `False` | Scale degli assi. Accettano `True` e, per scatter, anche `"symlog"`. |
| `xlim`, `ylim` | `None` | Coppie `(min, max)` per limitare la vista del grafico. |
| `color` | `None` | Colore se viene disegnata una sola serie. |
| `s` | `None` | Area del marker in punti² Matplotlib, non il suo raggio. |
| `alpha` | `None` | Trasparenza dei punti (`0...1`). |
| `grid` | `None` | Griglia attiva o disattiva. |
| `ax`, `figsize` | `None` | Assi preesistenti o dimensioni della nuova figura. |
| `color_by_density` | `False` | Se `True`, colora ogni punto in base al numero di eventi nella sua cella della griglia 2D, anziché usare un colore uniforme per serie. |
| `density_bins` | `60` | Numero di celle su ciascun asse per la colorazione; si può specificare anche `(nx, ny)`. Ogni dimensione deve essere un intero >= 2. |
| `density_log` | `True` | Scala logaritmica della barra colori dei conteggi; `False` usa la scala lineare. Non modifica la scala degli assi x e y. |
| `cmap` | `None` | Nome di una mappa cromatica Matplotlib, per esempio `"viridis"` o `"plasma"`. `None` usa `STYLE["cmap"]`. Si applica a `color_by_density=True`. |


### Colorazione dei punti in base alla densità locale

Per evidenziare le regioni con più eventi senza coprire i punti con un istogramma
2D, è possibile colorare **i singoli marker** in funzione dei conteggi locali:

```python
plot = data.scatter(
    "optimumfilter.amplitude", "baseline.RMS",
    cut="module.issignal",
    color_by_density=True,
    density_bins=(60, 40),
    density_log=True,
    cmap="viridis",
    click=True,
)
plot.show()
```

La funzione costruisce una griglia 2D, conta quanti eventi selezionati ricadono
in ciascuna cella e assegna a ogni punto il conteggio della propria cella. La
barra a lato indica **eventi per bin**, non una densità normalizzata per unità
di superficie né un'interpolazione continua. Il label della colorbar riporta
anche il numero di bin lungo i due assi (`nx×ny`) e la dimensione dei bin:
`Δx` e `Δy` per assi lineari, oppure il fattore moltiplicativo fra bordi
consecutivi per assi logaritmici. Con scala `symlog`, dove le dimensioni fisiche
variano, il label indica che i bin non sono uniformi.

I punti che ricadono nella stessa cella assumono lo stesso colore. Nessuna
linea di livello viene disegnata.

La griglia segue le coordinate visualizzate: in assi `logx=True` o `logy=True`
le celle sono uniformi nella corrispondente coordinata logaritmica. Se imposti
`xlim` o `ylim`, la griglia è costruita sull'intervallo indicato, escludendo dal
conteggio gli eventi fuori da quell'intervallo. Aumentare `density_bins` riduce
la dimensione delle celle e, in generale, il conteggio per cella.

`show_rest=True` continua a visualizzare in grigio gli eventi esclusi, che non
vengono conteggiati nella densità. Se definisci `groups`, la densità è calcolata
sull'unione degli eventi mostrati, senza contare due volte le entries comuni;
i gruppi sono distinti dalla forma del marker, mentre **il colore rappresenta
sempre il conteggio locale**. Non passare contemporaneamente `color` e
`color_by_density=True`, perché le due opzioni hanno scopi incompatibili.

Il risultato contiene anche i conteggi e i bordi della griglia:

```python
print(plot.counts)      # matrice dei conteggi, forma (nx, ny)
x_edges, y_edges = plot.edges
```

La funzionalità è disponibile anche con `data.draw()` quando il grafico è uno
scatter: `data.draw("baseline.RMS:optimumfilter.amplitude", color_by_density=True)`.
Se `color_by_density=False`, lo scatter conserva il comportamento tradizionale:
un colore per serie (oppure il colore specificato con `color`).

### Etichette degli eventi al clic

Se il file contiene `timestamp.timestamp` e `timestamp.timefromstartrun`, questi due campi vengono mostrati per default. Per aggiungere o rinominare informazioni:

```python
plot = data.scatter(
    "optimumfilter.amplitude", "baseline.RMS",
    click=True,
    click_fields={
        "file.entry": "entry nel file",
        "timestamp.timestamp": "timestamp Unix [s]",
        "timestamp.timefromstartrun": "tempo dalla partenza [s]",
        "baseline.RMS": "RMS [V]",
    },
)
plot.show()
```

Le **chiavi** del dizionario sono colonne effettivamente presenti nel DataFrame. I **valori** sono etichette scelte liberamente per il riquadro informativo. Se il branch non esiste, il codice genera `KeyError`: verifica prima `data.columns`.

In alternativa, passa un elenco di nomi senza rinominarli:

```python
click_fields=["file.entry", "baseline.RMS"]
```

Oppure crea completamente il testo con una funzione:

```python
def mia_etichetta(riga):
    return f"entry: {int(riga['file.entry'])}\nRMS: {riga['baseline.RMS']:.4g}"

plot = data.scatter("optimumfilter.amplitude", "baseline.RMS",
                    click_formatter=mia_etichetta)
plot.show()
```

`riga` è una `pandas.Series` corrispondente all'evento originale. Se molti punti sono sovrapposti, Octoananas sceglie quello più vicino al clic in coordinate schermo.

**Perché il clic non funziona su una PNG?** Il riquadro informativo dipende dagli eventi Matplotlib in una finestra interattiva. Non funziona su immagini statiche né con il backend `Agg`. Su Linux, macOS e Windows verifica la disponibilità di un backend grafico compatibile (ad esempio TkAgg, QtAgg o il backend nativo macOS). Non impostare `MPLBACKEND=Agg` se ti serve una finestra interattiva. Consulta [Installazione e backend grafici](installazione.md#7-finestre-matplotlib-e-grafici-interattivi).

## 5. Istogrammi 2D: `data.hist2d`

Quando ci sono molti punti sovrapposti, un istogramma 2D mostra il numero di eventi in celle del piano `(x,y)`.

```python
plot = data.hist2d(
    "optimumfilter.amplitude", "baseline.RMS",
    bins=(120, 80),
    range=((0, 3), (0, 0.02)),
    logz=True,
    cmap="viridis",
)
plot.save("results/ampiezza_rms_2d.png")
plot.close()
```

**Firma:** `data.hist2d(x, y, *, cut="", bins=(100, 100), range=None, logx=False, logy=False, logz=True, cmap=None, xlabel=None, ylabel=None, title=None, xlim=None, ylim=None, ax=None, figsize=None)`.

| Parametro | Default | Significato |
|---|---|---|
| `x`, `y` | obbligatori | Variabili per i due assi. |
| `cut` | `""` | Selezione aggiuntiva. |
| `bins` | `(100, 100)` | Numero di celle lungo X e Y oppure bordi personalizzati per ciascun asse. |
| `range` | `None` | `((xmin, xmax), (ymin, ymax))`: intervalli utilizzati per costruire le celle. |
| `logx`, `logy` | `False` | Se attivi, assi e bordi dei bin diventano logaritmici. |
| `logz` | `True` | Usa una scala logaritmica per il **colore** (numero di eventi); i bin a zero non hanno colore. |
| `cmap` | `None` | Nome di una colormap Matplotlib; `None` usa la configurazione globale. |
| `xlabel`, `ylabel`, `title` | `None` | Testi del grafico. |
| `xlim`, `ylim` | `None` | Limiti di sola visualizzazione. |
| `ax`, `figsize` | `None` | Assi esistenti o dimensioni figura. |

`logz=True` non modifica gli assi X/Y; modifica solo la relazione tra conteggio e colore.

## 6. Profili: `data.profile`

Un profilo divide X in intervalli e calcola per ciascuno il valore tipico di Y. È utile per studiare, per esempio, come cambia la RMS media o mediana nel tempo.

```python
plot = data.profile("timestamp.timefromstartrun", "baseline.RMS",
                    bins=40, stat="median", min_events=10)
plot.save("results/profilo_rms.png")
plot.close()
```

**Firma:** `data.profile(x, y, *, cut="", bins=30, range=None, stat="median", min_events=5, xlabel=None, ylabel=None, title=None, logx=False, logy=False, color=None, ax=None, figsize=None)`.

| Parametro | Default | Significato |
|---|---|---|
| `x`, `y` | obbligatori | Variabili da correlare: X definisce i bin, Y è la quantità riassunta. |
| `cut` | `""` | Taglio ulteriore. |
| `bins` | `30` | Numero di intervalli in X oppure relativi bordi. |
| `range` | `None` | Intervallo `(xmin,xmax)` utilizzato per i bin. |
| `stat` | `"median"` | `median`: mediana ed errore approssimato da MAD; `mean`: media ed errore standard. |
| `min_events` | `5` | Numero minimo di eventi perché un bin compaia nel grafico. |
| `xlabel`, `ylabel`, `title` | `None` | Testi della figura. |
| `logx`, `logy` | `False` | Scala degli assi; con `logx=True` anche i bin X sono logaritmici. |
| `color` | `None` | Colore dei punti del profilo. |
| `ax`, `figsize` | `None` | Assi esterni o dimensioni figura. |

Il risultato espone `plot.errors` (errori sui valori aggregati) e `plot.n_per_bin` (numero di eventi nei bin effettivamente rappresentati), oltre agli attributi comuni a `PlotResult`.

## 7. Istogrammi e grafici **già presenti** nel file ROOT

**Attenzione alla distinzione:** `data.hist("baseline.RMS")` crea un istogramma a partire dalle entries di uno o più TTree. Invece `root.hist("nome_istogramma")` legge un oggetto **TH1/TH2 già salvato** e restituisce un contenitore, al quale devi chiedere `.plot(...)`.

```python
with oa.open("dati/misura.root") as root:
    print(root.objects(kind="hist1d"))

    h = root.hist("averagepowerspectrum_anps_power")  # Hist1D
    p = h.plot(mode="line", logx=True, logy=True)
    p.save("results/ANPS.png")
    p.close()
```

### `Hist1D.plot(...)`

| Parametro | Default | Funzione |
|---|---|---|
| `mode` | `"stairs"` | `stairs`: gradini corrispondenti ai bin; `line`: curva ai centri; `points`: punti ai centri. |
| `logx`, `logy` | `False` | Assi logaritmici; **non ricostruisce i bin** del TH1 esistente. |
| `color` | `None` | Colore della serie. |
| `xlabel`, `ylabel`, `title` | `None` | Testi, con default generici o nome dell'oggetto. |
| `xlim`, `ylim` | `None` | Regione visualizzata. |
| `label` | `None` | Etichetta per legenda, se sovrapponi curve. |
| `linewidth`, `marker` | `None` | Spessore della linea e simbolo dei punti. |
| `grid` | `None` | Griglia. |
| `ax`, `figsize` | `None` | Assi esterni o figura nuova. |
| `errors` | `False` | Con `mode="points"`, disegna barre d'errore se `True`. |

Un `Hist1D` contiene `name`, `values`, `edges`, `variances` e calcola le proprietà `centers`, `widths`, `errors`. Se non è presente la somma dei pesi quadratici, gli errori sono stimati come radice quadrata dei contenuti non negativi.

### `Hist2D.plot(...)`

| Parametro | Default | Funzione |
|---|---|---|
| `logx`, `logy` | `False` | Scale dei due assi. |
| `logz` | `True` | Scala dei colori logaritmica quando esistono contenuti positivi. |
| `cmap` | `"viridis"` | Palette cromatica Matplotlib. |
| `xlabel`, `ylabel`, `title` | `None` | Testi. |
| `xlim`, `ylim` | `None` | Limiti della vista. |
| `vmin`, `vmax` | `None` | Estremi della scala dei colori; sono valori dei contenuti dei bin, non coordinate. |
| `ax`, `figsize` | `None` | Assi o figura. |

Un `Hist2D` contiene `values` (matrice con forma `[n_x, n_y]`), `xedges`, `yedges` e, se disponibili, `variances`.

### `RootGraph.plot(...)`

| Parametro | Default | Funzione |
|---|---|---|
| `logx`, `logy` | `False` | Scale degli assi. |
| `color`, `marker` | `None` | Colore e simbolo. |
| `xlabel`, `ylabel`, `title`, `label` | `None` | Testi e legenda. |
| `ax`, `figsize` | `None` | Assi esistenti o nuova figura. |
| `linewidth` | `None` | Spessore della linea. |

`RootGraph` contiene `name`, `x`, `y`: sono i dati grafici presenti nel ROOT, non un TTree.

### Sovrapporre due TH1

Per sovrapporre più istogrammi ROOT senza cambiare i loro contenuti, passa gli stessi assi Matplotlib alle due chiamate:

```python
with oa.open("dati/misura.root") as root:
    h1 = root.hist("nome_istogramma_1")
    h2 = root.hist("nome_istogramma_2")

    p = h1.plot(mode="stairs", color="blue", label="campione A")
    h2.plot(mode="stairs", color="red", label="campione B", ax=p.ax)
    p.ax.legend()
    p.save("results/confronto.png")
    p.close()
```

I nomi `nome_istogramma_1` e `nome_istogramma_2` sono **segnaposto**: sostituiscili con nomi ottenuti da `root.objects(kind="hist1d")`.

## 8. Stile globale e personalizzazione Matplotlib

```python
oa.set_style(figsize=(11, 6), font_size=12, grid=True,
             colors=("#1f77b4", "#ff7f0e"), scatter_size=5)
```

| Opzione `set_style` | Default | Significato |
|---|---|---|
| `figsize` | `(9.0, 5.5)` | Dimensione della figura in pollici. |
| `font_size` | `11` | Dimensione base di testi e assi. |
| `grid` | `True` | Mostra la griglia. |
| `colors` | tupla di 5 colori | Palette per più serie. |
| `discarded_color` | `"#b9bbc0"` | Colore degli eventi fuori dalle serie se `show_rest=True`. |
| `linewidth` | `1.5` | Spessore delle linee. |
| `scatter_size` | `8` | Area predefinita dei marker. |
| `alpha` | `0.75` | Trasparenza predefinita degli scatter. |
| `cmap` | `"viridis"` | Palette per gli istogrammi 2D da TTree. |

`oa.STYLE` è il dizionario corrente; `oa.set_style(...)` aggiorna i default **dei grafici successivi**. Un'opzione passata direttamente al metodo grafico, quando supportata, ha la precedenza.

Puoi personalizzare ogni dettaglio usando Matplotlib, senza modificare Octoananas:

```python
p = data.hist("baseline.RMS")
p.ax.set_title("Titolo personalizzato")
p.ax.axvline(0.005, linestyle="--", color="red", label="riferimento")
p.ax.legend()
p.save("results/personalizzato.svg")
p.close()
```

Per i comandi da shell consulta [Comandi CLI](terminale.md); per i problemi di backend consulta [Problemi frequenti](problemi-frequenti.md).
