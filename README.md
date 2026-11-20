# Octoananas

**Libreria Python per leggere, interrogare, visualizzare e analizzare file ROOT prodotti da Octopus (e file ROOT compatibili).** Non richiede Jupyter né il framework CERN ROOT. I grafici usano Matplotlib; gli esempi sono tutti script `.py`.

## Funzioni principali

- **Esplorazione ROOT:** elenchi di TTree, branch e oggetti TH1/TH2/TGraph, anche in sottocartelle.
- **Dataset per entries:** tutti i TTree con lo stesso numero di entries nello *stesso file* vengono raggruppati per posizione. I gruppi con lunghezze differenti restano separati.
- **Interrogazioni:** espressioni `albero.ramo`, operatori `&&`, `||`, `!`, confronti e funzioni matematiche; tagli nominati con CutFlow.
- **Grafici:** istogrammi 1D e 2D, scatter, profili, confronti tra selezioni, assi logaritmici, stili modificabili, salvataggio in PNG/PDF/SVG.
- **Clic sui punti:** gli scatter possono mostrare etichette dei singoli eventi (per default `timestamp.timestamp` e `timestamp.timefromstartrun`). L'interazione avviene nella finestra di Matplotlib, senza widget Jupyter.
- **Analisi fisica:** fit dei picchi, calibrazioni energetiche, risoluzione, pile-up, stabilizzazione, tagli di forma, analisi di rumore e impulso medio.
- **Pipeline:** trasformazioni e selezioni riproducibili, riepiloghi, ricette JSON e CSV/Parquet.
- **CLI:** `octoananas inspect`, `octoananas plot` e `octoananas hist`, anche da terminale senza un editor.

## Installazione su Arch Linux

È consigliato Python >=3.10 in un ambiente virtuale:

```bash
cd octoananas
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[test]'
```

Per i grafici interattivi serve un backend Matplotlib installato sul sistema (ad esempio TkAgg con `tk` o QtAgg con PyQt/PySide). Su Arch Linux, la disponibilità dipende dal metodo con cui Python è stato installato. Un semplice `plt.show()` apre la finestra con zoom, pan e clic sui punti. **Nessun pacchetto Jupyter/ipympl è richiesto.**

Se l'ambiente non ha accesso a Internet, installare le dipendenze da un mirror o una cache locale. Il progetto contiene il codice sorgente, ma non include i pacchetti terzi.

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

```bash
export OCTOANANAS_SAMPLE_ROOT=/percorso/Processed_20261021T172610_000386_14.root
python -m pytest -q
```

Il test verrà saltato se mancano `uproot` o il file indicato. È possibile verificarne i risultati tramite `pytest -rs`.

## Documentazione e sviluppo

La Wiki è in [`docs/wiki/`](docs/wiki/README.md) e descrive tutte le funzioni pubbliche, i parametri e il comportamento, con esempi Python:

- [Lettura ROOT](docs/wiki/lettura-root.md)
- [Grafici e interazione](docs/wiki/grafici.md)
- [Tagli e interrogazioni](docs/wiki/tagli.md)
- [Analisi fisica](docs/wiki/analisi.md)
- [Pipeline e salvataggio](docs/wiki/pipeline.md)
- [Riferimento completo API](docs/wiki/API.md)

Gli esempi eseguibili sono in [`examples/`](examples/). **Non sono presenti file `.ipynb`.** Il codice è organizzato in moduli sotto `src/octoananas` e i test in `tests`.

### Limiti della versione 0.1

- TTree con lo stesso numero di entries vengono uniti per posizione; non si verificano timestamp/ID in questa versione perché la corrispondenza è garantita dal produttore Octopus.
- I branch vettoriali e jagged vengono ignorati dal DataFrame generale: il lettore è strutturato per estenderli in futuro.
- Un singolo dataset non comprende TTree con numeri di entries diversi, né file ROOT differenti.
- Non sono ancora portate le analisi avanzate delle coincidenze multi-canale, degli heater e del confronto tra run presenti nella libreria originale.
- I grafici cliccabili funzionano solo quando Matplotlib usa un backend interattivo. Le immagini statiche PNG/PDF/SVG non conservano l'interazione.
- La libreria carica in memoria il gruppo richiesto al primo accesso. Per file grandi utilizzare la proiezione selettiva dei branch con `root.dataset(columns=[...])`.

## Provenienza delle funzionalità

I moduli prendono ispirazione da `01_settaggi_octopus.ipynb`, `analisi_singolo_canale.ipynb` e `analisi_lib.py`: workflow di qualità, slope, pile-up, impulsi medi, ANPS, optimum filter, fit, calibrazione e analisi degli eventi. I sorgenti sono stati riorganizzati e riscritti per un uso da script, senza importazioni Jupyter.

## Licenza

MIT, vedere [LICENSE](LICENSE).
