# Installazione

Octoananas è distribuito come **pacchetto Python installabile** e può essere utilizzato su Linux, macOS e Windows. La libreria non richiede Jupyter Notebook e non richiede l'installazione di CERN ROOT: la lettura dei file `.root` utilizza `uproot`.

Questa guida distingue la **preparazione dell'ambiente Python**, uguale nel principio su tutte le piattaforme, dall'**installazione del pacchetto** e dalle esigenze dei grafici interattivi. I comandi sono riferiti alla versione **0.1.0** del repository.

> **Stato della compatibilità.** Il progetto dichiara Python >=3.10 e usa librerie disponibili su più sistemi operativi. Ciò non implica che tutte le combinazioni di sistema operativo, versione Python e backend grafico siano state testate. Esegui i test nella piattaforma che utilizzi; consulta [Contribuire](contribuire.md).

## 1. Requisiti

| Componente | Requisito | Note |
|---|---|---|
| Python | versione **3.10 o superiore** | Verifica la versione prima di creare il virtual environment. |
| `pip` | disponibile per l'interprete utilizzato | L'installazione scarica le dipendenze Python dichiarate in `pyproject.toml`. |
| Codice sorgente | directory del repository Octoananas | Deve contenere `pyproject.toml` e `src/octoananas/`. |
| Connessione di rete | normalmente necessaria alla prima installazione | In alternativa si può usare una cache o un mirror di pacchetti. |
| Git | facoltativo per l'uso, consigliato per lo sviluppo | Serve a clonare il repository e contribuire alle modifiche. |

Tra le dipendenze principali figurano NumPy, pandas, SciPy, Matplotlib e uproot. L'installazione tramite `pip` tenta di risolverle automaticamente. Un interprete Python compatibile deve essere già installato: su Windows si può usare l'installer ufficiale Python, su macOS l'installer ufficiale o un gestore di pacchetti, su Linux il gestore di pacchetti della distribuzione. La procedura di installazione di Python varia da sistema a sistema.

Verifica che Python sia disponibile:

**Linux/macOS:**

```bash
python3 --version
```

**Windows (PowerShell/cmd):**

```powershell
py -3 --version
```

> Se `python3` non è disponibile ma `python` identifica correttamente Python 3.10+, puoi usare `python` per creare l'ambiente. Su Windows, se il comando `py` non è disponibile, usa `python` dopo aver verificato che punti all'interprete desiderato.

## 2. Perché utilizzare un ambiente virtuale?

Un **ambiente virtuale** è una directory che contiene un interprete Python e uno spazio di installazione separato per i pacchetti. Evita di mescolare le dipendenze di progetti indipendenti e non richiede di modificare l'installazione Python di sistema.

Nel manuale il suo nome è `.venv/`. È una convenzione, non un nome obbligatorio. Git non deve versionare questa directory. **Ogni ambiente virtuale deve installare Octoananas separatamente**; è invece possibile collegare tutti gli ambienti alla stessa cartella sorgente della libreria.

L'attivazione non è obbligatoria: serve a rendere accessibili `python`, `pip` e `octoananas` dell'ambiente tramite i comandi brevi. È anche possibile chiamare l'interprete direttamente (`.venv/bin/python` su Linux/macOS, `.venv\Scripts\python.exe` su Windows).

## 3. Installazione per lo sviluppo del pacchetto

Scegli questa procedura se vuoi **modificare il codice di Octoananas**, eseguire i test oppure lavorare direttamente nel repository Git.

Apri il terminale nella **directory radice del repository**, dove è presente `pyproject.toml`.

### Linux — bash o zsh

```bash
cd /percorso/octoananas
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[test]"
```

Se usi la shell **fish**, cambia solo il comando di attivazione:

```fish
source .venv/bin/activate.fish
```

### macOS — Terminale con zsh o bash

```bash
cd /percorso/octoananas
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[test]"
```

