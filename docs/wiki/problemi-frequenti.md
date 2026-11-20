# Problemi frequenti e controlli rapidi

Questa pagina riunisce gli errori più comuni nell'uso di Octoananas da terminale o VS Code.

## `ModuleNotFoundError: No module named 'octoananas'`

**Significato:** l'interprete Python con cui esegui lo script non vede il pacchetto.

**Verifica:**

```bash
python -c "import sys; print(sys.executable)"
python -c "import octoananas; print(octoananas.__file__)"
```

Il primo comando funziona su tutte le piattaforme e mostra l'interprete realmente eseguito. Se il secondo comando fallisce, attiva l'ambiente desiderato e installa il pacchetto dalla directory che contiene `pyproject.toml`:

```bash
python -m pip install -e /percorso/del/repository/octoananas
```

**Su Windows** sostituisci il percorso POSIX con un percorso Windows, per esempio `python -m pip install -e "C:\percorso\octoananas"`. Se non riesci ad attivare PowerShell, puoi installare con `.\.venv\Scripts\python.exe -m pip install -e "C:\percorso\octoananas"`.

In VS Code seleziona l'interprete dell'ambiente: `.venv/bin/python` su Linux/macOS oppure `.venv\Scripts\python.exe` su Windows. Vedi [Installazione](installazione.md).

## `FileNotFoundError` durante `oa.open(...)`

**Significato:** il percorso indicato non esiste nella directory di lavoro, oppure il nome non è corretto.

**Verifica:**

```python
from pathlib import Path
print(Path.cwd())  # directory di lavoro dello script
print(Path("dati/misura.root").resolve())
```

Prova un percorso assoluto se non sei certo della directory corrente.

## `KeyError`: branch non presente

**Significato:** un'espressione cita un branch che non appartiene al gruppo di TTree corrente o che non è stato caricato con `columns=[...]`.

**Verifica:**

```python
print(root.trees())
print(root.branches())
print(data.columns)
```

Ricorda di scrivere il nome completo, ad esempio `baseline.RMS`, con maiuscole e minuscole corrette. Se usi `columns=...`, aggiungi esplicitamente tutti i branch necessari a disegno, tagli ed etichette cliccabili.

## Il file ha molti TTree ma ne vedo solo alcuni

**Motivo possibile:** TTree con numeri differenti di entries vengono suddivisi in dataset separati.

```python
print(root.groups)
print(root.trees())
```

Seleziona un gruppo specifico con `root.dataset(entries=NUMERO)`; non esiste un'unione automatica di gruppi incompatibili.

## `data.df` contiene più eventi rispetto a `data.selected`

È il comportamento previsto. `data.df` contiene tutte le entries caricate; `data.selected` applica i tagli nominati del CutFlow. Controlla:

```python
print(data.cutflow.table())
```

Per ignorare i tagli iniziali crea `root.dataset(apply_defaults=False)`; per ignorare temporaneamente **tutti** i tagli correnti usa `data.view(include_defaults=False)`.

## I clic sugli scatter non mostrano etichette

- Hai disegnato un vero **scatter** (`data.scatter(...)` o `data.draw("y:x")`)? Le etichette sono previste per gli scatter, non per ogni grafico.
- Hai impostato `click=True`?
- Stai usando una finestra Matplotlib interattiva anziché PNG/PDF/SVG?
- Hai utilizzato `plot.show()` o `plt.show()`?
- Se hai configurato `MPLBACKEND=Agg`, rimuovilo per lavorare con una GUI.
- Se hai impostato `click_fields`, tutti i nomi devono esistere in `data.columns`.

## Il grafico logaritmico è vuoto o genera avvisi

La scala logaritmica necessita di valori positivi. Verifica il segno e i valori dei dati. `logx=True` sugli istogrammi **costruisce anche bin logaritmici**. `logy=True` cambia soltanto l'asse dei conteggi. `logz=True` sui TH2 riguarda i colori; i bin a zero vengono mascherati.

## `range` e `xlim` danno risultati differenti

È normale: `range` cambia quali valori vengono utilizzati per i bin. `xlim` limita la porzione disegnata dell'asse. Per i TH1 già letti da ROOT, `logx` non ricostruisce i bordi originali.

## Il grafico viene salvato ma non compare una finestra

Per progetto, i metodi non richiamano `plt.show()` automaticamente. Usa `plot.show()` in uno script oppure il flag CLI `--show`. Con `MPLBACKEND=Agg` puoi salvare figure anche senza display grafico.

## Il fit fallisce o dà parametri poco realistici

Controlla: intervallo corretto, almeno cinque bin, conteggi non negativi, numero di eventi sufficiente, modello adeguato, stime iniziali (`p0`) e limiti (`bounds`). Un fit convergente non garantisce che il modello sia fisicamente appropriato.

## Un comando presente nella Wiki non funziona nella mia versione

Questa Wiki è riferita alla **versione 0.1.0 dell'archivio originale**. Controlla la versione installata:

```bash
python -c "import octoananas; print(octoananas.__version__)"
```

Con un'installazione editable il codice locale può essere cambiato dopo la pubblicazione della Wiki. Per verificare una firma, leggi il file sorgente corrispondente o usa il riferimento [API](API.md).
