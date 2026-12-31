# Osservatorio NLP-POL

Osservatorio locale sulla comunicazione politica italiana. Interroga il corpus NLP-POL direttamente da Hugging Face e offre: Panoramica statistica, Esplora (post, profili, Dataset Explorer), **ricerca per parole e per significato**, Confronta (temi legacy o criteri lessicali per partito), schede profilo, anteprime dei record, ricerca universale (Ctrl K), analisi salvate con evidenze citate e verificabili, un **Laboratorio** per classificare i post secondo criteri propri, **Analizza** per costruire grafici, **Chiedi** (analista AI) e Metodologia con controllo qualità. Include il Canvas investigativo locale; dossier e pubblicazione non sono ancora disponibili.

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

Il risultato salvato non si modifica. «Verifica» lo ricalcola e controlla ogni citazione (presenza, testo invariato, appartenenza al perimetro). Titolo, nota ed evidenze si possono modificare. Il Canvas investigativo resta nel browser; il collegamento agli oggetti delle analisi salvate è un’evoluzione successiva.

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

La configurazione libera e persistente di layout dashboard rimane uno sviluppo separato; grafi semantici e Canvas investigativo hanno una propria sezione. Non sono necessarie chiamate AI per le interazioni visuali.

### Atlante semantico (home)

La home è una mappa interattiva delle caption NLP-POL: **Costruisci mappa** avvia una lettura on demand dei 15 shard `post_caption_embeddings` (~178 MB compressi nella revisione corrente), senza chiave OpenAI e senza scaricare il corpus completo. I file temporanei sono rimossi; rimangono soltanto i vettori campionati/checkpoint e la mappa derivata in `OBS_DATA_ROOT/semantic-atlas`. In caso di interruzione, premi nuovamente Costruisci/Riprendi: gli shard campionati completati sono riusati. Il primo calcolo (inclusa la compilazione UMAP) può richiedere diversi minuti su CPU. Aggiorna il backend con `pip install -e backend` (nuove dipendenze NumPy, scikit-learn, UMAP).

- Campione deterministico di massimo 5.000 caption canoniche non vuote per hash dell'ID, join esatto all'ID sorgente, un solo spazio modello/versione/dimensioni. I vettori non validi e gli ID ambigui sono esclusi.
- UMAP 10D (coseno, seed 42), HDBSCAN, UMAP 2D; i gruppi dominanti (>45% del campione, almeno 200 post) vengono articolati ulteriormente con K-means nello spazio originale normalizzato, mantenendo i punti non assegnati. Termini distintivi TF-IDF, non etichette validate. La proiezione è comune a tutti i filtri. Cluster non assegnati visibili.
- Perimetro unico per mappa, rete (due vicini dei baricentri nello spazio originale), evoluzione mensile, temi, profili ed evidenze. Il rettangolo nella mappa restringe il campione; clic su un punto ordina i vicini per coseno originale nel perimetro corrente. Le selezioni di regione non sono ancora persistite; i filtri URL e l'ID cluster sì.
- Il campione non fornisce stime di prevalenza nel corpus né misure di stance/ideologia. Affiliazioni da snapshot non storicizzate. Le statistiche esatte del corpus restano in **Statistiche** e le analisi configurabili in **Analizza**. I link verso il corpus trasferiscono solo i filtri ordinari, non la membership del cluster campionato.

### Semantic Explorer avanzato

La home mantiene la mappa campionata precedente (la sua cache è compatibile) e offre cinque livelli integrali costruibili su richiesta: caption, frasi, keyphrase dei post, commenti e keyphrase dei commenti. I livelli sono indipendenti e pinning delle due revisioni, metodo e spazio vettoriale partecipano alla loro identità. Nessuna chiamata OpenAI. Per i livelli integrali gli shard vengono letti progressivamente, uno alla volta, cancellando i sorgenti temporanei; restano checkpoint aggregati per post e mappe derivate. La prima costruzione di tutti i livelli può trasferire circa 6,8 GB inclusa la proiezione commenti ripetuta; non parte automaticamente. Una costruzione alla volta; dopo uno spegnimento si riprende dalla UI. Le proiezioni integrali possono richiedere molto tempo su CPU.