Su macOS `python3` è il comando tipico per l'interprete installato separatamente dal sistema. Usa un Python **3.10+** verificato con `python3 --version`.

### Windows — PowerShell

```powershell
cd C:\percorso\octoananas
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
```

**Se l'attivazione è bloccata dalla policy di PowerShell**, non devi modificare le impostazioni di sicurezza per installare la libreria. Esegui direttamente:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\python.exe -m pytest -q
```

### Windows — Prompt dei comandi (cmd.exe)

```bat
cd C:\percorso\octoananas
py -3 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -e ".[test]"
```

**Significato dei comandi:**

| Comando | Comportamento |
|---|---|
| `python3 -m venv .venv` / `py -3 -m venv .venv` | Crea l'ambiente usando l'interprete selezionato. |
| `source .../activate` / `Activate.ps1` / `activate.bat` | Attiva l'ambiente nella shell corrente. |
| `python -m pip install -e ".[test]"` | Installa Octoananas in **editable mode** e aggiunge le dipendenze dei test. |
| `python -m pip install -e ".[docs,test]"` | Aggiunge anche MkDocs e i requisiti per generare il sito della documentazione. |
| `deactivate` | Esce dall'ambiente attivo; non elimina l'ambiente né i pacchetti. |

Le virgolette intorno a `".[test]"` proteggono il riferimento agli *extra* da eventuali interpretazioni della shell. L'opzione `-e` collega l'installazione alla directory sorgente: dopo una modifica ai file `.py`, un nuovo processo Python vede il nuovo codice. Una modifica alle dipendenze o ai metadati di `pyproject.toml` può richiedere una nuova installazione.

## 4. Installazione per usare la libreria in un progetto indipendente

Una disposizione possibile è:

```text
workspace/
├── octoananas/            # repository della libreria, con pyproject.toml
└── analisi-esperimento/   # script e dati dell'esperimento
    ├── .venv/
    ├── analisi.py
    └── dati/
        └── misura.root
```

Crea e attiva un ambiente virtuale nella directory `analisi-esperimento/`, usando il comando per il tuo sistema operativo della sezione precedente. Poi scegli **una** delle due modalità:

**Installazione standard:** crea un'installazione del pacchetto nell'ambiente. Le successive modifiche ai file sorgente di Octoananas non vengono acquisite automaticamente.

```bash
python -m pip install /percorso/octoananas
```

Su Windows usa un percorso Windows, per esempio:

```powershell
python -m pip install "C:\percorso\octoananas"
```

**Installazione editable:** collega l'ambiente di analisi ai sorgenti mantenuti in un'altra directory. È utile quando aggiorni frequentemente la libreria.

```bash
python -m pip install -e /percorso/octoananas
```

Su Windows:

```powershell
python -m pip install -e "C:\percorso\octoananas"
```

**Punto importante:** il percorso passato a `pip` identifica la directory che contiene **`pyproject.toml`**, non la sottocartella `src/octoananas/`. Il punto `.` nei comandi delle sezioni precedenti equivale a «directory corrente», quindi funziona solo quando il terminale è nella radice del repository.

Un ambiente di analisi può importare il pacchetto anche se lo script si trova altrove sul disco:

```python
from pathlib import Path
import octoananas as oa

file_root = Path("dati") / "misura.root"
with oa.open(file_root) as root:
    print(root.summary())
