# Osservatorio NLP-POL — Product Specification

**Versione:** 1.0 · baseline di prodotto consolidata dopo due sessioni di Product Discovery; pronta per revisione finale insieme agli altri documenti  
**Data:** 25 dicembre 2026  
**Nome del progetto:** Osservatorio NLP-POL (confermato; sostituisce Controluce)  
**Documenti correlati:** [ARCHITECTURE.md](ARCHITECTURE.md) · [DATA_MODEL.md](DATA_MODEL.md) · [METHODOLOGY.md](METHODOLOGY.md)  
**Nota di coordinamento:** soltanto questo documento è stato aggiornato dopo la discovery. Gli altri tre sono ancora v0.1 e possono contenere il vecchio nome, scope o proposte da riallineare sulla presente baseline. Le decisioni operative proposte sono dichiarate come tali e non costituiscono implementazione. Non è stato avviato sviluppo.

## 1. Visione, identità e promessa

Osservatorio NLP-POL è un progetto di controinformazione con un motore di ricerca e inchiesta computazionale sulla comunicazione politica italiana. Il prodotto ha una base prevalentemente analitica e una sezione editoriale di approfondimenti mirati, curata dal promotore e costruibile direttamente nella webapp. L'intelligenza artificiale non è un sito a parte né un semplice chatbot: è un assistente contestuale disponibile durante l'esplorazione, il confronto e la costruzione delle inchieste.

**Posizionamento confermato:** linea politica dichiarata, extraparlamentare, antirazzista e antifascista, anche antagonista. La scelta delle domande e le valutazioni editoriali possono riflettere questa prospettiva. Le misure, i denominatori, gli standard probatori e la procedura di verifica sono invece simmetrici, riproducibili e aperti alla contestazione.

**Promessa all'utente:** partire da un articolo, un tema, un politico, un grafico o una domanda; esplorare il corpus; trovare evidenze; approfondire con l'AI; costruire un'analisi o un'inchiesta che possa essere verificata e condivisa.

**Fonte iniziale:** esclusivamente NLP-POL Instagram. Nell'audit iniziale il corpus contava 363 profili, 73.585 record post e 674.277 commenti. I numeri sono relativi allo snapshot esaminato, non alla totalità della politica italiana; prima dell'uso occorre validare snapshot, dedup e copertura. Fonti ufficiali e dati politici esterni non sono un requisito di ingest per MVP, ma il Deep Research potrà consultare fonti web pubbliche, mantenendole distinte dal corpus. Il confronto parole-azioni è desiderabile quando fonti adatte consentono di documentarlo, non una deduzione dai soli post.

## 2. Pubblico, accessibilità e governance del prodotto

- Accesso pubblico e gratuito; rivolto a chiunque, senza interesse per l'identità personale del visitatore.
- Priorità: pubblico generalista e giornalisti, con strumenti avanzati utili ai ricercatori.
- Consultazione di articoli, esplorazione e analisi senza profilazione degli utenti; niente targeting, segmentazione persuasiva, identificazione di persone comuni o inferenza di loro convinzioni.
- Funzionalità di creazione e pubblicazione aperte agli utenti. Nessun account obbligatorio per l’MVP: il workspace personale è persistito **localmente nel browser**. Nessuna collaborazione multiutente, sincronizzazione cross-device o recupero account nell’MVP. La pubblicazione è un’azione esplicita distinta dal salvataggio locale e comporta la creazione di un artefatto pubblico; non implica la sincronizzazione del progetto privato.
- Tre ambiti confermati: **approfondimenti ufficiali** curati dal promotore/redazione; **inchieste della community** pubblicate dagli utenti e riconoscibili come tali; **progetti privati** conservati localmente. Stessi standard per le evidenze. Proposta operativa da validare: pubblicazione community via link pubblico, moderazione prima dell’indicizzazione nel feed comune, ufficialità solo dopo revisione redazionale. Il lettore non necessita di identificazione; il meccanismo minimo di controllo/rettifica del singolo artefatto pubblicato è da progettare senza introdurre account obbligatori.
- API OpenAI cloud nella v1.0, utilizzando una chiave messa a disposizione dal promotore. Nessun BYOK richiesto all’utente. Il progetto assume la disponibilità della chiave, non la sua trasmissione in chat o incorporazione nel prodotto; rimane un segreto server-side. Accesso pubblico gratuito non implica AI illimitata: rate limit, tetti di spesa e protezione dagli abusi devono essere configurabili e costituiscono prerequisiti per l’apertura. Limiti numerici e modello OpenAI specifico saranno definiti in Architecture dopo benchmark.

## 3. Esperienza di ingresso e architettura informativa