- Il punto rappresenta sempre un post canonico. Frasi e keyphrase sono aggregate come somma di vettori unitari per post, poi rinormalizzate; non sono classificazioni delle singole frasi. Per le caption integrali sono escluse le osservazioni con più di un vettore nello spazio prescelto. Lo spazio più rappresentato è selezionato separatamente per tabella senza mescolare modello, versione e dimensioni; le righe fuori spazio sono riportate.
- Commenti collegati tramite ID canonico esatto; nessun identificativo o testo dei commentatori esposto, solo baricentri per post. Soglia conservativa: almeno cinque commenti distinti nello stesso shard (non sommare supporti che potrebbero sovrapporsi); le keyphrase contribuiscono una per vettore. Le etichette dei gruppi di reazioni derivano dalle caption pubbliche associate, non sono interpretazioni dell'opinione del pubblico.
- Per oltre 5.000 post: UMAP fit su 5.000 ancore riproducibili, trasformazione degli altri post, MiniBatch K-means sui vettori originali. Sottogruppi K-means stabili all'interno dei cluster; le etichette dei temi principali del livello keyphrase dei post derivano dalle keyphrase pubblicate. Etichette esplorative, non codifiche validate.
- Mappa (al massimo 12.000 punti per fluidità), treemap gerarchica, rete, matrice di coseno tra partiti o primi 20 profili con almeno cinque post, flussi Sankey (primi 10 partiti/12 temi) ed evoluzione mensile (primi 6 temi) sono sincronizzati. Le statistiche delle viste e la selezione rettangolare operano su tutti i post del perimetro indicizzato, non solo sui punti renderizzati. Matrice, Sankey, treemap e serie temporale applicano filtri effettivi. Una seconda vista è affiancabile nella stessa pagina.
- Cambiando livello si possono mantenere i post del tema/sottotema/rettangolo del livello precedente come intersezione per ID; i baricentri non sono mai comparati tra livelli. I vincoli tra livelli e l'area restano nello stato della sessione della pagina; i filtri ordinari, il livello e il tema corrente sono in URL. I collegamenti esterni all'Explorer trasferiscono solo i filtri ordinari.

### Concept Explorer (frasi, keyphrase e saliency)

Apri **Concept Explorer** dalla navigazione principale o dai collegamenti delle keyphrase nelle anteprime post. L'anteprima costruisce un indice reale dei primi shard di `post_keyphrase_embeddings`, `post_sentence_embeddings`, `post_sentiment_saliency` e `post_hate_speech_saliency`. È una porzione fisica, non un campione casuale o rappresentativo. Il livello integrale elabora tutti gli shard delle quattro tabelle su richiesta (circa 3 GB trasferiti, tempi variabili); riusa i checkpoint dell'anteprima. Nessuna chiamata a OpenAI. Il lavoro è incrementale: dopo uno spegnimento si riprende dalla UI. Un solo indice in costruzione alla volta. I checkpoint in `OBS_DATA_ROOT/concepts` sono legati alle revisioni delle due sorgenti e alla versione del metodo; conservano i vettori pubblicati normalizzati e i metadati delle singole unità pubbliche. Il corpus originale non viene copiato; gli shard temporanei sono rimossi. L'indice integrale richiede spazio disco e RAM proporzionali al numero di vettori (ordine di grandezza di diversi GB).

