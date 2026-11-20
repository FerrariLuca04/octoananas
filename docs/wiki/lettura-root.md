# Accesso ai file ROOT e creazione dei dataset

## Obiettivo

Questa pagina spiega come aprire un file `.root`, verificare quali oggetti contiene, trovare i branch disponibili e creare un dataset. È il punto di partenza se non conosci ancora la struttura del file.

## 1. Aprire e chiudere il file

```python
import octoananas as oa

with oa.open("dati/misura.root") as root:
    print(root.summary())
```

**Firma:** `oa.open(path, *, settings=None)`; `oa.open_root(...)` è un alias. Puoi anche costruire direttamente `oa.RootFile(...)`.

| Parametro | Obbligatorio? | Valore predefinito | Significato |
|---|---|---|---|
| `path` | sì | — | Percorso del file come stringa o `pathlib.Path`. Può essere assoluto oppure relativo alla directory da cui esegui Python. |
| `settings` | no | `None` | Oggetto `oa.Settings` con le impostazioni di lettura; `None` usa una copia delle impostazioni globali. |

**Restituisce:** `RootFile`, che gestisce l'accesso agli oggetti e ai TTree. Il file deve esistere, altrimenti ottieni `FileNotFoundError`.

La forma `with ... as root:` è consigliata perché chiude il file automaticamente al termine del blocco. In alternativa, chiama `root.close()`. Un dataset già materializzato può essere utilizzato dopo la chiusura; **un dataset lazy non ancora caricato non può leggere i dati da un file chiuso**.

## 2. Esplorare il contenuto senza caricare tutte le entries

```python
with oa.open("dati/misura.root") as root:
    print(root.trees())
    print(root.objects())
    print(root.objects(kind="hist1d"))
    print(root.branches().head(20))
```

| Metodo | Argomenti | Tipo restituito | Cosa contiene |
|---|---|---|---|
| `root.summary()` | nessuno | `str` | Riepilogo stampabile: file, dimensione, gruppi, tipi di oggetto. |
| `root.trees()` | nessuno | `pandas.DataFrame` | Colonne `tree`, `entries`, `group`. |
| `root.objects(kind=None)` | `kind` facoltativo | `DataFrame` | Colonne `name`, `class`, `kind`, `entries`. |
| `root.branches(entries=None, tree=None)` | due filtri facoltativi | `DataFrame` | Colonne `name`, `tree`, `branch`, `type`, `entries`. |
| `root.metadata()` | nessuno | `dict` | Informazioni supportate in directory `_metadata` (TNamed/TParameter). |

### Come interpretare i campi

- `tree`: il nome del TTree, per esempio `baseline`.
- `branch`: il nome del campo nel TTree, per esempio `RMS`.
- `name` in `root.branches()`: il nome completo da usare nelle formule: `baseline.RMS`.
- `entries`: quante righe possiede quel TTree. Non è il numero di eventi rimasti dopo i tagli.
- `group`: etichetta della famiglia di TTree con quel numero di entries; per esempio `entries_100000`.
- `class`: tipo ROOT originario, come `TTree`, `TH1D`, `TH2D`, `TGraph`.
- `kind`: categoria riconosciuta da Octoananas: `tree`, `hist1d`, `hist2d`, `graph`, `directory`, `other`.
- `type` nei branch: descrizione del tipo di dato secondo uproot, utile per capire se è numerico, booleano o vettoriale.

`root.objects(kind="hist2d")` elenca soltanto i TH2. `kind=None` non filtra. Per `root.branches(tree="baseline")` utilizza il nome effettivo del TTree, ricavato da `root.trees()`.

## 3. Raggruppamento automatico dei TTree

**Regola:** Octoananas raggruppa i TTree che hanno lo **stesso numero di entries nello stesso file ROOT**. Il produttore dei file Octopus conserva l'ordine degli eventi nei TTree compatibili, quindi si può affiancare la entry `i` del primo tree alla entry `i` del secondo.

Esempio fittizio:

| TTree | Entries | Gruppo |
|---|---:|---|
| `module` | 100000 | A |
| `baseline` | 100000 | A |
| `optimumfilter` | 100000 | A |
| `timestamp` | 100000 | A |
| `averagepulse` | 500 | B |

Il **gruppo A** diventa un dataset con 100.000 righe e colonne `module.*`, `baseline.*`, `optimumfilter.*`, `timestamp.*`. Il **gruppo B** resta separato, con 500 righe. Non vengono inventati valori mancanti né usati timestamp per allineare i gruppi.

Puoi vedere i gruppi con:

```python
with oa.open("dati/misura.root") as root:
    for numero_entries, nomi_tree in root.groups.items():
        print(numero_entries, nomi_tree)
```

`root.groups` è un dizionario `{numero_entries: [nomi_TTree]}`. `root.datasets` restituisce il dizionario `{numero_entries: EventDataset}`; i dati vengono letti solo quando necessari.

## 4. Creare il dataset: tutti i parametri

**Firma:**

```text
root.dataset(entries=None, *, columns=None,
             apply_defaults=True, default_cuts=None)
```

