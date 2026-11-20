# Wiki di Octoananas

Questa Wiki descrive l'API di `octoananas` versione 0.1, con nomi e parametri effettivamente implementati. Gli esempi sono normali file Python. Non servono kernel Jupyter, comandi magici o notebook.

## Percorso suggerito

1. [Lettura ROOT](lettura-root.md): file, gruppi di entries e branch.
2. [Tagli e interrogazioni](tagli.md): parser ROOT-like, selezioni e CutFlow.
3. [Grafici e interazione](grafici.md): TH1, TH2, TGraph e clic sugli eventi.
4. [Analisi fisica](analisi.md): fit, calibrazione, pile-up, stabilizzazione.
5. [Pipeline e salvataggio](pipeline.md): esecuzione ordinata e output.
6. [Riferimento API completo](API.md): tutte le classi, funzioni e firme dei metodi pubblici.

## Convenzioni

- I nomi dei branch unificati hanno la forma `TTree.branch`, ad esempio `baseline.RMS`, `module.issignal`, `optimumfilter.amplitude`.
- Il vettore `file.entry` conserva la posizione dell'entry nel gruppo (0-based), anche per eventi esclusi dai tagli.
- `data.df`/`data.raw` mostra tutti gli eventi; `data.selected` usa il CutFlow; `data.select(cut)` crea una `EventView` con ulteriori tagli.
- Nessun grafico richiama automaticamente `plt.show()`; l'applicazione può mostrare o salvare la figura.
- I limiti numerici usati negli esempi sono dimostrativi, non scelte fisiche prescritte per altri run.

## Verifica in VS Code

Aprire la cartella con `code .`, selezionare in VS Code l'interprete `octoananas/.venv/bin/python` e avviare i file `.py` dal terminale integrato:

```bash
python examples/01_esplora_file.py /percorso/file.root
```

Per evitare finestre grafiche durante la produzione di figure, impostare `MPLBACKEND=Agg` nel terminale.
