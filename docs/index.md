# Octoananas

**Lettura, interrogazione e analisi di file ROOT da Python.**

Octoananas organizza i TTree con lo stesso numero di entries *all'interno di un singolo file*, espone interfacce per selezionare eventi e costruire grafici Matplotlib e fornisce funzioni per l'analisi fisica dei segnali. Il pacchetto usa `uproot` e non richiede CERN ROOT.

![Logo di Octoananas](assets/logo.png){ width="112" }

## Documentazione

| Sezione | Contenuto |
|---|---|
| [Installazione (Linux, macOS, Windows)](wiki/installazione.md) | Ambienti virtuali, installazione standard/editable e backend grafici |
| [Primo utilizzo](wiki/guida-rapida.md) | Apertura file, script di esempio e risultati |
| [Modello dei dati](wiki/concetti.md) | Oggetti pubblici, regole di selezione e ciclo di vita dei dati |
| [Lettura ROOT](wiki/lettura-root.md) | Inventario, gruppi di TTree, selezione branch, metadati |
| [Espressioni e selezioni](wiki/tagli.md) | Sintassi, parametri di selezione, tagli nominati e CutFlow |
| [Grafici](wiki/grafici.md) | Grafici dai TTree, istogrammi ROOT, opzioni Matplotlib, eventi al clic |
| [Analisi fisica](wiki/analisi.md) | Fit, calibrazione, stabilizzazione e funzioni sui segnali |
| [Pipeline](wiki/pipeline.md) | Elaborazioni ordinate, salvataggio dei risultati e ricette |
| [API](wiki/API.md) | Firme e docstring delle funzioni pubbliche |

La [guida alla pubblicazione](wiki/pubblicazione.md) descrive come ospitare il sito su GitHub Pages e quali considerazioni applicare ai repository privati.

## Esempio essenziale

```python
import octoananas as oa

with oa.open("misura.root") as root:
    data = root.dataset()
    plot = data.hist("baseline.RMS", bins=100, logy=True)
    plot.save("results/rms.png")
    plot.close()
```

Il nome del branch deve essere presente nel file. Il grafico utilizza i tagli predefiniti del dataset, se applicabili. Le soglie e i percorsi illustrativi delle guide vanno adattati alla propria acquisizione.
