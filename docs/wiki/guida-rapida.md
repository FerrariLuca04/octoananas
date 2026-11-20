# Primo utilizzo

Questa pagina parte da zero: suppone che tu abbia il sorgente di Octoananas e un file `.root`, ma non abbia ancora scritto uno script che utilizza la libreria.

## 1. Organizzare le cartelle

Per esempio:

```text
Documenti/
├── octoananas/              # repository Git della libreria
│   ├── pyproject.toml
│   ├── src/octoananas/
│   └── docs/wiki/
└── analisi-esperimento/     # progetto indipendente
    ├── .venv/
    ├── analisi.py
    └── dati/
        └── misura.root
```

Puoi mantenere il sorgente della libreria fuori dal progetto di analisi. Un'installazione **editable** lo collega all'ambiente Python del progetto.

## 2. Preparare l'ambiente Python

Octoananas richiede **Python 3.10+**. Per Linux, macOS e Windows il metodo consigliato è utilizzare un ambiente virtuale e installare la libreria da una copia del repository.

**Linux/macOS (bash/zsh), dalla cartella del progetto di analisi:**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e /percorso/octoananas
```

**Windows (PowerShell), dalla stessa cartella:**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e "C:\percorso\octoananas"
```

L'opzione `-e` collega il progetto di analisi ai sorgenti della libreria; l'installazione standard si ottiene omettendo `-e`. La directory indicata deve contenere `pyproject.toml`. Se utilizzi fish, cmd.exe, oppure PowerShell blocca l'attivazione, consulta **[Installazione: Linux, macOS e Windows](installazione.md)** per le istruzioni complete.

Verifica che l'import funzioni nell'interprete attivo:

```bash
python -c "import octoananas as oa; print(oa.__version__)"
```

In VS Code seleziona l'interprete dell'ambiente con **Python: Select Interpreter** (`.venv/bin/python` su Linux/macOS, `.venv\Scripts\python.exe` su Windows).

## 3. Esplorare prima di disegnare

Crea `analisi.py`:

```python
import octoananas as oa

percorso = "dati/misura.root"

with oa.open(percorso) as root:
    print(root.summary())
    print("\nAlberi:")
    print(root.trees().to_string(index=False))
    print("\nBranch:")
    print(root.branches().head(30).to_string(index=False))
```

Avvia:

```bash
python analisi.py
```

- `root.summary()` è un riepilogo testuale di file, gruppi e tipi di oggetti.
- `root.trees()` restituisce una tabella dei TTree e delle entries.
- `root.branches()` restituisce i nomi dei branch, che puoi copiare nei grafici e nei tagli.
- `with` chiude il file quando termina il blocco. Carica i dati che ti servono **prima** di uscire dal blocco.

## 4. Creare un dataset e un istogramma

```python
import octoananas as oa

with oa.open("dati/misura.root") as root:
    data = root.dataset()

    print("Entries:", data.entries)
    print("Colonne disponibili:", data.columns[:10])
    print("Tagli iniziali:\n", data.cutflow.table())

    result = data.hist(
        "baseline.RMS",      # variabile sull'asse orizzontale
        bins=120,            # suddivisione dell'istogramma
        logy=True,           # asse dei conteggi logaritmico
        xlabel="RMS [V]",
        title="Rumore sulla baseline",
    )
    result.save("results/rms.png")
    result.close()
```

Il valore `"baseline.RMS"` deve comparire tra i branch del tuo file. Se il tuo file non contiene questo branch, sostituiscilo con uno esistente.

`root.dataset()` sceglie normalmente il gruppo che contiene `module`; altrimenti il gruppo più numeroso. Il dataset raggruppa **solo TTree dello stesso file e con lo stesso numero di entries**.

## 5. Aggiungere un taglio

```python
with oa.open("dati/misura.root") as root:
    data = root.dataset()

    data.add_cut("segnali", "module.issignal")
    data.add_cut("RMS_basso", "baseline.RMS < 0.01")

    print(data.cutflow.table())

    plot = data.hist("optimumfilter.amplitude", bins=150)
    plot.save("results/ampiezze_selezionate.png")
    plot.close()
```

I tagli nominati vengono applicati in AND: un evento deve soddisfarli **tutti**. Il valore `0.01` è solo dimostrativo. Se vuoi provare una condizione temporanea senza aggiungerla al registro dei tagli, usa `data.select("condizione")`.

## 6. Aprire una finestra interattiva

Per un grafico che rimanga aperto e supporti il clic sui punti:

```python
with oa.open("dati/misura.root") as root:
    data = root.dataset()
    plot = data.scatter(
        "timestamp.timefromstartrun",  # x: secondi dall'inizio della run
        "baseline.RMS",                 # y: RMS della baseline
        click=True,
    )
    plot.show()
```

Il backend Matplotlib deve supportare le finestre interattive. `MPLBACKEND=Agg` crea immagini senza interazione; non usarlo per le etichette al clic. Leggi [Grafici e interazione](grafici.md).

## 7. Eseguire gli esempi già inclusi

Nella cartella del repository Octoananas:

```bash
python examples/01_esplora_file.py /percorso/misura.root
python examples/02_grafici_e_tagli.py /percorso/misura.root --out results/grafici
python examples/03_scatter_interattivo.py /percorso/misura.root
python examples/05_fit_sintetico.py --out results/prova_fit.png
```

- `01` esplora il file e non genera figure.
- `02` salva figure usando alcuni branch tipici di Octopus; tali branch devono esistere.
- `03` apre uno scatter interattivo.
- `05` genera dati sintetici e può essere eseguito **senza alcun file ROOT**.

## Documentazione web locale

Il sito della documentazione offre un menu navigabile, ricerca e selettore tra tema scuro e chiaro:

Dalla **radice del repository** (la cartella contenente `mkdocs.yml`), con l'ambiente Python attivo:

```bash
python -m pip install -e ".[docs]"
mkdocs serve
```

Il comando `mkdocs serve` funziona su Linux, macOS e Windows: cambia soltanto la modalità di attivazione dell'ambiente. Per i dettagli consulta [Installazione](installazione.md). La pagina [Pubblicazione](pubblicazione.md) descrive l'eventuale hosting online.

## Dove proseguire

Continua con [Concetti e classi](concetti.md) per capire la differenza tra file, dataset, vista, tagli e risultato del grafico; poi passa a [Grafici](grafici.md) o [Tagli](tagli.md), a seconda dell'operazione che vuoi svolgere.