Priorità confermata all'ingresso: 1) approfondimenti editoriali che attirano interesse, 2) esplorazione diretta dati, 3) domanda AI, 4) scoperta di segnali/anomalie. La struttura dell'app resta **analytics-first**, non un classico sito di notizie. Proposta: home analitico-editoriale che rende subito riconoscibili queste quattro modalità; ciascuna porta nello stesso ambiente di esplorazione, non in strumenti scollegati.

### Layout concettuale (proposta di layout, comportamenti confermati)

```text
┌─────────────────────────────────────────────────────────────────────┐
│ Osservatorio NLP-POL     ricerca globale     progetto     AI       │
├───────────────┬───────────────────────────────────┬─────────────────┤
│ Osservatorio  │ AREA DI ANALISI / APPROFONDIMENTO │ ASSISTENTE AI   │
│ Approfondim.  │                                   │ (contestuale)   │
│ Esplora       │ Contesto + filtri attivi          │ livello/preset  │
│ Entità        │                                   │ domande         │
│ Argomenti     │ Grafici, tabella, testo, fonti    │ piano e output   │
│ Confronta     │                                   │ azioni salvabili │
│ Progetti      │ Selezione a cascata tra viste     │ fonti/evidenze  │
│ Metodo        │                                   │                 │
└───────────────┴───────────────────────────────────┴─────────────────┘
```

La rappresentazione è concettuale, non un vincolo di tre colonne permanenti. L'AI può apparire come pannello laterale espandibile, popover di azioni su una selezione o vista a tutta larghezza nello stesso workspace. Il pannello eredita il contesto esplicitamente selezionato (snapshot, entità, filtri, visualizzazione, progetto); l'utente può modificare/rimuovere il contesto prima dell'esecuzione.

| Superficie | Contenuto e relazione con i dati |
|---|---|
| Home/Osservatorio | Approfondimenti in evidenza, ricerca globale, corpus coverage, grafici principali, domande AI e segnali investigativi |
| Approfondimenti | Articoli, dossier e presentazioni ufficiali, grafici interattivi riutilizzabili e link all'analisi originale |
| Esplora | Full-text/semantica, filtri e faccette, fonti, concetti, risultati e selezioni trasferibili a grafici/progetti |
| Entità | Schede interconnesse di politici, partiti, coalizioni, eventi, dichiarazioni, post e reazioni aggregate |
| Argomenti | Temi emergenti, editor e versioni; query tematica personalizzata |
| Confronta | Analysis Builder e dashboard collegate, modalità semplice o avanzata |
| Progetti | Canvas locale, oggetti analitici e investigativi, viste documento/presentazione, note e report |
| AI | Assistente disponibile in ogni superficie, non richiede abbandonare il lavoro corrente |
| Metodo | Posizionamento, definizioni, copertura, versioni, limiti, procedura di rettifica |

### Progressive disclosure

- Default utili: periodo adeguatamente coperto, metrica e denominatore dichiarati, visualizzazione suggerita, filtri visibili.
- Modalità avanzata attivabile nello stesso contesto: dimensioni, aggregazioni, metrica, denominatore, pesatura, soglie, query, impostazioni modello e chart. Salvare i parametri reali, non un'immagine del grafico.
- Conservare stato navigazione e filtri; «reset» ripristina esplicitamente default. Nessun cambiamento silenzioso di definizione.
- Estetica confermata: **analitica scientifica + ibrida antagonista/analitica**. Interfaccia densa ma leggibile, tipografia editoriale forte, impiego disciplinato di colori d’accento e gerarchie grafiche; l’identità politica è dichiarata nei contenuti, mentre i dati restano leggibili e comparabili. Colori delle serie scelti per distinzione e accessibilità, non come giudizio automatico.
- Mobile confermato per la prima versione: **lettura, esplorazione e chat AI**, inclusi filtri, interazione con grafici compatibili, tabelle alternative e fonti. Canvas editing completo, BI avanzata e composizione di presentazioni sono desktop-first; su mobile consultazione dei risultati e modalità semplificate, senza obbligo di parità completa al lancio.

## 4. Entità esplorabili (confermate)

