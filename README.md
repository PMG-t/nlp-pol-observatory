# Osservatorio NLP-POL

Osservatorio locale sulla comunicazione politica italiana. Interroga il corpus NLP-POL direttamente da Hugging Face e offre: Panoramica statistica, Esplora (post, profili, Dataset Explorer), **ricerca per parole e per significato**, Confronta (temi legacy o criteri lessicali per partito), schede profilo, anteprime dei record, ricerca universale (Ctrl K), analisi salvate con evidenze citate e verificabili, un **Laboratorio** per classificare i post secondo criteri propri, **Analizza** per costruire grafici, **Chiedi** (analista AI) e Metodologia con controllo qualità. Non include ancora Workspace, dossier o pubblicazione.

## Specifiche e Copilot

[AGENTS.md](AGENTS.md) contiene le regole del coding agent: lavoro adattivo, qualità prima della rigidità, Git manuale. [docs/specs/](docs/specs/) contiene i sei documenti di progetto. Le precisazioni remote-first dell'Implementation Plan prevalgono sulle vecchie indicazioni di importazione integrale. [Copilot instructions](.github/copilot-instructions.md) rimanda alla guida senza duplicarla.

## Struttura

```text
nlp-pol-observatory/
  backend/src/observatory/
    api/            router e contratti Pydantic (schemas.py)
    corpus/         sorgente HF, motore DuckDB, proiezioni, filtri, query, QC, dataset
    analyses/       registro PostgreSQL: analisi salvate, evidenze, verifica
    semantic/       embedding riprendibili, tetto di spesa, ricerca per somiglianza
    analytics/      AnalysisSpec, calcolo e descrizione dei grafici (ChartSpec)
    lab/            criteri versionati, classificazione riprendibile, controlli manuali
    analyst/        domanda → AnalysisSpec convalidato → risultato e commento controllato
  backend/migrations/  Alembic
  backend/tests/
  frontend/
    app/            pagine Next.js (/, /explore, /compare, /analyst, /analyze, /lab, /analyses, /entities/[id], /methodology)
    components/     shell, ricerca, filtri, anteprima, grafici
    lib/            client API tipizzato (api-types.ts generato), formati, palette
  __scripts__/      avvio su Windows
  infra/postgres/init/
  docs/specs/
```

Creare moduli di dominio, pipeline, migrazioni e adapter quando servono; evitare directory vuote o implementazioni finte. Branch, commit e push restano manuali (vedi [AGENTS.md](AGENTS.md)).

## Prerequisiti

Python 3.11 o 3.12, Node.js 22 o 24 LTS, npm, accesso di rete a Hugging Face e Docker Desktop per PostgreSQL con pgvector ([compose.yaml](compose.yaml)). Senza database l'esplorazione per parole funziona; analisi salvate e ricerca per significato no. La chiave OpenAI serve solo per la ricerca per significato, il laboratorio e l'analista.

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

## Ricerca per significato

In Esplora, «Significato» ordina i post per vicinanza semantica al testo cercato; nell'anteprima di un post, «Trova post simili» usa i vettori già calcolati. È una **classifica**: non dice quanti post parlano di un tema.

Gli embedding (OpenAI `text-embedding-3-small`, 1536 dimensioni) si calcolano con [\_\_scripts\_\_/embed.cmd](__scripts__/embed.cmd), che elabora solo ciò che manca:

- serve `OPENAI_API_KEY` in `.env` e un tetto `OBS_EMBEDDING_BUDGET_USD` maggiore di zero (default 0, cioè nessuna spesa);
- al provider vengono inviate le caption dei post (mai i commenti) e i testi che cerchi;
- ogni richiesta è registrata prima dell'invio; quelle dall'esito incerto contano nel tetto;
- ogni blocco è salvato in `data/embeddings/` (copia canonica). `Ctrl+C` o lo spegnimento non fanno perdere il lavoro pagato e PostgreSQL si ricostruisce da lì senza nuove chiamate. **Non cancellare la cartella** se non vuoi ripagarla;
- la ricerca è esatta (nessun indice approssimato).

Gli embedding MiniLM della sorgente restano remoti; lo schema permette di aggiungerli come secondo spazio.

## Laboratorio semantico

In «Laboratorio» si scrive un criterio (definizione, casi da includere ed escludere), lo si prova su un campione e, se convince, lo si estende a tutti i post di un ambito (partiti, periodo). Il modello (`gpt-6-luna`) riceve solo criterio e caption e risponde sì, no o incerto, con citazione verificata contro il testo.

- Richiede `OPENAI_API_KEY` e `OBS_ANNOTATION_BUDGET_USD` maggiore di zero: tetto cumulativo, separato da quello degli embedding. La stima è mostrata prima di ogni avvio; come ordine di grandezza, 200 post costano circa 0,01 $ e l'intero corpus circa 3–4 $.
- Metà del campione è casuale (stima della quota con intervallo al 95%), metà è scelta per affinità di significato (controllo dei casi rari). Le quote per partito e anno compaiono solo per gli ambiti classificati per intero.
- Le versioni del criterio sono immutabili. Lo stesso testo con lo stesso criterio, modello e prompt non viene ripagato.
- Gira nel processo backend, una esecuzione alla volta. Si può fermare; dopo uno stop o la chiusura dell'app si riprende con «Riprendi». Le richieste dall'esito incerto contano nel tetto e sono ritentate solo se riprendi.
- I controlli manuali sono salvati accanto all'esito del modello, senza sostituirlo. I risultati restano **esplorativi, non validati**.