```

`Path` costruisce i percorsi in maniera compatibile con il sistema operativo. I percorsi relativi sono risolti rispetto alla **directory di lavoro del processo**, non necessariamente alla directory che contiene lo script.

## 5. Verificare l'installazione

Con l'ambiente attivo, esegui:

```bash
python -m pip show octoananas
python -c "import octoananas; print(octoananas.__file__)"
octoananas --help
```

Il secondo comando visualizza la posizione del modulo importato. Con un'installazione editable, il percorso dovrebbe puntare alla directory sorgente del repository. Se il comando `octoananas` non viene trovato, verifica l'attivazione e l'interprete; in alternativa prova `python -m octoananas --help`.

Per eseguire i test **nella radice del repository** dopo aver installato l'extra `test`:

```bash
python -m pytest -q
```

L'esito dei test su una piattaforma non garantisce automaticamente il funzionamento su tutte le altre, in particolare per le finestre grafiche.

## 6. Configurazione di VS Code

In Visual Studio Code / Code - OSS apri la cartella del progetto e seleziona **Python: Select Interpreter** dalla palette dei comandi.

| Sistema | Interprete nell'ambiente del progetto |
|---|---|
| Linux/macOS | `.venv/bin/python` |
| Windows | `.venv\Scripts\python.exe` |

L'interprete dell'editor deve coincidere con quello in cui hai installato Octoananas. In presenza di un errore `ModuleNotFoundError`, confronta l'interprete di VS Code con il percorso stampato dal comando `python -c "import sys; print(sys.executable)"` eseguito nel terminale.

## 7. Finestre Matplotlib e grafici interattivi

**Salvataggio su file** (`.png`, `.pdf`, `.svg`) e **interazione tramite finestra grafica** sono due modalità differenti. Il clic sui punti degli scatter richiede un backend grafico Matplotlib, non un'immagine statica.

| Piattaforma | Considerazioni |
|---|---|
| Linux | Serve una sessione grafica e un backend disponibile, ad esempio TkAgg o QtAgg. |
| macOS | Può essere disponibile il backend nativo `MacOSX`; in alternativa si può usare Tk o Qt. |
| Windows | TkAgg e QtAgg sono opzioni comuni quando i rispettivi componenti GUI sono installati. |

Per controllare il backend attivo:

```python
import matplotlib
print(matplotlib.get_backend())
```

Se il backend è `Agg`, le figure possono essere salvate ma non aperte come finestre interattive. Se necessario, installa i componenti per un backend GUI compatibile con la tua installazione di Python (per esempio PySide6 per QtAgg) e verifica che il sistema possa aprire finestre. La configurazione del backend dipende dall'ambiente; non è richiesta l'installazione di Jupyter.

## 8. Documentazione MkDocs

Le dipendenze del sito sono dichiarate nell'extra `docs`. Dalla radice del repository, con l'ambiente attivo:

```bash
python -m pip install -e ".[docs]"
mkdocs serve
```

`mkdocs serve` avvia l'anteprima su `http://127.0.0.1:8000/`. Per la verifica prima di un commit o di una pubblicazione:

```bash
mkdocs build --strict
```

Questo comando genera HTML nella directory `site/` e fallisce se MkDocs emette avvisi; **non** esegue gli esempi Python né sostituisce `pytest`. La cartella `site/` è un output generato ed è esclusa dal versionamento Git.

## 9. Problemi comuni e risorse ufficiali

- **`python` non trovato:** verifica l'installazione di Python e usa `python3` su Linux/macOS o `py -3` su Windows per creare l'ambiente.
- **`pip` installa nel Python sbagliato:** usa `python -m pip` *dopo* aver selezionato o attivato il corretto ambiente.
- **`Activate.ps1` bloccato:** usa l'interprete `.venv\Scripts\python.exe` senza attivare l'ambiente.
- **`ModuleNotFoundError`:** controlla il percorso dell'interprete dell'editor e l'installazione dell'ambiente.
- **La finestra Matplotlib non compare:** verifica il backend e la disponibilità di un desktop grafico. Consulta [Grafici](grafici.md).

Documentazione esterna:

- [Python: ambienti virtuali (`venv`)](https://docs.python.org/3/library/venv.html)
- [Python Packaging User Guide: installare pacchetti in un ambiente virtuale](https://packaging.python.org/en/latest/guides/installing-using-pip-and-virtual-environments/)
- [Python Packaging User Guide: installazioni editable](https://packaging.python.org/en/latest/tutorials/installing-packages/)

Per altri errori applicativi consulta [Problemi frequenti](problemi-frequenti.md).