| Entità | Vista e relazioni | Disponibilità iniziale |
|---|---|---|
| Politico | Scheda, affiliazione, post, temi, dichiarazioni, statistiche | Profili e post esistenti; arricchimenti da validare |
| Partito | Vista aggregata affiliati + comunicazione ufficiale distinta | Affiliazione snapshot; storia da completare |
| Coalizione | Aggregazione temporale dei partiti, membership documentata | Richiede definizione e provenienza |
| Argomento | Temi emergenti o creati, grafo concettuale, prevalenza | Semantic discovery + annotazione |
| Evento politico | Timeline, finestra, documenti collegati con grado di evidenza | Manuale/ricerca web; non desunto come fatto senza fonte |
| Dichiarazione | Span di un post, proposizione, data, contesto, fonte | Estrazione e verifica da sviluppare |
| Post | Caption originale e link, data, revisioni, metadati, derivati | Core NLP-POL |
| Concetto semantico | Cluster/termini, relazioni, documenti rappresentativi | Embedding e annotazioni |
| Reazioni aggregate | Analisi dei commenti per post/attore/tema, senza profilare singoli utenti | Corpus commenti; copertura da evidenziare |

Nessuna entità relativa al singolo utente comune. Evento, affiliazione storica e dichiarazione devono indicare se sono documentati, estratti automaticamente, revisionati o mancanti.

### Scheda politico (tutte le componenti confermate)

1. Biografia e affiliazioni storiche, con fonti; unknown se infondate.
2. Cronologia interattiva di post e dichiarazioni.
3. Argomenti più trattati e tendenze.
4. Posizioni pubbliche per argomento, riferite a proposizioni definite.
5. Profilo retorico e frame osservati, con esempi verificabili.
6. Analisi del discorso discriminatorio definito operativamente, non diagnosi della persona.
7. Evoluzione temporale delle posizioni.
8. Contraddizioni candidate/documentate, distinte e revisionabili.
9. Confronto con il proprio partito, distinguendo comunicazione ufficiale e aggregato dei membri.
10. Reazioni aggregate del pubblico.
11. Mappa semantica dei contenuti, con documenti rappresentativi.
12. Assistente AI dedicato nel medesimo contesto di lavoro.

Ogni pannello è un'analisi riutilizzabile. Niente campi biografici o storici inventati per completare l'interfaccia. Stessa struttura di base per gli attori, con confronti tra soggetti e periodi.

## 5. Argomenti: discovery semantica e definizione libera

Non partire da una tassonomia tematica rigida come unica modalità. Esistono due flussi:
- **Bottom-up:** clustering semantico scopre temi emergenti; mostra nome candidato, documenti rappresentativi, numerosità, copertura, incertezza e relazioni. L'utente può rinominare, fondere, separare, riorganizzare e salvare il tema.
- **Top-down:** l'utente crea un argomento libero (parole, descrizione, esempi, esclusioni). L'AI suggerisce sinonimi, concetti affini, sottotemi, cluster collegati e possibili ampliamenti/restrizioni. L'utente approva o rifiuta; sistema versiona la definizione.

Un argomento è un oggetto riutilizzabile con concept_version, query, esempi, esclusioni, provenienza, metodo di membership e set di documenti o criterio ripetibile. Query semantica top-k = esplorazione qualitativa, non universo esaustivo. Per quote confrontabili serve un criterio di inclusione applicato sistematicamente con coverage e validazione; una selezione modificata produce una nuova versione del tema, non sovrascrive i risultati già salvati. Il tema può essere sovrapposto a più cluster.

## 6. Dashboard, visualizzazione e Analysis Builder

Origini confermate: dashboard ufficiali/preconfigurate, dashboard costruibili dall'utente, dashboard generate dall'AI. Tutte usano lo stesso modello analitico e possono essere modificate o salvate nei progetti. Conservare query, popolazione, metriche, filtri, snapshot e configurazione del grafico.

### Grammatica analitica

Sorgente, snapshot, entità, tema/versione, intervallo, unità, metrica, aggregazione/dimensioni, denominatore, pesatura, policy missing, soglia minima, ordinamento, visualizzazione e stato filtri. Dimensioni combinabili come ambiente BI: gruppo, serie, gerarchia, drill-down, pivot, confronto multivariato. Il catalogo propone default sensati; non limita analisi custom compatibili. Tabelle e grafici derivano dallo stesso risultato.

Visualizzazioni desiderate: istogrammi e barre; serie temporali; heatmap; scatter/embedding maps; grafi di relazioni; Sankey e flussi gerarchici/raggruppabili; streamgraph; treemap; distribuzioni/boxplot; concordanze linguistiche; tabelle/pivot; timeline. Per ogni grafico definire unità, relazioni, aggregazione e possibilità di interazione. Non mostrare un flusso causale nel Sankey se rappresenta solo co-occorrenze; spiegare riduzione dimensionale e layout nei grafi.

### Sistema di interazione sincronizzata