## Analizza: analisi e grafici

«Analizza» misura numero di post, commenti dichiarati, quota di post con un testo o un tema, o quota di un criterio del Laboratorio, raggruppando e suddividendo per mese, anno, partito, profilo o tema legacy. Barre, linee o mappa di calore; ogni barra, punto o cella apre i post che conta; l'analisi si può salvare e verificare.

La richiesta è un `AnalysisSpec` ([spec.py](backend/src/observatory/analytics/spec.py)): il server calcola i numeri e descrive il grafico (`ChartSpec`), il browser disegna soltanto. È il contratto che usa anche l'analista AI. Le quote di un criterio valgono solo per le esecuzioni su un ambito intero, mai per i campioni.

## Chiedi: l'analista AI

In «Chiedi» si fa una domanda in italiano. Il modello (`gpt-6-luna`) la traduce in un `AnalysisSpec`; il server accetta solo valori presenti nel catalogo. La frase «Ho letto così» e i limiti sono scritti dal server a partire dalla richiesta eseguita, non dal modello. Due modi di rispondere:

- **Quanto, chi di più, andamento**: il server calcola i numeri e mostra il grafico con i post dietro ogni punto. Il commento è dell'AI ed è scartato se contiene numeri assenti dai dati.
- **Come se ne parla** (posizione, frame, parole, linguaggio discriminatorio): il server cerca i post con radici alternative (`immigra|migrant|sbarc…`), ne estrae al massimo 40 per partito (6 partiti; estrazione riproducibile) e il modello li annota **senza sapere di chi sono**: pertinenza, posizione verso un bersaglio dichiarato, frame, eventuale meccanismo discriminatorio e citazione letterale. Il server verifica le citazioni, conta, e calcola le parole caratteristiche su tutti i post trovati (log-odds rispetto agli altri). La sintesi è scartata se contiene numeri o citazioni non presenti nel materiale letto. Se il filtro del provider la blocca per il linguaggio citato, viene riscritta dai soli conteggi.

Limiti della lettura: annotazioni automatiche **non validate**, su un campione, non salvate come analisi (restano nella scheda del browser). Le segnalazioni sono indizi da verificare sul post, non verdetti su persone o partiti. I post che non usano le parole cercate restano fuori.

- Richiede `OPENAI_API_KEY` e `OBS_ANALYST_BUDGET_USD` maggiore di zero. Un conteggio costa meno di 0,001 $, una lettura qualche centesimo; il costo massimo è riservato prima di inviare.
- Al provider vanno la domanda, il catalogo (partiti, profili, temi, criteri), i risultati aggregati e, solo per le letture, le caption dei post letti senza autore né partito (le citazioni tornano poi nella richiesta di sintesi con il partito). Mai i commenti.
- La conversazione resta nella scheda del browser.

Nelle ricerche `a|b` significa «una delle due»; parole separate da spazi devono comparire tutte.

## Analisi salvate ed evidenze

«Salva analisi» (Panoramica, Esplora, Confronta, Analizza) invia al server solo la specifica: filtri, misura e criteri. Il server calcola il risultato e registra in PostgreSQL specifica, snapshot, versione delle regole, risultato con impronta SHA-256 e insieme esatto dei post considerati. Da un'anteprima, «Cita come evidenza» aggiunge un post con ruolo (sostiene, contraddice, contesto) e copia del testo letta dal corpus.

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

I test usano SQLite e un provider AI finto (nessuna spesa). Con `OBS_TEST_DATABASE_URL` girano su un database PostgreSQL di prova il cui nome contiene «test» (**viene svuotato**), inclusa la ricerca vettoriale. Dopo modifiche ai contratti API, con il backend attivo: `npm run gen:api`.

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

### Esplorazione visuale collegata

Panoramica, Esplora, Confronta, Analizza e i profili supportano la selezione di un elemento visuale e l'apertura di un perimetro di dettaglio. Le distribuzioni di dettaglio sono query dello stesso insieme di post. Ogni ulteriore selezione aggiunge una condizione AND; le selezioni tematiche non si trasformano in un filtro OR. Si può risalire al livello precedente, aprire le evidenze, salvare una misura o trasferirla in Analizza. Dove la combinazione è rappresentabile dai filtri globali, «Filtra pagina» aggiorna anche i widget della pagina; altrimenti il perimetro resta consultabile e salvabile nel dettaglio.

Il server accetta `AnalysisSpec.within` (chiavi semantiche di categoria, massimo 12) e `matched_only` (solo positivi di un run del Laboratorio). Il dettaglio di una quota conta i post del numeratore. Il contratto è condiviso con query, verifiche e registro delle analisi; le vecchie specifiche senza selezioni conservano il formato persistito precedente. `VisualChart` adatta il risultato neutro a ECharts, con alternative di rappresentazione compatibili (linea/area per serie temporali, anello solo per conteggi di categorie disgiunte ed esaustive, barre raggruppate per matrici contenute). I dati mancanti non sono trasformati in zero. I temi, il tono e le etichette di discorso d'odio legacy restano esplorativi e non validati.

La configurazione libera e persistente di layout dashboard, i grafi semantici e il Canvas investigativo rimangono sviluppi separati. Non sono necessarie chiamate AI per le interazioni visuali.
