# Pubblicazione del manuale con GitHub Pages

La documentazione è scritta in Markdown nella directory `docs/`. **MkDocs** la trasforma in HTML statico. **GitHub Pages** può ospitare quell'HTML, ma non pubblica automaticamente un progetto MkDocs soltanto perché contiene `mkdocs.yml`.

## 1. Consultare la documentazione senza pubblicarla

Nel repository GitHub privato, gli utenti autorizzati possono aprire i Markdown direttamente da `docs/index.md` o `docs/wiki/README.md`. Il repository conserva i file sorgente della documentazione.

Per consultare il sito con navigazione, ricerca e palette scura/chiara sul proprio computer:

```bash
python -m pip install -e '.[docs]'
mkdocs serve
```

Aprire `http://127.0.0.1:8000/`. Il comando serve il sito sul computer locale: non crea un sito pubblico. Per costruire i file statici senza avviare un server, eseguire `mkdocs build --strict` (output in `site/`, directory ignorata da Git).

## 2. Limiti della pubblicazione da un repository privato

La disponibilità di GitHub Pages per repository privati dipende dal piano GitHub. Il servizio è normalmente disponibile per repository privati con piani idonei come GitHub Pro, Team o Enterprise. Con un account GitHub Free, un repository privato non può essere pubblicato con GitHub Pages alle stesse condizioni di un repository pubblico.

**La privacy del repository non determina automaticamente la privacy del sito.** Il sito Pages, quando viene pubblicato, è generalmente pubblico. I siti Pages con accesso riservato richiedono una configurazione supportata di GitHub Enterprise Cloud. Prima di attivare il deploy controllare attentamente la visibilità del sito e verificare che la Wiki non includa dati riservati.

## 3. Pubblicazione tramite GitHub Actions

Il progetto include una **procedura pronta ma non attivata automaticamente**, in `docs/templates/github-pages.yml`. Il workflow può essere copiato in `.github/workflows/docs-pages.yml` solo dopo aver deciso di pubblicare il sito.

Passaggi:

1. Verificare che il piano e le impostazioni del repository consentano GitHub Pages e che la **visibilità del sito** sia accettabile.
2. Nel repository GitHub aprire **Settings → Pages → Build and deployment**.
3. Selezionare **Source: GitHub Actions**.
4. Copiare il template nella posizione dei workflow attivi:

   ```bash
   mkdir -p .github/workflows
   cp docs/templates/github-pages.yml .github/workflows/docs-pages.yml
   ```

5. Registrare e pubblicare il file nel repository. Il workflow è configurato con avvio **manuale** (`workflow_dispatch`), quindi non pubblica nulla per il solo fatto di essere stato aggiunto.
6. In GitHub aprire **Actions → Publish documentation → Run workflow**, scegliere `main` e avviare il workflow.
7. Verificare l'esito del job e il link indicato in **Settings → Pages**.

Per un *project site* il percorso URL tipico, dopo la pubblicazione, è `https://UTENTE.github.io/octoananas/`, ma il nome reale dipende dall'account, dal nome del repository e dalla configurazione. Utilizzare l'URL effettivo mostrato da GitHub.

**Non selezionare semplicemente `/docs` come sorgente HTML:** quella directory contiene sorgenti Markdown, non l'output statico generato da MkDocs Material. Il workflow costruisce `site/` e pubblica precisamente il risultato.

## 4. Rendere il sito raggiungibile dalla pagina GitHub

Quando GitHub Pages mostra l'indirizzo definitivo:

- aprire il repository GitHub e modificare il campo **Website** nella sezione *About*, inserendo l'URL del sito;
- aggiungere al `README.md` un link alla documentazione online;
- configurare facoltativamente `site_url` e `repo_url` in `mkdocs.yml` con URL effettivi, così i collegamenti sono coerenti con il sito.

Un link visibile in un repository privato resta visibile soltanto ai lettori autorizzati del repository; questo non limita la visibilità del sito pubblicato.

## 5. Controlli di qualità

Il progetto include un workflow di **sola validazione** in `.github/workflows/docs-check.yml`, che genera il sito senza pubblicarlo. Per una verifica locale:

```bash
python -m pip install -e '.[docs]'
mkdocs build --strict
```

Controllare che non esistano pagine non raggiungibili, riferimenti a file inesistenti e collegamenti relativi sbagliati. Verificare entrambe le modalità di visualizzazione, chiara e scura.

## Riferimenti ufficiali

- [GitHub: GitHub Pages e requisiti dei piani](https://docs.github.com/en/pages/getting-started-with-github-pages)
- [GitHub: deploy con un workflow personalizzato](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
- [GitHub: pubblicazione privata di siti Pages](https://docs.github.com/en/enterprise-cloud@latest/pages/getting-started-with-github-pages/about-privately-published-github-pages-sites)
- [Material for MkDocs: palette e modalità scura](https://squidfunk.github.io/mkdocs-material/setup/changing-the-colors/)