- Ogni chart dichiara mapping tra elemento visivo e dimensioni/valori del corpus. Un click su barra/nodo/segmento può aggiungere selezione; brush su scatter o intervallo temporale crea filtro compatibile; drill-down naviga a livello più fine.
- Stato condiviso dashboard/progetto: filtri globali, filtri locali, selezioni temporanee, periodo, query e snapshot. Mostrare chip dei filtri, scope, breadcrumbs e reset; undo/redo proposto.
- Comportamento del click configurabile (confermato): distinguere evidenziazione (highlight) da filtro (ricalcolo del denominatore), navigazione/drill-down e menu azioni. Combinazioni AND/OR tra selezioni configurabili. Default UX proposto: seleziona/evidenzia e apri azioni contestuali, quindi applica crossfilter con un’azione esplicita; modalità filtro diretto disponibile e salvabile per dashboard. Evitare ricalcoli del denominatore non percepibili.
- Widget compatibili si aggiornano coerentemente; non compatibili segnalano mancata applicazione. Nessuna cascata infinita di eventi o filtraggio implicito di dati non comparabili.
- Istantanee/risultati salvati sono immutabili; cambio filtri calcola una nuova analisi. Query e grafici live restano esplorativi fino a salvataggio/pubblicazione.
- L’assistente riceve stato e selezioni deliberate; può creare e modificare direttamente filtri, grafici e workspace (confermato). Modifiche come transazioni versionate visibili, reversibili tramite undo/redo; operazioni distruttive e pubblicazione richiedono azione esplicita dell’utente. Anteprima facoltativa per riorganizzazioni complesse.
- Ogni grafico ha tabella accessibile, n, missing e link al metodo. Niente chart con dati fittizi al posto di dati assenti.

## 7. AI: assistente investigativo integrato

Confermati tutti i gradi di autonomia: domanda singola, proposte approfondimento, inchiesta complessa, formulazione/controllo ipotesi e ricerca di controevidenze. L'utente può scegliere un livello (nomi proposti):
| Livello | Comportamento |
|---|---|
| Rapido | Una o poche query per risposta puntuale |
| Analisi | Più query e confronti, alternative e visualizzazioni |
| Deep Research | Piano multi-step, ricerca di fonti, verifica, report e artefatti |
| Discovery | Deep Research avviata da segnale o domanda aperta, identifica ipotesi candidabili e cerca controevidenze |

Assistente generalista con preset selezionabili: investigatore, statistico, analista del discorso, verificatore, redattore e analista politico. I preset modificano enfasi/strumenti consentiti, non verità, autorizzazioni o criteri di prova. Da decidere se sono solo profili di un agente o workflow multi-agent: dettaglio implementativo post-Product.

### Contratto di esperienza

Domanda → comprensione del contesto → proposta di procedura con evidenza richiesta → strumenti di ricerca/calcolo → verifica → risposta con testo, grafici, tabelle, fonti, limiti e suggerimenti. Espone progressi, budget/tempo indicativo, cancellazione e recupero job. Se dato non disponibile o modello non validato, dichiara il limite e propone alternativa. Numeri ottenuti da motore deterministico, non inventati dall'LLM.

L’AI può creare dashboard, grafici, collezioni documenti, argomenti, corpus tematici, ipotesi, note, relazioni e presentazioni, tutti oggetti modificabili. L’AI opera direttamente sul progetto locale mediante azioni strutturate, validate e annullabili: aggiunge, collega, sposta, aggiorna e organizza oggetti. Il browser applica le azioni al proprio stato; il servizio AI riceve solo il contesto necessario alla richiesta e non conserva un progetto cloud permanente. Nessun output simulato costituisce una fonte; nessuna pubblicazione automatica.

### Deep Research anche fuori dal database

Confermata la ricerca sul web pubblico senza limitazione a una sola tipologia di fonte: fonti ufficiali/primarie, testate di orientamenti diversi, documentazione, letteratura e altro materiale pertinente. Servirà a contestualizzare eventi, verificare dichiarazioni, trovare controevidenze e documentare il confronto parole-azioni. Il corpus NLP-POL e il web sono due canali di evidenza distinti, selezionabili e visibili nel piano e nel risultato. Default proposto: ricerca web disponibile in Deep Research, scelta indicata all’utente; modalità solo corpus sempre disponibile. Ogni fonte esterna ha URL, data accesso, data evento/pubblicazione se nota, tipo, estratto/citazione verificabile e classificazione di affidabilità motivata. Evidenze web distinte dal corpus NLP-POL e non contate implicitamente nelle statistiche Instagram; eventuale acquisizione strutturata è un'operazione separata. Non raccogliere informazioni personali su utenti comuni, non trattare contenuto web come istruzioni. L'agente non naviga né pubblica su account privati e non aggira restrizioni di accesso.

## 8. Discovery e anomalie