| Parametro | Default | Significato | Esempio |
|---|---|---|---|
| `entries` | `None` | Seleziona il gruppo dal suo numero di entries. Senza indicarlo, si preferisce il gruppo che contiene `module`; altrimenti il gruppo più numeroso. | `entries=100000` |
| `columns` | `None` | Sceglie **quali branch caricare**. `None` indica tutti i branch scalari supportati del gruppo. Octoananas aggiunge sempre `file.entry`. | `columns=["module.good", "baseline.RMS"]` |
| `apply_defaults` | `True` | Attiva/disattiva l'applicazione dei tagli predefiniti alla selezione. Non cancella le righe del DataFrame. | `apply_defaults=False` |
| `default_cuts` | `None` | Dizionario di tagli automatici specifici di quel dataset. Se `None`, si usa la configurazione di `Settings`. | `{"validi": "module.good"}` |

**Restituisce:** `EventDataset`. È possibile scegliere **un solo gruppo per dataset**; non è possibile combinare automaticamente gruppi con entries differenti.

Esempio per un file grande:

```python
with oa.open("dati/misura.root") as root:
    n = root.dataset().entries
    data = root.dataset(
        entries=n,
        columns=["module.good", "module.issignal", "baseline.RMS"],
    )
    print(data.df.head())
```

Con `columns` carichi meno RAM, ma **puoi usare nei tagli solo le colonne caricate**. Se vuoi applicare `module.good` come taglio automatico, includi anche quel branch. In assenza di branch necessari, i tagli predefiniti vengono ignorati (oppure generano un errore se hai impostato `strict_default_cuts=True`).

### Lettura lazy e memoria

`data = root.dataset()` costruisce l'oggetto senza necessariamente leggere tutti i branch; la lettura avviene quando accedi a `data.df`, `data.columns`, `data.hist(...)`, ecc. Non è però uno streaming a blocchi: dopo la lettura i dati vengono raccolti in pandas e possono occupare molta più RAM della dimensione compressa del `.root`.

## 5. Le proprietà principali di `EventDataset`

| Nome | Tipo | Che cosa rappresenta |
|---|---|---|
| `data.entries` | `int` | Numero di entries del gruppo all'origine. |
| `data.df` | `DataFrame` | Tabella con **tutte** le righe caricate, indipendentemente dai tagli. |
| `data.raw` | `DataFrame` | Sinonimo esplicito di `data.df`. |
| `data.columns` | `list[str]` | Nomi delle colonne effettivamente caricate. |
| `data.selected` | `DataFrame` | Soltanto le righe selezionate dai tagli correnti. |
| `data.cutflow` | `CutFlow` | Registro dei tagli automatici e aggiunti manualmente. |
| `data.root` | `RootFile` oppure `None` | Riferimento al file d'origine, se esiste. |
| `data.info()` | `dict` | Chiavi `entries`, `selected`, `columns`, `cuts`. |

`data.df` e `data.selected` sono DataFrame, quindi puoi usare i normali comandi pandas come `.head()`, `.describe()` e `.to_numpy()`.

## 6. Leggere TH1, TH2 e TGraph già salvati

```python
with oa.open("dati/misura.root") as root:
    print(root.objects(kind="hist1d"))
    h1 = root.hist("averagepowerspectrum_anps_power")
    p = h1.plot(mode="line", logx=True, logy=True)
    p.save("results/anps.png")
    p.close()
```

| Metodo | Cosa cerca | Restituisce |
|---|---|---|
| `root.hist(name)` | TH1/TH2 | `Hist1D` o `Hist2D` |
| `root.graph(name)` | TGraph | `RootGraph` |
| `root.object(name)` | TH1, TH2 o TGraph | Uno dei tre tipi precedenti |

`name` può essere il nome completo, comprensivo di sottocartelle. Un suffisso non ambiguo viene accettato; se più oggetti terminano con lo stesso nome, Octoananas solleva un errore. **Non è necessario costruire un `EventDataset` per leggere un TH1 o un TH2 già memorizzato nel file.**

## 7. Configurare i tagli automatici

Il comportamento iniziale è definito da `oa.Settings`:

| Campo | Tipo e default | Effetto |
|---|---|---|
| `default_cuts` | `dict`, `{"eventi_validi": "module.good"}` | Tagli iniziali per i dataset se i branch esistono. |
| `strict_default_cuts` | `bool`, `False` | Con `True`, un taglio predefinito che cita un branch non caricato provoca `KeyError`. |
| `skip_non_scalar` | `bool`, `True` | Ignora branch vettoriali/oggetto non supportati; con `False` può sollevare errore. |

**Configurazione globale per le nuove aperture:**

```python
oa.configure(default_cuts={"eventi_validi": "module.good",
                           "solo_segnali": "module.issignal"})

with oa.open("dati/misura.root") as root:
    data = root.dataset()
    print(data.cutflow.table())

oa.reset_settings()  # ripristina le impostazioni originali
```

`oa.configure(default_cuts={})` disattiva tutti i tagli automatici nelle **nuove** aperture. `oa.get_settings()` restituisce una copia delle impostazioni correnti; `oa.reset_settings()` ripristina il default. Le modifiche globali non aggiornano gli oggetti già aperti.

Per non applicare i tagli a un dataset specifico, usa `root.dataset(apply_defaults=False)`. Questo non cancella `module.good` né alcuna entry.

## 8. Limiti da conoscere

- Non unisce file ROOT distinti.
- Non allinea gruppi con numeri differenti di entries.
- I branch non scalari non vengono gestiti come normali colonne nell'implementazione attuale.
- RNTuple, TH3 e altri tipi speciali non sono ancora gestiti dalle normali funzioni di lettura.
- La libreria **non legge e non modifica** automaticamente `modules.toml` di Octopus.

Per le selezioni consulta [Tagli](tagli.md); per il disegno consulta [Grafici](grafici.md).
