# Octoananas

**Libreria Python per leggere, interrogare, visualizzare e analizzare file ROOT prodotti da Octopus (e file ROOT compatibili).** Non richiede Jupyter né il framework CERN ROOT. I grafici usano Matplotlib; gli esempi sono tutti script `.py`.

📖 **[Read the full documentation](https://ferrariluca04.github.io/octoananas/)**

## Funzioni principali

- **Esplorazione ROOT:** elenchi di TTree, branch e oggetti TH1/TH2/TGraph, anche in sottocartelle.
- **Dataset per entries:** tutti i TTree con lo stesso numero di entries nello *stesso file* vengono raggruppati per posizione. I gruppi con lunghezze differenti restano separati.
- **Interrogazioni:** espressioni `albero.ramo`, operatori `&&`, `||`, `!`, confronti e funzioni matematiche; tagli nominati con CutFlow.
- **Grafici:** istogrammi 1D e 2D, scatter, profili, confronti tra selezioni, assi logaritmici, stili modificabili, salvataggio in PNG/PDF/SVG.
- **Clic sui punti:** gli scatter possono mostrare etichette dei singoli eventi (per default `timestamp.timestamp` e `timestamp.timefromstartrun`). L'interazione avviene nella finestra di Matplotlib, senza widget Jupyter.
- **Analisi fisica:** fit dei picchi, calibrazioni energetiche, risoluzione, pile-up, stabilizzazione, tagli di forma, analisi di rumore e impulso medio.
- **Pipeline:** trasformazioni e selezioni riproducibili, riepiloghi, ricette JSON e CSV/Parquet.
- **CLI:** `octoananas inspect`, `octoananas plot` e `octoananas hist`, anche da terminale senza un editor.

## Installazione (Linux, macOS, Windows)

Octoananas richiede **Python 3.10 o superiore**. Si consiglia un ambiente virtuale (`venv`) per isolare le dipendenze. I comandi seguenti si eseguono dalla **radice del repository** (la directory che contiene `pyproject.toml`).

**Linux e macOS — bash/zsh:**

```bash
cd /percorso/octoananas
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[test]"
```

Su Linux con shell **fish**, sostituisci l'attivazione con `source .venv/bin/activate.fish`.

**Windows — PowerShell:**

```powershell
cd C:\percorso\octoananas
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
```

Sul **Prompt dei comandi (cmd.exe)**, attiva l'ambiente con `.venv\Scripts\activate.bat`. Se PowerShell blocca lo script di attivazione, è possibile installare senza attivarlo tramite `.\.venv\Scripts\python.exe -m pip install -e ".[test]"`.

L'opzione **`-e` (editable)** mantiene collegato il pacchetto ai file sorgente locali. Per installarlo senza collegamento editable, usa `python -m pip install .` nello stesso ambiente. Per installarlo da un altro progetto indica il percorso della cartella Octoananas invece di `.`.

Per la procedura completa, la configurazione di VS Code, la scelta dell'interprete e gli errori comuni consulta la **[guida all'installazione multipiattaforma](docs/wiki/installazione.md)**.

I grafici interattivi richiedono un backend Matplotlib con interfaccia grafica (ad esempio Tk, Qt oppure quello nativo macOS). Il backend `Agg` consente di salvare immagini ma non di interagire con i punti. **Jupyter e CERN ROOT non sono richiesti.**

## Avvio rapido

```python
import matplotlib.pyplot as plt
import octoananas as oa

with oa.open("Processed_20261021T172610_000386_14.root") as root:
    print(root.summary())
    print(root.trees())
    print(root.objects(kind="hist2d"))

    data = root.dataset()  # gruppo che contiene il TTree 'module'

    # Ampiezza su eventi di segnale con taglio sulla qualità
    result = data.draw(
        "optimumfilter.amplitude",
        cut="module.issignal && baseline.RMS < 0.01",
        bins=120, logy=True,
    )
    result.save("results/ampiezza.png")
    result.close()

    # Grafico: sintassi ROOT y:x, dati da due TTree diversi
    scatter = data.draw(
        "baseline.RMS:optimumfilter.amplitude",
        cut="module.issignal",
        click_fields={
            "timestamp.timestamp": "timestamp",
            "timestamp.timefromstartrun": "tempo run [s]",
            "baseline.RMS": "rumore RMS",
        },
    )
    plt.show()

    # TH1 e TH2 esistenti nel file
    hist = root.hist("averagepowerspectrum_anps_power")
    hist.plot(mode="line", logx=True, logy=True).save("results/anps.png")
    root.hist("averagepowerspectrum_anps_power_freq").plot(logz=True).save("results/anps_2d.png")
```

