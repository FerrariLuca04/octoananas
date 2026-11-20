# Manuale d'uso

Octoananas è una libreria Python per l'analisi di file ROOT, con supporto ai TTree, agli istogrammi TH1/TH2 e ai TGraph. La documentazione descrive l'**API pubblica della versione 0.1.0**, utilizzabile da script `.py` o da terminale.

## Ambito

Il pacchetto permette di:

- esaminare la struttura dei file ROOT e i metadati supportati;
- costruire un dataset per ogni gruppo di TTree con lo stesso numero di entries nel medesimo file;
- valutare espressioni su branch appartenenti a TTree compatibili;
- applicare selezioni temporanee e tagli nominati, conservando la tabella originale;
- generare grafici Matplotlib e interpretare direttamente istogrammi e grafici ROOT;
- applicare metodi di analisi fisica come fit, stabilizzazione e calibrazione;
- definire pipeline con trasformazioni e selezioni nell'ordine desiderato.

## Struttura della documentazione

| Area | Pagina | Contenuto principale |
|---|---|---|
| Installazione | [Linux, macOS e Windows](installazione.md) | Requisiti, ambienti virtuali, installazione standard/editable e backend grafici |
| Avvio | [Primo utilizzo](guida-rapida.md) | Apertura di un ROOT, prime selezioni e grafici |
| Dati | [Modello dei dati](concetti.md) | Responsabilità di `RootFile`, `EventDataset`, `EventView`, `CutFlow` |
| I/O | [Lettura ROOT](lettura-root.md) | API di lettura, raggruppamento, proiezione delle colonne |
| Selezioni | [Espressioni e tagli](tagli.md) | Firma e semantica di `select`, `add_cut`, `view`, `cut=` |
| Grafici | [Grafici e interazione](grafici.md) | Argomenti delle funzioni, scale, sovrapposizioni, `PlotResult` |
| Analisi | [Analisi fisica](analisi.md) | Modelli, parametri, output e interpretazione numerica |
| Workflow | [Pipeline](pipeline.md) | Elaborazioni ripetibili e salvataggio |
| Shell | [Interfaccia da terminale](terminale.md) | Sintassi CLI e opzioni |
| API | [Riferimento API completo](API.md) | Elenco dei simboli pubblici e firme |
| Assistenza | [Problemi frequenti](problemi-frequenti.md) | Diagnosi degli errori comuni |
| Sviluppo | [Contribuire](contribuire.md) | Convenzioni della documentazione e Git |
| Hosting | [GitHub Pages](pubblicazione.md) | Build, visibilità e pubblicazione del sito |

## Convenzioni dei riferimenti

Una firma come `data.hist(expression, *, bins=100, logy=False)` distingue:

- `expression`: argomento richiesto; deve essere passato come stringa contenente un branch o una formula;
- `*`: gli argomenti successivi vanno passati per nome, per esempio `bins=100`;
- `bins=100`: parametro facoltativo, con valore predefinito `100`;
- `logy=False`: scala verticale lineare per impostazione predefinita.

Per ogni metodo i riferimenti descrivono l'**ambito** delle operazioni (dataset, vista, singolo grafico, pipeline), il valore restituito e gli errori rilevanti. I valori numerici degli esempi rappresentano dimostrazioni dell'interfaccia, non tagli di qualità validati per uno specifico rivelatore.

## Compatibilità

Python ≥3.10, NumPy, pandas, SciPy, Matplotlib e uproot. La [guida all'installazione](installazione.md) descrive Linux, macOS e Windows; il pacchetto non richiede notebook Jupyter. Le pagine descrivono il codice della versione 0.1.0 originale; le modifiche successive dell'implementazione devono essere accompagnate dall'aggiornamento della documentazione.