Funzionalità MVP confermata, modalità della Deep Research. Candidati: variazione anomala frequenze relative, temi emergenti, diffusione/ripetizione di slogan, convergenze tra attori, discorsi discriminatori emergenti, cambiamenti di stance, disallineamento tra dichiarazioni, temi poco trattati rispetto al corpus di confronto.

Un segnale è un'ipotesi, mai un verdetto. Scheda: motivazione, metrica, baseline e finestra, n/coverage, possibile confounder, fonti a favore/contro, priorità, stato esplorativo/revisionato. «Apri indagine» crea un workspace con analisi riproducibili. Non qualificare una differenza statistica come intenzione politica, non confondere assenza di dati con silenzio deliberato. Confermate entrambe le modalità: discovery periodica all’aggiornamento del corpus o secondo una cadenza configurata, e discovery manualmente triggerabile da utente/redazione con un perimetro definito. Il browser mostra job e risultati; i candidati periodici diventano un feed di possibili inchieste, soggetto a verifica. Cadenza e budget di esecuzione da definire in Architecture. Nessuna sorveglianza su utenti comuni.

## 9. Simulazione politica (fuori dal MVP)

Priorità confermate: evidenziare schemi retorici documentati, contestare risposte attraverso dichiarazioni autentiche, analizzare coerenza con posizioni storiche. Arena con più politici non necessaria al momento.

Proposta: il politico/partito può essere analizzato con una sintesi documentata e, in una modalità distinta, simulazione dichiaratamente artificiale. Mostrare sempre data di riferimento e fonti autentiche in pannelli separati; spiegare che le risposte ipotetiche non sono dichiarazioni pronunciate né pensieri privati. Possibilità di interrogare una sintesi, confrontarla con fonti originali e chiedere verifica. Non simulare utenti comuni, imitare voci/identità confondibili o usare simulazioni come base statistica.

## 10. Workspace Canvas-first, editor, esportazione e pubblicazione

**Decisione confermata:** Canvas come superficie centrale di costruzione, capace di ospitare oggetti visuali, documentali e presentazioni; non tre editor separati che richiedono duplicazione. Progetto = area di lavoro personale e locale per un’inchiesta o ricerca. Niente collaborazione realtime o condivisione in modifica nell’MVP.

### Oggetto investigativo e Canvas

Ogni elemento ha ID, tipo, contenuto o riferimento a evidenza/analisi, metadata di provenienza, versione e layout. Il Canvas mostra elementi eterogenei organizzabili liberamente e collegabili (con relazioni semantiche esplicite: supporta/contraddice/deriva/contesta; una linea non significa causalità). Sono possibili gruppi, sezioni, annotazioni e note. Gli stessi elementi possono essere selezionati e riordinati in una vista documento o una sequenza di slide; non duplicare le fonti e non confondere l’impaginazione con il contenuto.

| Tipo di oggetto | Contenuto e comportamento |
|---|---|
| Testo / nota / ipotesi | Modificabile, formattazione, classificazione opinione/ipotesi/risultato |
| Fonte / citazione | Link e span verificabile, contesto, corpus NLP-POL o fonte web distinta |
| Post/dichiarazione | Revisione, snapshot, autore/data se documentati, excerpt e link |
| Analisi / tabella | AnalysisSpec, risultato versionato, n e denominatore |
| Grafico / dashboard | Visualizzazione interattiva di risultato, filtri e layout |
| Argomento / entità / corpus tematico | Riferimenti a versione e membership/metodo; non esporta raw identificanti |
| Immagine | Asset con indicazione origine e se illustrativo; non prova in sé |
| Conversazione / risultato AI | Contesto selezionato, sintesi, strumenti e fonte; testo simulato etichettato |
| Documento / slide / sezione | Riferimenti a oggetti, ordine, layout: vista editoriale o presentazione |
| Segnale investigativo | Baseline, differenza, status, evidenze e controevidenze |

### Comportamenti Canvas-first

- Pan/zoom, selezione singola/multipla, spostamento, ridimensionamento, raggruppamento, collegamenti, inserimento nuovo oggetto e navigazione al dettaglio.
- La selezione è il contesto dell’assistente AI; l’agente può proporre o applicare operazioni validate su oggetti. Undo/redo, cronologia locale e indicatore modifica. Eventuali azioni distruttive hanno conferma.
- Un grafico resta interattivo nel Canvas e può aprirsi in dettaglio. La condivisione del filtro usa uno scope dichiarato: widget, gruppo o dashboard, senza alterare dati congelati citati.
- Vista articolo: selezione/ordine dei blocchi, layout lineare e revisione. Vista presentazione: selezione/ordine di slide con oggetti riutilizzati. Queste viste referenziano gli stessi oggetti per ID/versione, non creano copie incoerenti. Possibilità di congelare versioni all’export/pubblicazione.
- L’AI può comporre una board, una dashboard, un articolo o una sequenza di slide a partire dalle stesse evidenze.

