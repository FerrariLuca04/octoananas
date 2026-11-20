# Comandi da terminale: senza Jupyter

Octoananas fornisce una **CLI** (command-line interface). Una CLI è un programma che riceve comandi e argomenti dal terminale. Puoi usarla anche senza scrivere un file Python.

## 1. Preparare il terminale

Attiva l'ambiente virtuale **in cui è installato Octoananas**. Il comando dipende dalla shell:

| Sistema / shell | Attivazione dalla directory del progetto |
|---|---|
| Linux/macOS, bash/zsh | `source .venv/bin/activate` |
| Linux, fish | `source .venv/bin/activate.fish` |
| Windows, PowerShell | `.\.venv\Scripts\Activate.ps1` |
| Windows, cmd.exe | `.venv\Scripts\activate.bat` |

Se l'ambiente non è attivo, puoi invocare direttamente il suo Python. Consulta la [guida all'installazione](installazione.md) per le istruzioni e per la gestione delle policy PowerShell.

Se hai installato il pacchetto con `pip install -e ...`, questi due avvii sono equivalenti:

```bash
octoananas --help
python -m octoananas --help
```

Per ogni sottocomando puoi chiedere le opzioni disponibili:

```bash
octoananas inspect --help
octoananas plot --help
octoananas hist --help
```

## 2. `inspect`: vedere cosa contiene il file

```bash
octoananas inspect /percorso/misura.root --branches
```

| Parte | Obbligatoria? | Significato |
|---|---|---|
| `inspect` | sì | Sceglie il comando di esplorazione. |
| `/percorso/misura.root` | sì | Percorso del file ROOT. |
| `--branches` | no | Mostra anche la tabella dei branch di tutti i TTree. |

Il risultato viene **stampato nel terminale**: gruppi con relativi numeri di entries, elenco degli oggetti e, se richiesto, branch. Non modifica il file.

## 3. `plot`: creare un grafico da uno o più TTree

```bash
octoananas plot /percorso/misura.root \
  'baseline.RMS:optimumfilter.amplitude' \
  --cut 'module.issignal' \
  --kind hist2d --bins 100 --logz \
  --save results/ampiezza_rms.png
```

Il separatore `:` segue la sintassi **`y:x`**. Il comando utilizza il dataset selezionato dai TTree con lo stesso numero di entries.

| Opzione | Default | Significato |
|---|---|---|
| `plot` | obbligatorio | Crea un grafico dai branch. |
| `file` | obbligatorio | Percorso del file ROOT. |
| `expression` | obbligatorio | `x` per istogramma 1D oppure `'y:x'` per scatter/istogramma 2D. |
| `--group NUMERO` | automatico | Gruppo di TTree scelto per il **numero di entries**. |
| `--cut 'CONDIZIONE'` | nessun taglio aggiuntivo | Selezione ROOT-like; scrivila tra virgolette per proteggerla dalla shell. |
| `--kind TIPO` | `auto` | `auto`, `hist`, `scatter`, `hist2d`, `profile`. `auto`: istogramma con una variabile; scatter con due. |
| `--bins N` | `100` | Numero di bin per istogrammi 1D/2D e profili. Non modifica gli scatter. |
| `--logx` | spento | Asse X logaritmico. |
| `--logy` | spento | Asse Y logaritmico. |
| `--logz` | spento | Scala colori logaritmica nei grafici `hist2d`. |
| `--raw` | spento | Non applica i tagli automatici del dataset, per esempio `module.good`. |
| `--title 'TESTO'` | automatico | Titolo personalizzato. |
| `--save PERCORSO` | assente | Salva un file `.png`, `.pdf`, `.svg` ecc. |
| `--show` | spento | Mostra anche la finestra interattiva. |

Se non specifichi `--save`, il programma tenta di aprire la finestra Matplotlib. Se specifichi `--save`, normalmente salva e termina; aggiungi `--show` se vuoi anche visualizzare. La libreria crea la cartella di destinazione se manca.

