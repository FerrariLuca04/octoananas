# Manutenzione della documentazione

Questa guida descrive un flusso di lavoro semplice per modificare la documentazione senza rischiare di confondere la versione stabile con quella in revisione. Il progetto può rimanere **privato su GitHub**.

## 1. Controllare lo stato locale

Apri un terminale nella cartella del repository, dove si trova `pyproject.toml`:

```bash
git status
git branch --show-current
```

- `git status` mostra file cambiati, aggiunti o cancellati.
- `git branch --show-current` mostra il branch attivo.
- Se sono presenti modifiche non salvate, non eseguire comandi che potrebbero sovrascriverle. Prima salvale in un commit o mettile temporaneamente da parte con `git stash`.

## 2. Creare un branch di documentazione

```bash
git switch main
git pull --ff-only origin main
git switch -c docs/manuale
```

- `git switch main`: torna alla versione principale.
- `git pull --ff-only origin main`: aggiorna la copia locale senza creare un merge automatico; si interrompe in caso di divergenza.
- `git switch -c docs/manuale`: crea e attiva un branch dedicato alla riscrittura della Wiki.

Questo ramo è indipendente da `main` fino al momento del merge.

## 3. Modificare e verificare i file

I file del manuale si trovano in `docs/wiki/`, mentre `mkdocs.yml` definisce il menu del sito di documentazione.

```bash
python -m pip install -e '.[docs,test]'
mkdocs build --strict
python -m pytest -q
```

`mkdocs build --strict` compila il manuale e tratta gli avvisi come problemi da correggere. `pytest` verifica i test del progetto; una modifica alla Wiki non dovrebbe alterare il codice, ma il controllo è utile quando la documentazione contiene esempi di API. La cartella `site/` generata da MkDocs è un output, non un file sorgente da inserire nel commit.

Per vedere il sito mentre lavori:

```bash
mkdocs serve
```

Apri nel browser l'indirizzo locale indicato dal programma (di solito `http://127.0.0.1:8000`). Puoi anche leggere direttamente i `.md` in VS Code usando `Ctrl+Shift+V`.

## 4. Controllare le differenze e creare il commit

```bash
git status
git diff --check
git diff --stat
git add docs/ mkdocs.yml
git diff --cached --stat
git commit -m "docs: rewrite wiki for new users"
```

- `git diff --check` individua eventuali problemi di whitespace.
- `git diff --stat` mostra un riepilogo delle modifiche **non ancora in staging**.
- `git add docs/ mkdocs.yml` aggiunge solo i file di documentazione, senza includere accidentalmente i file ROOT o altri risultati di analisi.
- `git diff --cached --stat` mostra cosa finirà nel commit.

## 5. Pubblicare il branch e aprire una pull request

```bash
git push -u origin docs/manuale
```

Su GitHub apri il repository, scegli **Compare & pull request** e imposta:

- **base**: `main` (dove vuoi integrare la documentazione);
- **compare**: `docs/manuale` (dove hai fatto le modifiche).

Titolo suggerito: `docs: improve Octoananas wiki and onboarding`.

Nella descrizione spiega cosa hai cambiato, per chi, e quali verifiche hai effettuato. La pull request permette di leggere e controllare le differenze prima di aggiornare `main`.

## 6. Dopo il merge

Quando GitHub ha integrato il branch in `main`:

```bash
git switch main
git pull --ff-only origin main
git branch -d docs/manuale
```

Se hai eliminato anche il ramo remoto su GitHub, il branch di revisione non compare più tra quelli attivi. Mantieni una nuova pull request per una successiva modifica indipendente, anziché continuare ad accumulare lavoro sullo stesso ramo.

## 7. Regole per documentare nuove funzionalità

Quando aggiungi un nuovo comando:

1. verifica la **firma reale** nel sorgente (`src/octoananas/`);
2. spiega a cosa serve e quale oggetto restituisce;
3. documenta **ogni parametro**, con tipo, default e comportamento;
4. scrivi un esempio `.py` completo, senza Jupyter;
5. indica gli errori frequenti e cosa fare se il branch non esiste;
6. aggiorna l'indice della Wiki e il riferimento API, se necessario;
7. esegui `mkdocs build --strict` e i test prima del commit.

Non copiare soglie fisiche di una run come se fossero valori universali: negli esempi specifica chiaramente quando i numeri sono solo illustrativi.

## Criteri editoriali

Ogni metodo documentato deve riportare **scopo**, **firma**, **parametri con tipo e default**, **valore restituito**, **effetti sullo stato**, **eccezioni rilevanti** e almeno un **esempio eseguibile**.

I confronti fra metodi vanno introdotti solo quando aiutano a distinguere differenze semantiche: ambito dei filtri, presenza di modifiche persistenti, modalità di lettura, proprietà del risultato. Non sostituiscono il riferimento specifico a ciascuna API.

La documentazione non deve citare conversazioni, richieste di sviluppo o passaggi di progettazione. Le soglie fisiche degli esempi vanno identificate come illustrative.

Per modifiche al sito verifica l'anteprima in entrambe le palette Material (`slate` e `default`) ed esegui `mkdocs build --strict`. Per istruzioni sulla pubblicazione consulta [GitHub Pages](pubblicazione.md).