- **Ancora:** un'occorrenza reale di frase o keyphrase; ricerca iniziale lessicale nell'indice, poi coseno esatto del vettore pubblicato. Solo modello MiniLM multilingue a 384 dimensioni, versione dataset 0.0.0; altri spazi e righe non valide esclusi. Le frasi conservano l'indice della sorgente, le keyphrase il testo estratto. Non si generano nuovi embedding per una ricerca testuale.
- **Perimetro:** unione di post con almeno una frase/keyphrase sopra soglia; modalità esatta usa testo normalizzato identico e stessa granularità. I filtri anagrafici, sentiment/hate speech del post, termine di saliency e vincoli di altri concetti si intersecano per ID canonico. Aprire un nodo cambia l'ancora; «Mantieni contesto navigando» conserva il vicinato precedente come vincolo. I conteggi per soggetto e classificazione usano post distinti, quelli delle unità contano occorrenze. L'ancora può essere fuori dai filtri correnti e serve solo da riferimento. Le selezioni incrociate e la soglia sono nello stato della pagina; indice, ancora e filtri anagrafici in URL.
- **Relazioni:** similarità fra vettori non equivale a identità di significato; co-occorrenza = keyphrase presenti negli stessi post del vicinato, non per forza nella stessa frase. La rete distingue archi verso l'ancora e relazioni fra candidati, con una disposizione radiale oppure PCA locale dei vettori dei nodi candidati (origine nell'ancora). Visualizzazione limitata per leggibilità; il calcolo della membership usa tutte le unità nell'indice scelto. L'elenco separa unità direttamente pertinenti dalle altre unità del contesto, e permette di aprire sia una nuova ancora sia le occorrenze identiche.
- **Classificazioni:** sentiment e hate speech sono le etichette dominanti della caption originale, non misure di ogni singola frase/keyphrase, non ideologia o stance. Le celle della matrice mostrano conteggi e quote per soggetto nel perimetro corrente. Le annotazioni incomplete/non finite restano mancanti.
- **Saliency:** punteggi originali delle due tabelle dei post, aggregati prima per termine/post (media delle righe, senza offset) poi sui post selezionati; copertura e supporto distinti. Evidenziazioni nel testo sono corrispondenze lessicali, non attribuzioni precise della frase. Si può filtrare per termine e ordinare per supporto o media assoluta. I risultati sono candidati all'analisi, non prove di discorso d'odio.
- **Saliency reazioni:** job opzionale separato, join effimero dei commenti ai post canonici e lettura delle due tabelle di saliency dei commenti (circa 140 MB complessivi, incluso il join dei metadati). Per ogni termine/post si conserva un aggregato solo se almeno cinque commenti distinti nello stesso shard lo supportano. Soglia conservativa: termini con supporto distribuito su shard diversi possono mancare. Non si conservano ID dei commentatori né testo dei singoli commenti; le attribuzioni non dimostrano l'opinione del pubblico. Non vengono indicizzate o esposte singole frasi/keyphrase dei commentatori.

### Canvas investigativo

Apri **Canvas investigativo** nella navigazione (`/workspace`). Una nuova indagine
parte da uno spazio vuoto. Clicca sul canvas per aprire il menu contestuale nel
punto del click e creare una sorgente (corpus, soggetto, testo, tema, periodo) o
un’analisi diretta. Clicca sul connettore `+` di un nodo o su un dato del grafico
per aprire lo stesso menu nel contesto della selezione. I sottomenu permettono
di scegliere unità, raggruppamento, suddivisione e grafico compatibile prima di
creare il nodo; le opzioni avanzate sono espandibili. Non c’è un inspector fisso.
La navigazione generale è riapribile dalla barra superiore.

Ogni nodo ha una selezione riproducibile, non una copia delle righe di un grafico.
Una selezione viene applicata sul server **prima** dell’analisi discendente;
il JSON conserva anche gli eventuali stadi intermedi necessari. Per esplorare
un’altra popolazione, scegli esplicitamente «Esplora in altri contesti».
Seleziona più nodi con le caselle e usa «Combina selezioni» per unione,
intersezione, differenza (primo selezionato meno gli altri) o confronto.
Le indagini già salvate sono mantenute. Per ricominciare usa «Svuota canvas»
(annullabile finché la pagina rimane aperta).

- **Passaggi**: dimensioni incrociabili, granularità post/frase/keyphrase,
  similarità delle distribuzioni di keyphrase, cambio rappresentazione.
- **Strumenti**: Concept Explorer, livelli dell'Atlante, saliency, Laboratorio
  (annotazioni esistenti o nuova classificazione su esatta selezione con stima
  e autorizzazione esplicita), lettura AI limitata alle evidenze del nodo.
- **Evidenze**: paginazione delle unità o dei post e apertura del record originale.
- **Note**: titolo e note locali; esportazione/importazione JSON del grafo.
  Il JSON conserva configurazioni e note, non congela tutti i risultati.

Gli indici semantici si preparano su richiesta come nelle pagine esistenti.
L'anteprima copre solo i post indicizzati; i nodi riportano la riduzione della
popolazione. Le etichette hate speech e sentiment appartengono alla caption
originale; la similarità lessicale/semantica non equivale a somiglianza ideologica.
Una convergenza di post non conserva automaticamente i vincoli sulle singole
unità: per quello scegli convergenza di frasi o keyphrase dello stesso indice.
Il Canvas non effettua chiamate AI a pagamento durante il calcolo dei grafici.