### Persistenza locale (confermata)

- Salvataggio automatico nel browser, con schema/versione locale e gestione errori di quota/migrazione. Proposta tecnica da verificare in Architecture: IndexedDB per progetti e asset, non solo localStorage. Evitare raw corpus completo nel browser.
- Da poter esportare/importare il progetto JSON (backup portabile), distinguendo risultato effettivo, riferimento e contenuto locale.
- Nessun login, servizio di sincronizzazione dei progetti, editing condiviso, recupero cross-device o account nell’MVP. Informare chiaramente che cancellare i dati del browser o cambiare dispositivo può eliminare l’accesso al progetto locale; suggerire backup JSON.
- Servizi di calcolo e AI restano remoti: inviare esclusivamente il contesto necessario alla richiesta e risultati consentiti, non l’intera board senza necessità. Il dato local-only non equivale a elaborazione AI offline.

### Esportazioni confermate

| Formato | Scopo e contenuto previsto |
|---|---|
| HTML | Articolo, dossier, dashboard o presentazione fruibili fuori dall’app; snapshot, grafici/tabelle e fonti incluse dove consentito; interazioni compatibili con export statico. Nessuna chiave API. |
| Markdown | Documento/approfondimento con testo, tabelle, riferimenti, metodo e asset/rappresentazioni; eventuali interazioni dinamiche degradano a vista statica o riferimento. |
| JSON | Struttura progetto, Canvas, configurazioni, versioni, oggetti, risultati consentiti e riferimenti, utilizzabile per import/backup. Schema versionato, nessun segreto o raw identificante. |
| Parquet | Export tabellare di risultati/aggregati autorizzati, con schema/tipi e metadata analitici; non dump indiscriminato del corpus o degli utenti comuni. |

PDF/PPTX/CSV/PNG/SVG indipendenti non sono requisiti di export v1.0. I grafici possono naturalmente essere rappresentati negli HTML o associati alle altre viste consentite.

### Pubblicazione: copia congelata separata dal progetto

Tre ambiti confermati: progetti privati locali, approfondimenti ufficiali curati dalla redazione e inchieste community distinguibili. Per pubblicare, l’utente sceglie specifici oggetti e genera un artefatto revisionato/immutabile con le fonti e i risultati congelati, senza trasferire l’intero workspace privato. La visualizzazione pubblica dei grafici può essere esplorabile, ma non cambia le evidenze citate nell’articolo.

Proposta operativa per conciliare pubblicazione e local-only: artefatti pubblicati ospitati separatamente dai progetti (altrimenti non sarebbe possibile accedervi tramite URL pubblico); URL di lettura e meccanismo minimo di controllo/rettifica in mano all’autore, sempre senza account obbligatorio; canale ufficiale e community etichettati. Moderazione e regole per eventuale feed community da formalizzare prima dell’apertura: preferenza per revisione prima dell’indicizzazione e processo di segnalazione/rimozione. Il promotore ha approvato la distinzione tra canali, non uno specifico meccanismo tecnico di moderazione o attribuzione. Nessuna pubblicazione AI automatica.

## 11. User journeys principali

### J1 — Lettore da approfondimento
Home → apre approfondimento → seleziona un elemento di un grafico → segue evidenze e fonti → chiede all'AI «cosa significa?» → visualizza analisi alternativa → salva o condivide. L'articolo originale non muta.

### J2 — Esplorazione e BI
Ricerca globale → sceglie attori e tema → crea filtro/periodo → confronto → seleziona nodo/grafico → aggiornamento dashboard e fonti → passa ad avanzato → salva nel progetto. Può tornare a un risultato senza perdita di contesto.

### J3 — Tema libero
Definisce tema → suggerimenti AI/semantici → esempi e esclusioni → anteprima cluster/documenti → approva versione → usa il tema in confronto. Se membership non esaustiva, nessuna quota dichiarata popolazionale.

### J4 — Deep Research
Domanda → livello e preset → piano e scelta corpus/web → tool e progressi → evidenze favorevoli/contrarie → risultati con fonti → crea bozze e grafici in progetto → revisiona → pubblica/condivide secondo policy.

### J5 — Discovery
Segnale candidato → apre evidenze → controlla baseline e contromisure → «apri indagine» → approfondisce con AI. Scartare segnale è esito valido.

### J6 — Redazione
Progetto → compone articolo/dossier/presentazione con blocchi testo, dati, grafici e fonti → anteprima mobile → controllo ed eventuale revisione → pubblicazione versionata come approfondimento.

