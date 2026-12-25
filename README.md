# Osservatorio NLP-POL

Osservatorio locale sulla comunicazione politica italiana. Interroga il corpus NLP-POL direttamente da Hugging Face e offre: Panoramica statistica, Esplora (post, profili, Dataset Explorer), Confronta (temi legacy o criteri lessicali per partito), schede profilo, anteprime dei record, ricerca universale (Ctrl K), **analisi salvate con evidenze citate e verificabili** e Metodologia con controllo qualità. Non include ancora ricerca semantica, AI, annotazioni, Workspace o pubblicazione.

## Specifiche e Copilot

[AGENTS.md](AGENTS.md) contiene le regole del coding agent: lavoro adattivo, qualità prima della rigidità, Git manuale. [docs/specs/](docs/specs/) contiene i sei documenti di progetto. Le precisazioni remote-first dell'Implementation Plan prevalgono sulle vecchie indicazioni di importazione integrale. [Copilot instructions](.github/copilot-instructions.md) rimanda alla guida senza duplicarla.

## Struttura

```text
nlp-pol-observatory/
  backend/src/observatory/
    api/            router e contratti Pydantic (schemas.py)
    corpus/         sorgente HF, motore DuckDB, proiezioni, filtri, query, QC, dataset
    analyses/       registro PostgreSQL: analisi salvate, evidenze, verifica
  backend/migrations/  Alembic
  backend/tests/
  frontend/
    app/            pagine Next.js (/, /explore, /compare, /analyses, /entities/[id], /methodology)
    components/     shell, ricerca, filtri, anteprima, grafici
    lib/            client API tipizzato (api-types.ts generato), formati, palette
  __scripts__/      avvio su Windows
  infra/postgres/init/
  docs/specs/
```

Creare moduli di dominio, pipeline, migrazioni e adapter quando servono; evitare directory vuote o implementazioni finte. Branch, commit e push restano manuali (vedi [AGENTS.md](AGENTS.md)).

## Prerequisiti

Python 3.11 o 3.12, Node.js 22 o 24 LTS, npm, accesso di rete a Hugging Face e Docker Desktop per PostgreSQL ([compose.yaml](compose.yaml)). Senza database l'esplorazione funziona, le analisi salvate no. Nessuna chiave AI richiesta.

Alla prima installazione copia `.env.example` in `.env` e imposta una password locale in `POSTGRES_PASSWORD`. PostgreSQL è esposto solo su `127.0.0.1:5433`, per non entrare in conflitto con un'installazione sulla 5432.

## Avvio (Windows PowerShell)

Scorciatoia: lancia [\_\_scripts\_\_/backend.cmd](__scripts__/backend.cmd) e [\_\_scripts\_\_/frontend.cmd](__scripts__/frontend.cmd) (anche con doppio clic); installano le dipendenze se mancano e il primo avvia anche PostgreSQL.

In alternativa, da root, terminale 1 (backend):

```powershell
docker compose up -d --wait postgres
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".\backend[dev]"
.\.venv\Scripts\python.exe -m uvicorn observatory.main:app --host 127.0.0.1 --port 8000
```

Terminale 2 (frontend):

```powershell
cd frontend
npm ci
npm run dev        # oppure: npm run build; npm run start
```

Apri http://127.0.0.1:3000 (API e documentazione: http://127.0.0.1:8000/docs). In WSL/Linux usare `source .venv/bin/activate` e gli stessi comandi.

Il frontend inoltra `/api/*` a `OBS_API_BASE_URL` (default `http://127.0.0.1:8000`). Alla prima richiesta il backend legge dalle revisioni fissate circa 70 MB di colonne selezionate (10–20 secondi, dipende dalla rete) e le tiene **solo in memoria**; l'interfaccia mostra l'avanzamento. Al riavvio vengono rilette. Il DuckDB httpfs viene scaricato automaticamente la prima volta.

## Analisi salvate ed evidenze

«Salva analisi» (Panoramica, Esplora, Confronta) invia al server solo la specifica: filtri, misura e criteri. Il server calcola il risultato e registra in PostgreSQL specifica, snapshot, versione delle regole, risultato con impronta SHA-256 e insieme esatto dei post considerati. Da un'anteprima, «Cita come evidenza» aggiunge un post con ruolo (sostiene, contraddice, contesto) e copia del testo letta dal corpus.

Il risultato salvato non si modifica. «Verifica» lo ricalcola e controlla ogni citazione (presenza, testo invariato, appartenenza al perimetro). Titolo, nota ed evidenze si possono modificare. Canvas e progetti, quando ci saranno, resteranno nel browser e faranno riferimento a queste analisi.

Il registro sta nel volume Docker `postgres_data`: `docker compose down -v` lo cancella. Backup:

```powershell
docker compose exec -T postgres pg_dump -U observatory observatory > backup.sql
```

Se cambia il significato di un calcolo, incrementare `ENGINE_VERSION` in [service.py](backend/src/observatory/analyses/service.py). Le modifiche di schema vanno in `backend/migrations/versions` e sono applicate al primo accesso.

## Verifiche

```powershell
.\.venv\Scripts\python.exe -m pytest backend
cd frontend; npm run typecheck; npm run build
```

I test del registro usano SQLite; con `OBS_TEST_DATABASE_URL` girano su un database PostgreSQL di prova (**viene svuotato**). Dopo modifiche ai contratti API, con il backend attivo: `npm run gen:api`.

## Dati: cosa viene letto

Sorgenti (commit fissati, vedi [config.py](backend/src/observatory/config.py)):

- https://huggingface.co/datasets/NLP-POL/instagram-political-communication-it (~230 MB)
- https://huggingface.co/datasets/NLP-POL/instagram-political-communication-it-embeddings (~6,6 GB)

| Dato | Accesso |
|---|---|
| `profiles`, `posts` | colonne selezionate in memoria (post canonici, con caption) |
| `comments` | solo ID post, orari, like e score, aggregati per post; **mai testi o username** |
| `post_keyphrases` | lettura puntuale all'apertura dell'anteprima |
| saliency, keyphrase dei commenti, embedding | solo remoti (metadati nel Dataset Explorer) |

Nessun dato del corpus è salvato su disco; in `data/manifests/` restano gli elenchi dei file per revisione.

Regole principali (dettaglio in app, pagina Metodologia):

- **Post canonico** = shortcode + autore. Le ri-osservazioni contano una volta (73.585 record → 72.041 post); si tiene quella con più commenti. I commenti delle altre osservazioni sono esclusi; rispetto all'unione per testo si perdono circa 2.500 commenti (0,4%).
- `instagram_posts_count` non corrisponde ai record presenti e non viene usato.
- Partito = affiliazione nello snapshot. Temi, tono e discorso d'odio sono etichette legacy non validate.
- La ricerca è lessicale e deterministica, non semantica.