**Esempio istogramma:**

```bash
octoananas plot /percorso/misura.root 'baseline.RMS' \
  --cut 'module.issignal' --bins 150 --logy \
  --save results/rms.png
```

## 4. `hist`: disegnare un oggetto ROOT già presente

```bash
octoananas hist /percorso/misura.root \
  averagepowerspectrum_anps_power \
  --mode line --logx --logy --save results/ANPS.png
```

| Parte / opzione | Default | Significato |
|---|---|---|
| `hist` | obbligatorio | Legge un TH1, TH2 o TGraph già presente nel file. |
| `file` | obbligatorio | Percorso del file ROOT. |
| `name` | obbligatorio | Nome dell'oggetto da leggere, visibile con `inspect`. |
| `--mode` | `stairs` | Per TH1: `stairs`, `line` oppure `points`. Non cambia un TH2 o TGraph. |
| `--logx`, `--logy` | spenti | Assi logaritmici. |
| `--logz` | spento | Scala colori logaritmica per TH2. |
| `--title` | nome dell'oggetto | Titolo alternativo. |
| `--save`, `--show` | assenti | Salvataggio e visualizzazione, come per `plot`. |

Per i TH2 il comando utilizza la rappresentazione a colori. Per un TGraph utilizza la curva salvata in ROOT. **`hist` non applica tagli ai singoli eventi**: l'oggetto contiene già i bin o i punti memorizzati nel file.

## 5. Eseguire gli script `.py` di esempio

Il progetto fornisce esempi già pronti nella cartella `examples/`:

| Script | Scopo | Esecuzione |
|---|---|---|
| `01_esplora_file.py` | Elenca TTree, branch, TH1/TH2. | `python examples/01_esplora_file.py file.root` |
| `02_grafici_e_tagli.py` | Salva istogrammi e grafici usando branch tipici Octopus. | `python examples/02_grafici_e_tagli.py file.root --out results/grafici` |
| `03_scatter_interattivo.py` | Apre finestra con informazioni al clic. | `python examples/03_scatter_interattivo.py file.root` |
| `04_pipeline.py` | Tagli, colonna derivata e output CSV/JSON. | `python examples/04_pipeline.py file.root --out results/pipeline` |
| `05_fit_sintetico.py` | Esegue un fit di dati inventati; non richiede ROOT. | `python examples/05_fit_sintetico.py --out results/fit.png` |
| `06_figura_th1.py` | Legge un TH1/TH2 dal ROOT. | `python examples/06_figura_th1.py file.root NOME --save results/h.png` |
| `07_controllo_octopus.py` | Grafici diagnostici per valutare soglie dopo il primo passaggio Octopus. | `python examples/07_controllo_octopus.py file.root --out results/controlli` |

Esegui questi script dalla **radice del repository** se vuoi usare i percorsi `examples/...` esattamente come scritti. I branch specifici richiesti da ogni esempio devono essere presenti nel tuo file ROOT.

## 6. Eseguire i test

Installa le dipendenze facoltative:

```bash
python -m pip install -e '.[test]'
python -m pytest -q
```

Se possiedi un file ROOT reale da usare per i test di integrazione:

**Linux/macOS, bash/zsh:**

```bash
OCTOANANAS_SAMPLE_ROOT=/percorso/misura.root python -m pytest -rs
```

**Windows, PowerShell:**

```powershell
$env:OCTOANANAS_SAMPLE_ROOT = "C:\percorso\misura.root"
python -m pytest -rs
```

**Windows, cmd.exe:**

```bat
set "OCTOANANAS_SAMPLE_ROOT=C:\percorso\misura.root"
python -m pytest -rs
```

I comandi impostano la variabile d'ambiente `OCTOANANAS_SAMPLE_ROOT`, utilizzata dai test di integrazione. Il file ROOT resta fuori dal repository Git.