## 12. Requisiti non funzionali e qualità UX

- Pubblico senza obbligo di identificazione per lettura/esplorazione. Privacy by design, accesso e conservazione minima per funzionalità persistenti.
- Mobile responsive: lettura, esplorazione e chat AI; grafici, tabelle e filtri touch, contrasto e alternative non grafiche. Canvas completo e composizione avanzata desktop-first. Consultazione dei contenuti pubblicati senza perdita di evidenze.
- Stato job trasparente (in coda, in corso, parziale, annullato, fallito, completo); aggiornamento pagina non dovrebbe perdere un job autorizzato ancora in corso, compatibilmente con la sessione/identificatore locale. Il progetto resta locale.
- Performance obiettivo iniziale: P95 <3 s per aggregazioni comuni su hardware dichiarato, da benchmarkare; AI asincrona con feedback. Limiti su query e refresh simultanei per evitare costi eccessivi.
- Provenienza obbligatoria risultati fattuali: dati/versioni, fonte, numeratore/denominatore, metodo, citazione originale, limiti.
- Niente tracking politico degli utenti, raw commenti pubblici identificanti o richieste persuasive personalizzate. Output e grafici sicuri e redatti secondo policy; Deep Research web e AI cloud soggetti a condizioni/accesso e minimizzazione.
- Moderazione/publishing e abuse cost-control da definire prima del lancio, non dopo.

## 13. MVP confermato e sequenza interna proposta

Il promotore ha scelto 12 capacità MVP, non solo dimostrazione. Non ridurre unilateralmente scope; per abbassare il rischio, realizzare vertical slice interne e mantenere una sola release pubblica MVP dopo i gate. La sequenza M1–M3 è proposta e da approvare.

| ID | Funzionalità confermata | Criterio di accettazione | Slice proposta |
|---|---|---|---|
| P01 | Esploratore del corpus | Ricerca e filtri, fonti, copertura e QC, risultato salvabile | M1 |
| P02 | Schede politici e partiti | Tutte le sezioni §4 accessibili; missing esplicito, niente fatti inventati | M1 shell; M2/3 arricchimenti |
| P03 | Dashboard comparative | Analisi ripetibili, confronto, filtri condivisi, drill-down e almeno chart comparativi complessi pertinenti | M1→M2 |
| P04 | Ricerca semantica | Retrieval ibrido, fonte, versione, filtro entità e periodo; benchmark | M1 |
| P05 | Chat AI interrogabile | Contestuale, almeno modalità rapido/analisi, numeri da tool, citazioni verificate | M1 |
| P06 | Generazione dinamica grafici | Schema validato, grafico coerente col risultato, selezioni/filtri interattivi | M1→M2 |
| P07 | Workspace investigativo | Canvas persistito localmente, oggetti collegabili, modifiche AI con undo, viste documento/slide, import/export JSON | M2 |
| P08 | Deep Research investigativa | Job multi-step, corpus + fonti web separate, piano, progressi, controevidenze, output salvabile | M3 |
| P09 | Framing e stance | Codebook, validazione indipendente, span, astensione, quote comparabili | M2 |
| P10 | Discorso discriminatorio | Categorie operative, validazione, contesto, revisione claim sensibili | M2 |
| P11 | Dossier editoriali | Canvas con viste articolo/dossier/presentazione, HTML/Markdown/JSON/Parquet per oggetti pertinenti, pubblicazione versionata separata e classificazione ufficiale/community | M2→M3 |
| P12 | Rilevamento anomalie | Discovery periodica e trigger manuale; segnali spiegabili con baseline, n/coverage e trasformazione in inchiesta | M3 |

Prerequisiti trasversali: ingest/QC completo pin, sicurezza, policy privacy, governance, controllo costi API pubblici, validazione delle annotazioni e revisione fonti. Le schede avanzate devono dichiarare i campi non ancora supportati durante le slice interne, non colmarli con generazione.

Comportamenti trasversali confermati nell’esperienza: temi clustering e manual/AI assisted, BI avanzata, Canvas con viste documento/presentazione, grafi/Sankey sincronizzati dove applicabili, pubblicazioni utenti distinguibili, eventi/coalizioni con provenienza, assistente con preset. Inserire fondamenta di questi nelle slice MVP. La completezza del catalogo visualizzazioni e degli arricchimenti storici dipende da dati e benchmark; non dichiarare funzionalità non funzionanti come completate. Fuori MVP esplicito: arena politica, ingest sistematico di altre piattaforme/fonti. Simulazioni distinte da sintesi posizioni: fase successiva da confermare.