Il lettore usa **la stessa posizione dell'entry** per raggruppare i TTree: questa convenzione è appropriata per i file Octopus allineati, ma *non* vale automaticamente per ROOT prodotti da altri programmi.

### Tagli predefiniti

Per default si applica `module.good` *quando presente*, senza eliminare gli eventi dalla tabella originale. I filtri possono essere modificati:

```python
# Modifica i default per le aperture successive
# I limiti fisici qui sotto sono puramente illustrativi: scegliere quelli appropriati.
oa.configure(default_cuts={
    "validi": "module.good",
    "rms": "baseline.RMS < 0.01",
})

with oa.open("file.root") as root:
    data = root.dataset()
    print(data.cutflow.table())
    print("Eventi originali:", len(data.raw))
    print("Eventi dopo filtri:", len(data.selected))
    unfiltered = root.dataset(apply_defaults=False)
```

I tagli che richiedono colonne assenti vengono saltati, salvo `strict_default_cuts=True`. Se si richiede una lettura selettiva (`columns=[...]`), includere i branch necessari ai filtri oppure scegliere `apply_defaults=False`.

### Comandi da terminale

```bash
octoananas inspect /percorso/file.root --branches

octoananas plot /percorso/file.root 'optimumfilter.amplitude' \
  --cut 'module.issignal && baseline.RMS < 0.01' --bins 200 --logy \
  --save risultati/ampiezza.png

octoananas plot /percorso/file.root 'baseline.RMS:optimumfilter.amplitude' \
  --kind hist2d --bins 150 --logz --save risultati/heatmap.png

# Disegna direttamente un oggetto TH1 o TH2 già presente nel file ROOT
octoananas hist /percorso/file.root averagepowerspectrum_anps_power \
  --mode line --logx --logy --save risultati/anps.png

octoananas hist /percorso/file.root averagepowerspectrum_anps_power_freq \
  --logz --save risultati/anps_2d.png
```

Il salvataggio non richiede un ambiente grafico; per aprire una finestra interattiva usare `--show` o non specificare `--save`.

### Test

```bash
python -m pytest -q
```

Per abilitare anche il test d'integrazione sul file ROOT di esempio:

**Linux/macOS (bash/zsh):**

```bash
export OCTOANANAS_SAMPLE_ROOT=/percorso/Processed_20261021T172610_000386_14.root
python -m pytest -q
```

**Windows (PowerShell):**

```powershell
$env:OCTOANANAS_SAMPLE_ROOT = "C:\percorso\Processed_20261021T172610_000386_14.root"
python -m pytest -q
```

Per cmd.exe e altre shell consulta [Comandi da terminale](docs/wiki/terminale.md#6-eseguire-i-test).

Il test verrà saltato se mancano `uproot` o il file indicato. È possibile verificarne i risultati tramite `pytest -rs`.

## Documentazione

La documentazione tecnica si trova in [`docs/`](docs/index.md) e può essere consultata anche come sito MkDocs Material. Il manuale comprende guide d'uso, descrizione completa dei parametri, riferimento API ed esempi eseguibili.

```bash
python -m pip install -e '.[docs]'
mkdocs serve
```

Il sito viene aperto localmente su `http://127.0.0.1:8000/`. Il tema **scuro** è predefinito e può essere sostituito con il tema chiaro tramite il selettore nell'intestazione.

- [Introduzione e indice](docs/wiki/README.md)
- [Installazione: Linux, macOS e Windows](docs/wiki/installazione.md)
- [Primo utilizzo](docs/wiki/guida-rapida.md)
- [Modello dei dati](docs/wiki/concetti.md)
- [Lettura ROOT](docs/wiki/lettura-root.md)
- [Selezioni e tagli](docs/wiki/tagli.md)
- [Grafici](docs/wiki/grafici.md)
- [Analisi fisica](docs/wiki/analisi.md)
- [Pipeline](docs/wiki/pipeline.md)
- [Riferimento API](docs/wiki/API.md)
- [Pubblicazione con GitHub Pages](docs/wiki/pubblicazione.md)

**Repository privato:** il sito locale non viene pubblicato online. La pubblicazione GitHub Pages richiede configurazione e un piano idoneo; la visibilità del sito può essere pubblica anche quando il codice è privato.

Gli esempi eseguibili si trovano in [`examples/`](examples/), i test in [`tests/`](tests/).
