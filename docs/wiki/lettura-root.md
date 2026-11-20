# Lettura ROOT e organizzazione dei dataset

## `oa.open(path, *, settings=None)` / `oa.open_root` / `oa.RootFile`

`path` accetta un percorso `str` o `Path`; il file deve esistere. `settings` è un oggetto `Settings` locale; se omesso viene copiata la configurazione globale corrente. La funzione restituisce un `RootFile`. Usare preferibilmente un blocco `with` per chiudere i descrittori.

```python
import octoananas as oa
with oa.open("Processed_run.root") as root:
    print(root.summary())
    print(root.trees())
    print(root.objects())
```

La scoperta usa `uproot.open` e `classnames(recursive=True)`. Vengono riconosciuti TTree/TNtuple, TH1, TH2, TProfile 1D/2D e TGraph; per le altre classi il metodo `object` solleva `NotImplementedError`. L'inventario delle classi 'other' resta accessibile.

### `RootFile` — attributi e metodi

| Nome | Parametri | Risultato e comportamento |
|---|---|---|
| `path` | nessuno | Percorso completo risolto (`Path`) |
| `settings` | nessuno | Configurazione associata al file |
| `groups` | nessuno | `dict[int, list[str]]`: TTree separati per numero di entries |
| `datasets` | nessuno | `dict[int, EventDataset]`: dataset caricati solo quando utilizzati |
| `trees()` | nessuno | DataFrame `tree, entries, group` |
| `objects(kind=None)` | `kind`: `tree`, `hist1d`, `hist2d`, `graph`, `directory`, `other` | DataFrame `name, class, kind, entries` |
| `branches(entries=None, tree=None)` | numero di entries o percorso del singolo tree | DataFrame `name, tree, branch, type, entries`, senza leggere i campioni |
| `dataset(entries=None, columns=None, apply_defaults=True, default_cuts=None)` | vedere sotto | EventDataset per uno dei gruppi |
| `object(name)` | nome esatto o suffisso univoco | `Hist1D`, `Hist2D` o `RootGraph` |
| `hist(name)` | nome istogramma | `Hist1D` o `Hist2D`; errore per TGraph |
| `graph(name)` | nome grafico | `RootGraph` |
| `metadata()` | nessuno | Dizionario di TNamed e TParameter nelle sottocartelle `_metadata` |
| `draw(expression, entries=None, **kwargs)` | variabile, gruppo e parametri di `EventDataset.draw` | Grafico principale |
| `select(cut, entries=None)` | espressione, gruppo | Vista selezionata |
| `summary()` | nessuno | Testo riepilogativo |
| `close()` | nessuno | Chiude il file; oggetti già letti utilizzabili |

### `dataset` e riunione per entries

- `entries=None` seleziona il gruppo che contiene `module` (se disponibile), altrimenti quello più grande.
- `entries=N` seleziona esattamente il gruppo di N entries, senza spostare o tagliare indici.
- `columns=None` legge i branch scalari di tutti i TTree del gruppo, ma **solo al primo accesso ai dati**.
- `columns=["baseline.RMS", "module.good"]` legge solamente quei due branch e aggiunge `file.entry`. È consigliato per file di centinaia di MB.
- `apply_defaults=False` disabilita i filtri automatici; `default_cuts={"nome": "espressione"}` definisce filtri per quel dataset.

```python
with oa.open("run.root") as root:
    for n, trees in root.groups.items():
        print(n, trees)
    signal = root.dataset(entries=228642,
        columns=["module.good", "baseline.RMS", "optimumfilter.amplitude"])
    print(signal.columns)
    print(signal.cutflow.table())
```

**Importante:** il numero uguale di entries costituisce la regola di compatibilità concordata per i file Octopus, che mantengono lo stesso ordine degli eventi. Non c'è una verifica basata su timestamp, e non vengono creati join fra file diversi.

Il file di esempio `Processed_20261021T172610_000386_14.root` contiene gruppi da 228642, 228603, 228280, 3 e 0 entries, oltre a TH1D, TH2D e TGraph. Il file da 42 MiB non viene duplicato nell'archivio del progetto.

## Configurazione globale

`Settings` ha tre campi:

| Campo | Tipo / default | Significato |
|---|---|---|
| `default_cuts` | `dict`, `{"eventi_validi": "module.good"}` | Tagli automatici quando i branch richiesti esistono |
| `strict_default_cuts` | `bool`, `False` | Errore per tagli automatici con branch mancanti |
| `skip_non_scalar` | `bool`, `True` | Ignora branch vettoriali/oggetto anziché fallire |

- `oa.get_settings()` restituisce una copia indipendente della configurazione.
- `oa.configure(default_cuts=None, strict_default_cuts=None, skip_non_scalar=None)` modifica solo i valori forniti, per le nuove aperture.
- `oa.reset_settings()` ripristina i valori iniziali.

Non vengono lette o modificate configurazioni `modules.toml` di Octopus.

## Prestazioni e limiti

Il caricamento differito evita di leggere tutti i gruppi all'apertura. La proiezione `columns` limita RAM e I/O, ma non è una lettura in streaming a chunk. I dati vengono raccolti in un DataFrame pandas; per file prossimi a 1 GB occorre RAM sufficiente per gli array decompressi. L'API `RootFile._load_group` è isolata, in modo da poter introdurre in futuro letture a blocchi o branch vettoriali senza riprogettare il parser e i grafici.