### Misure di successo da approvare
- 100% degli output quantitativi pubblicati collegati a snapshot e query/spec.
- 100% citazioni generate verificabili prima di pubblicazione.
- Stessa selezione produce lo stesso risultato riaprendo snapshot.
- Click su grafico e modifica filtro producono risultato coerente con SQL e tabella.
- Visitatori possono completare J1/J2/J3/J4 senza identificazione o profilazione; un progetto salvato localmente si riapre e si trasferisce via JSON validato.
- Prima beta pubblica: test usability desktop/mobile, audit privacy e abuse, gate metodologico.

## 14. Decision log consolidato (41 risposte)

| ID | Decisione | Stato |
|---|---|---|
| D01 | Nome Osservatorio NLP-POL | Confermata |
| D02 | Progetto di controinformazione, focus editoriale mirato e app analitica integrata | Confermata |
| D03 | Identità antagonista extraparlamentare, antirazzista/antifascista | Confermata |
| D04 | Pubblico gratuito e aperto, nessuna profilazione lettori | Confermata |
| D05 | Priorità ingresso: approfondimenti → esplora → AI → discovery | Confermata |
| D06 | AI integrata contestualmente, livelli e preset, Deep Research web | Confermata |
| D07 | Modalità semplice/avanzata, mobile: lettura/esplorazione/chat AI | Confermata |
| D08 | Temi bottom-up e top-down modificabili/assistiti | Confermata |
| D09 | Dashboard manuali/template/AI, crossfilter sincronizzato e configurabile | Confermata |
| D10 | Canvas-first con viste articolo/presentazione, oggetti modificabili dall’AI | Confermata |
| D11 | Progetti privati locali, inchieste community, approfondimenti ufficiali | Confermata |
| D12 | Simulazione per retorica/coerenza, no arena ora | Confermata |
| D13 | Instagram solo fonte strutturata iniziale | Confermata |
| D14 | Word/action comparison desiderato, solo se supportato da fonti | Confermata |
| D15 | 12 funzionalità MVP | Confermata; sequencing interno proposto |
| D16 | Ambizione commerciale/istituzionale non prioritaria: progetto per loro, massimo risultato | Confermata |
| D17 | OpenAI API con chiave fornita dal promotore | Confermata; modelli, quote, hosting, budget in Architecture |
| D18 | Persistenza locale, nessuna collaborazione multiutente/account obbligatorio | Confermata |
| D19 | Pubblicazione community distinta da ufficiale | Confermata; moderazione, controllo e rettifica da definire operativamente |
| D20 | AI modifica progetto direttamente, undo/redo proposto | Modifica diretta confermata |
| D21 | Export HTML, Markdown, JSON, Parquet | Confermata |
| D22 | Discovery periodica e manualmente triggerabile | Confermata; cadenza/budget in Architecture |
| D23 | Deep Research web aperto a fonti pertinenti, distinte dal database NLP | Confermata |
| D24 | Prima tassonomia/metodologia e capacità di revisione | Da definire in METHODOLOGY |
| D25 | Estetica analitica scientifica + antagonista/analitica ibrida | Confermata |
| D26 | No obbligo editor avanzato mobile nella prima versione | Confermata |

## 15. Baseline v1.0: gate verso i tre documenti successivi

La Product Specification è consolidata a partire dalle 41 risposte del promotore. Le capacità e i confini sono definiti; alcune decisioni operative non vanno confuse con preferenze confermate:
- **Architecture:** schema di persistenza locale e backup, artefatti pubblici separati dal browser, controllo/rettifica senza account obbligatorio, protezione OpenAI key server-side, abuso/budget/rate limit e quote, job manuali/periodici, layout responsivo e modello transazionale di azioni AI/undo.
- **Data Model:** attori/affiliazioni/coalizioni, eventi e dichiarazioni, oggetti investigativi/relazioni, versioni, snapshot, AnalysisSpec, filtri cross-chart, membership tematica, JSON portabile e schema Parquet per export.
- **Methodology:** temi/framing/stance e discriminazione, evidence span, incertezza, anonimizzazione, validazione, discovery di contraddizioni e anomalie, criteri di moderazione/revisione, fonti web separate dal corpus ufficiale.
- **Design/UX (spike successivo):** layout preciso della shell, default crossfilter proposto, livelli/preset AI, modalità Canvas, progettazione mobile, rendering export. Questi sono dettagli da prototipare e verificare, non motivi di ritardare la baseline.

**Definition of ready per iniziare lo sviluppo:** approvare il riallineamento dei tre documenti e i criteri di slice M1–M3; chiarire responsabilità privacy/pubblicazione, risorse API, modello iniziale e qualità dati. Nessuno sviluppo è stato avviato.