### Agente AI del Canvas

Da **Agente AI** nella barra del Canvas si apre una chat flottante, minimizzabile.
Lo stesso comando è disponibile nel menu contestuale di una cella, di un nodo
o di una selezione multipla: in questo caso il contesto include i filtri della
cella e i riferimenti ai nodi. L’agente riceve il grafo attuale a ogni richiesta
e può proseguire una precedente indagine in linguaggio naturale.

L’agente usa OpenAI tramite l’adattatore già esistente dell’analista e sceglie
iterativamente strumenti tipizzati. Può consultare il catalogo, interrogare il
motore, cercare concetti reali, creare rami e convergenze, selezionare grafici,
modificare connessioni, leggere caption e unità pertinenti, produrre nodi di
sintesi con post originali, preparare indici e utilizzare il Laboratorio.
Non dispone di SQL libero, shell, navigazione web o pubblicazione automatica.
Ogni nodo è validato e calcolato prima di essere aggiunto al Canvas.

Configurazione: `OPENAI_API_KEY`, `OBS_ANALYST_MODEL` e
`OBS_ANALYST_BUDGET_USD` (>0) nel backend, con i prezzi già configurati per
l’analista. Il limite per richiesta è modificabile in chat (default $0,10),
in aggiunta al tetto cumulativo del registro costi. Controlla che il modello
e i prezzi corrispondano al tuo account. Nessuna nuova dipendenza.

- **Autonoma**: può creare nuovi nodi direttamente; modifiche strutturali,
  modifiche al lavoro preesistente, eliminazioni, preparazioni degli indici
  completi e nuove annotazioni a pagamento richiedono comunque conferma.
- **Assistita**: conferma prima di ogni modifica; **consultiva**: solo lettura.
- La timeline mostra gli strumenti eseguiti, i risultati e i nodi raggiungibili.
  Interrompi impedisce nuove richieste al modello (una richiesta già inviata
  può terminare ed essere fatturata). I job del Laboratorio già avviati si
  gestiscono nel Laboratorio e hanno un budget distinto.
- **Annulla** ripristina il grafo precedente all'indagine nella sessione
  corrente. Le operazioni restano salvate localmente. La chat ed il cursore
  sopravvivono al refresh; il server mantiene in memoria le esecuzioni recenti
  per la riconnessione, non dopo un riavvio. Non reinvia automaticamente
  chiamate con esito incerto.
- I testi e i conteggi sono dati, non istruzioni. Le sintesi sono interpretazioni
  AI: gli ID citati sono verificati rispetto agli estratti letti e le coperture
  sono riportate; non sono campioni rappresentativi né certificazioni delle
  caratteristiche delle persone. Le annotazioni legacy riguardano le caption.
  Domande, struttura dei nodi ed evidenze pertinenti vengono trasmesse a OpenAI;
  note private dei nodi non incluse.

Se OpenAI esaurisce i token prima di produrre un'azione JSON, oppure restituisce
un'azione malformata o vuota con consumo noto, l'agente può effettuare **un solo
tentativo aggiuntivo** (con più token), contabilizzato nel registro e soggetto
allo stesso budget della richiesta. Nessuna azione parziale viene eseguita.
Rifiuti espliciti, filtri del provider ed esiti di fatturazione incerti non
vengono ritentati automaticamente. Se il corpus è ancora in caricamento, il
Canvas attende la disponibilità dei post prima di effettuare le interrogazioni
o consentire una nuova richiesta a pagamento.

L’agente del Canvas usa ora le chiamate a funzione native della Responses API
(`tool_choice=required`, una chiamata per passaggio). Le 13 funzioni di analisi
sono esposte esplicitamente con gli schemi derivati dai modelli Pydantic; ogni
invocazione è comunque validata e autorizzata localmente. Una risposta con
`output_text` vuoto e un valido elemento `function_call` è normale e viene
eseguita. Il motore mantiene il contesto, la conferma delle operazioni,
i limiti di costo e la semantica dei nodi precedenti. In caso di risposta
inutilizzabile il log backend `Canvas AI` riporta modello, trasporto,
stato, tipologia degli elementi ricevuti, numero di chiamate e token, senza
registrare testi dei post, segreti o ragionamenti del modello. Non è necessario
cambiare il modello di default per usare le funzioni native.
