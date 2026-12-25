# Osservatorio NLP-POL — Design System & UX Specification

**Versione:** 1.0 · baseline consolidata dopo 50 risposte di Design Discovery  
**Data:** 25 dicembre 2026  
**Progetto:** Osservatorio NLP-POL  
**Riferimenti:** [PRODUCT.md](PRODUCT.md) · [METHODOLOGY.md](METHODOLOGY.md) · [DATA_MODEL.md](DATA_MODEL.md) · [ARCHITECTURE.md](ARCHITECTURE.md) (tutti v1.0)  
**Stato:** specifica di progettazione, non mockup approvato né implementazione. Token e misure numeriche sono proposte iniziali da validare mediante prototipi e test su dati reali. Nessun nuovo requisito di infrastruttura o modifica dello scope MVP è implicito.

## 1. Direzione del prodotto e principi di design

L'Osservatorio è un ambiente investigativo integrato sulla comunicazione politica italiana, non una raccolta di dashboard isolate, un sito di notizie convenzionale o una chat separata. Il suo centro è il passaggio fluido fra esplorazione, analisi, evidenze, assistenza AI, costruzione di un'inchiesta e pubblicazione.

**Direzione confermata:** sintesi di rigore scientifico, giornalismo investigativo e strumenti di intelligence/ricerca, con elementi editoriali antagonisti. Radicalità, precisione, accessibilità, indipendenza, complessità intellettuale e urgenza politica si manifestano attraverso i contenuti, non attraverso una skin militante che ostacola il lavoro. Grafica elegante, in linea, pulita. Prima fruizione e poi estetica.

Priorità dichiarate: **potenza analitica, libertà investigativa, qualità narrativa**. Accessibilità e comprensibilità per il lettore generalista rimangono principi del Product; non è richiesto un programma formale di conformità/certificazione WCAG AA in questa fase (risposta 46).

- Funzione prima della decorazione: ogni elemento a schermo ha uno scopo; niente badge, tagline, numerazioni o titoli ripetitivi meramente decorativi.
- Complessità progressiva, non due prodotti divergenti: default sensati, controlli avanzati a richiesta, preset modificabili.
- Continuità del contesto: un filtro, una selezione, una citazione o un grafico possono attraversare le superfici senza perdita della provenienza.
- Simmetria grafica e metodologica: stessi criteri e scale comparabili per soggetti diversi; posizionamento politico dichiarato nelle pagine editoriali/metodologiche, non incorporato come giudizio automatico nei colori.
- Evidenza prima dell'interpretazione: accesso al dato sottostante, al denominatore e alle definizioni. Nessun numero decorativo o inventato.
- Local-first: workspace privato nel browser; cloud solo per servizi AI; pubblicazione separata e deliberata. La UI non richiede account personale al lettore.
- Controllo dell'utente: configurazioni esplicite, permessi nominati, annullamento delle modifiche, feedback sul lavoro asincrono.
- Il corpus iniziale riguarda Instagram NLP-POL. La copertura e la data dello snapshot sono visibili; non presentare il campione come universo politico italiano.

## 2. Identità e sistema visivo

### 2.1 Palette semantica

Direzione scelta: **Editoriale antagonista**, nero grafite, carta calda, rosso editoriale, grigi neutri. Due temi completi selezionabili; default proposto segue sistema al primo accesso, poi conserva la scelta esplicita. Il rosso segnala selezioni, link editoriali e azioni rilevanti con moderazione; non è sinonimo esclusivo di errore né viene usato come indice ideologico.

Token indicativi (non palette approvata; verificare contrasti effettivi nei prototipi e nei grafici):

| Token | Light | Dark | Utilizzo |
|---|---|---|---|
| background | #F3F0E9 | #171717 | sfondo |
| surface | #FFFDFA | #212121 | pannelli e documenti |
| surface-subtle | #EAE5DC | #292929 | sezioni secondarie |
| surface-raised | #FFFFFF | #303030 | popover, dialoghi |
| foreground | #171717 | #F3F0E9 | testo primario |
| muted-foreground | #5D5B57 | #B9B5AD | testo secondario |
| border | #C9C4BB | #454545 | separatori |
| accent | #B52031 | #F16C77 | focus editoriale/interazione |
| accent-foreground | #FFFFFF | #171717 | testo su accento pieno |
| focus-ring | #285B94 | #9CC4FF | tastiera/focus |
| selection-bg | #F4DFDF | #492C30 | selezione distinta dal filtro |
| info | #225B91 | #8CC4F5 | stato informativo |
| success | #246C4D | #78D5A5 | operazione riuscita, non giudizio politico |
| warning | #875500 | #F4C36D | cautela/limite |
| error | #A52D23 | #FF9386 | errore operativo |

Implementazione UI: variabili CSS per ruolo semantico, integrate con Tailwind e shadcn/ui. Componenti non legati ai valori HEX, temi provati in tutti gli stati. Accento, errore, selezione, focus e significato categoriale hanno icone/etichette distinte, non dipendono solo dal colore.

### 2.2 Colori politici e visualizzazioni quantitative

- Palette categoriale entità: richiamare colori e immaginario comunemente riconoscibili di partiti/coalizioni, con mapping documentabile, stabile per entità e configurabile. Non inferire affiliazione da un colore; conservare riferimento temporale dove l'identità cambia. Colori non costituiscono valutazioni politiche.
- Mantenere distinti colori storici/identitari, colori delle serie dei grafici, accenti editoriali e token di stato. Quando due partiti usano colori simili, differenziare con tonalità, tratteggio, forma/linea, etichetta diretta o legenda; mai affidare l'identificazione esclusivamente all'hue.
- Scale sequenziali per intensità, divergenti per variabili con centro definito, categoriali per gruppi; dominio/centro espliciti. Dato mancante: neutro e distinta indicazione, non zero. Evidenziare selezione senza mutare scala semantica.
- Il catalogo colori politici e palette quantitativa saranno verificati su entità reali e su entrambi i temi; nessuna tabella di colori definitivi è assunta.
- Nelle mappe semantiche la palette può rappresentare cluster, ma cluster non equivale a partito, ideologia o causalità. Grafi e Sankey esplicitano quantità, relazione e direzione.

### 2.3 Tipografia

Confermato: serif per i contenuti testuali/editoriali, sans-serif per strumenti, dashboard e grafici. Proposta iniziale con font open-source da verificare/licenziare e servire localmente: Source Serif 4, Inter; monospace tecnico di sistema per SQL, codice e hash. Fallback robusti Georgia e system-ui. No font display aggressivo d'obbligo.

| Ruolo | Famiglia | Dimensione indicativa | Regole |
|---|---|---|---|
| Titolo approfondimento | serif | 32–48 px | mobile 28–36; non troncare |
| Titolo sezione / scheda | serif | 24–32 px | peso 600–700 |
| Testo editoriale, analisi discorsiva, risposte AI | serif | 17–19 px | interlinea 1.55–1.7, colonna ~65–78 caratteri |
| Testo UI, menu, filtri, input | sans-serif | 13–15 px | etichette leggibili, frasi brevi |
| Titolo grafico, asse, legenda | sans-serif | 12–16 px | densità compatibile, testo non tagliato |
| KPI/numero, tabella | sans-serif | 13–30 px | cifre tabulari, precisione coerente |
| Metadati, evidenza | sans-serif | 12–13 px | mai colore unico per distinguere ruolo |
| Query/codice | monospace | 12–14 px | selezionabile, overflow gestito |

Italiano iniziale. Date, separatori decimali, percentuali e migliaia coerenti con it-IT; formati ISO nei payload. Fuso visualizzato quando rilevante; non inventare data/precisione. Titoli editoriale e nome Osservatorio NLP-POL prima di eventuale marchio: logo definitivo non progettato.

### 2.4 Geometria, spazi e movimento

Sistema proposto di spazi: 4, 8, 12, 16, 24, 32, 48, 64 px. Bordi 1 px, radius 4–8 px per controlli/oggetti, superfici piane con ombre discrete solo per elevazione necessaria. Icone lineari coerenti (Lucide compatibile stack), etichette testuali dove ambigue. Evitare card annidate estese, gradienti gratuiti, pill per ogni elemento, glassmorphism decorativo, troppi divisori.

Transizioni brevi (~120–200 ms proposti) per apertura pannelli, selezioni, hover e riordino; non animare dati attraverso valori fittizi. Modalità riduzione movimento, grafici stabili durante aggiornamenti e assenza di flash di tema.

### 2.5 Densità indipendente dal tema e dal livello di esperienza

| Densità | Uso | Altezza riga indicativa desktop | Spaziatura |
|---|---|---:|---|
| Confortevole | lettura, primo accesso | 40–44 | 12–16 |
| Standard | default analitico | 34–40 | 8–12 |
| Compatta | tabelle e BI | 28–32 | 4–8 |

Non ridurre indiscriminatamente font e target touch su mobile. Densità agisce su righe, gap, toolbar, pannelli e griglie; non sulla precisione o sulla quantità dei dati calcolati. Contenuto editoriale mantiene ritmo leggibile. Preferenze conservate localmente. Temi/densità prioritari; altri override di design opzionali dopo stabilizzazione.

## 3. Application shell e architettura informativa

### 3.1 Superfici e percorsi

Navigazione principale approvata: **Panoramica, Esplora, Confronta, Analizza, Workspace, Approfondimenti, Metodologia**. Entità e Argomenti sono accessibili in Esplora e tramite ricerca/deep link; non obbligatoriamente voci root separate. Tutte le aree possono aprire assistente e anteprime. I percorsi seguenti sono indicativi, da coordinare con route groups Next.js.

| Superficie | Route concettuale | Attività |
|---|---|---|
| Panoramica | / | orientamento temporale, corpus, segnali, editoria, ricerca |
| Esplora | /explore | ricerca unificata, corpus, entità, argomenti, eventi, grafo |
| Schede entità/argomento | /entities/:id, /topics/:id | panoramica, evidenze, tab tematiche, dettaglio |
| Confronta | /compare | seleziona entità e confronta dimensioni omogenee |
| Analizza | /analysis | editor BI, query, dashboard, metodo, drill-down |
| Workspace | /workspace/:localId | progetti e Canvas, documenti, slide, dashboard |
| Approfondimenti | /insights/:slug | lettura, report e presentazioni pubblicati |
| Metodologia | /methodology | fonti, codebook, definizioni, copertura, versioni, limiti |

La vista AI a tutta larghezza è un layout della stessa applicazione, non un silo; condivisione di contesto e artefatti. La shell non richiede account, non contiene un menu profilo decorativo. Impostazioni di tema/densità, permessi AI e layout accessibili tramite azioni con etichette.

### 3.2 Desktop: shell modulare

```text
┌──────────────────────────────────────────────────────────────────┐
│ Osservatorio NLP-POL   Ricerca universale          AI   Layout ⚙ │
├──────┬───────────────────────────────────────────────┬───────────┤
│      │ Tab interne (opzionali) / percorso contestuale │ Pannello │
│ Nav  ├───────────────────────────────────────────────┤ AI /     │
│      │ Contesto: snapshot, periodo, entità, filtri   │ anteprima│
│      ├───────────────────────────────────────────────┤ / metodo │
│      │                                               │           │
│      │ Centro: esplorazione, chart, scheda, Canvas     │           │
│      │                                               │           │
│      │                                               │           │
└──────┴───────────────────────────────────────────────┴───────────┘
```

- Sidebar comprimibile, mostra icone e label estese, tooltips in stato compatto; ritorno a posizione di navigazione. Non occupare spazio centrale in modo permanente.
- Topbar: identità link home, ricerca universale, controllo contesto, azioni realmente disponibili; nessuna barra di KPI persistente.
- Pannelli contestuali: anteprima, AI, metodo, proprietà/inspector; ridimensionabili, minimizzabili, richiudibili. Docking/spostamento lato preferito quando sostenibile, non finestra infinita obbligatoria. Mantenere scroll, selezione e input alla riapertura. Confini di layout e min-width per ciascun pannello.
- Pannello di anteprima non cambia route di default. Può trasformarsi in scheda piena o separata; back ritorna alla lista/esatto contesto.
- Tab interne, se fattibili: opzionali, lazy, route+contesto+scroll per tab; chiusura/riordino e indicatore non salvato, nessun job duplicato. Browser back/forward rimangono sensati; riaprire ultima sessione solo su scelta locale. Non usare duplicazioni invisibili di store/query.
- Contenuto editoriale: modalità immersiva riduce sidebar e pannelli, lasciando ricerca, ritorno ed evidenze accessibili; rientra nell'analisi senza perdita contesto.
- Layout adattivo iniziale da testare: desktop ampio ≥1440, desktop 1024–1439, tablet 768–1023, mobile <768 px; nessun breakpoint semantico nei dati. Quando non c'è spazio per due pannelli, alternare un drawer e l'area centrale.

### 3.3 Preset di workspace

| Preset | Centro | Pannello principale | Default |
|---|---|---|---|
| Esplorazione | risultati, faccette, schede | anteprima | standard, ricerca/filtri |
| Analisi | dashboard/BI e tabelle | proprietà o metodo | standard/compatta |
| Ricerca AI | conversazione con artefatti e piano | evidence/tool inspector | standard |
| Editoria | Canvas/documento, anteprima | oggetti/layout | confortevole |

Preset non sono ruoli o autorizzazioni; commutarli non altera dati, query o progetto. Salvabili localmente e riutilizzabili in nuove sessioni (fase evolutiva); tema/densità persistenti sin dall'inizio. Nessun obbligo di dock completo per validare i flussi MVP.

## 4. Ingresso, livelli e navigazione progressiva

Home: apertura analitico-editoriale, con approfondimenti mirati in evidenza secondo priorità Product, ricerca unificata, vista generale della copertura e segnali di indagine. Evitare una pagina sovraccarica che mostra tutte le statistiche disponibili. Ogni blocco di panoramica è drillable verso vista più dettagliata.

1. Prima vista: ricerca/domanda AI, periodo e snapshot del corpus, una selezione editoriale, principali accessi.
2. Sintesi: quantità effettive di post/entità, copertura temporale, tema emergente e trend principali (se calcolati); distinguere totale corpus e popolazione filtrata.
3. Approfondimento: parti politiche, confronto guidato, anomalie con baselines e link metodologia, domande investigative suggerite; lazy load.
4. Livello specifico: selezione porta a scheda/grafico/insieme di evidenze, conservazione del contesto se attiva.
5. Onboarding facoltativo, saltabile e riattivabile: cercare, selezionare un'evidenza, interrogare AI, salvare un oggetto. Niente registrazione obbligatoria, niente tracking delle preferenze politiche.

Modalità semplice/avanzata combinata con progressive disclosure: in default query e metriche usano preset dichiarati. Opzioni più profonde in drawer: definizioni/versioni, unità, denominatore, pesatura, soglie, missing e statistiche. Avanzato non rende l'applicazione un'altra esperienza e non cambia i risultati senza azione esplicita. Il controllo densità è indipendente.

## 5. Contesto, ricerche, filtri e anteprima

### 5.1 Ricerca universale

Un singolo entry point accetta testo, nomi, ricerca di entità, query semantiche, full-text, ibrida, linguaggio naturale e sintassi avanzata. Mostra modalità corrente (automatica, testuale, semantica, ibrida, entità, AI, avanzata); suggerimenti tipizzati con anteprima e possibilità di passare manualmente a un altro metodo. Se query ambigua, proporre disambiguazione utile (persona vs partito, data, ricerca vs azione analitica).

Risultati in schede/liste, tabella, timeline, mappa semantica, grafo e modalità multidimensionale in base alla compatibilità. Cambiare rappresentazione non ridefinisce la popolazione. Risultati semantici indicano ranking, metodo, top-k/limiti; non equivalgono a conteggio complessivo. Evidenziazioni nel testo ancorate a span verificati. Faccette mostrano disponibilità e scope. Distinguere zero risultati da errore, indicizzazione incompleta, nessuna copertura o soglia di privacy. Nessuna ricerca identificante di commentatori ordinari.

### 5.2 Stato dei filtri

- Contesto attivo: snapshot, data, popolazione, entità, definizioni/versione, eventuale fonte, unità di analisi. Header scorrevole ma facilmente accessibile; chip removibili, riepilogo, reset, undo. Se i filtri sono troppi raggruppare graficamente ma indicare quanti e in quali gruppi.
- Toggle persistenza del contesto tra superfici. Proposto default attivo per sessione investigativa, fuori da essa non applicare filtri globali ai contenuti editoriali congelati. Quando disattivato, la nuova superficie usa default espliciti; quelle già aperte conservano lo stato locale.
- Builder filtri con AND/OR/NOT annidati, gruppi nominati, intervalli, esistenza/assenza e valori tipizzati. Salva/rinomina/duplica/riapplica gruppo; distinguere preset dinamico da collezione congelata. Non tradurre semplicemente filtri in SQL libero lato browser.
- Ambito globale dashboard, ambito gruppo sincronizzato, sotto-filtro widget. Composizione proposta: global AND group AND widget, ciascuno con AST proprio; un gruppo può avere regole esplicite di mapping tra dimensioni. Se filtro non applicabile, segnalarlo e non fingere sincronizzazione.
- Selezione temporanea ≠ filtro persistente ≠ highlight ≠ navigazione. Stato e icona distinti. Filtro ricalcola popolazione e denominatore; highlight non lo modifica.
- URL condivisibili per analisi pubbliche consentite: identificatori, filtri e snapshot validati o riferimento a configurazione salvata; niente note private, credenziali, query sensibili o contenuti del progetto in URL. Progetti locali condivisi via export esplicito, non link che promette sincronizzazione.
- UI di loading preserva configurazione, blocca eventi su risultati stale, mostra annullamento per job pesanti. Risposte legate a spec hash/revisione, non applicare risultati vecchi al contesto nuovo.

### 5.3 Anteprima e azioni contestuali

Click/tap su politico, partito, post, argomento, cluster, nodo, barra o cella apre pannello di anteprima (con highlight, se utile), non filtro implicito o navigazione irreversibile. Menu: apri scheda completa, aggiungi al confronto, filtra per selezione, ispeziona dato, cerca correlati, interroga AI, aggiungi a Workspace. Visualizzazioni configurabili possono attivare modalità filtro diretto o drill-down, con affordance visibile. Azioni disabilitate spiegano perché; preview mostra attributi specifici di tipo e fonte. Selezione multipla, drag/brush, tastiera e touch seguono lo stesso contratto.

## 6. Dashboard, ChartSpec e grammatica di interazione

### 6.1 Catalogo visuale

Tutti i tipi richiesti sono previsti nel sistema evolutivo, non necessariamente tutti nella prima slice tecnica. Un contratto neutro ChartSpec e adapter per ECharts, D3 e Sigma.js, secondo Architecture; nessuna libreria forza tutte le visualizzazioni. Risultati deterministici dal backend Python, non numeri inventati dall'AI o ricalcoli arbitrari dei renderer.

| Famiglia | Tipi | Interazioni/semantica |
|---|---|---|
| confronto | barre, grouped/stacked, dot plot, small multiples | confronto con scala comparabile, select categoria |
| tempo | linea, area, timeline, streamgraph | brush intervallo, granularità, missing/gap |
| distribuzione | istogrammi, boxplot, violin, densità | brush range, quantili, n e bandwidth/bin |
| multidimensionale | scatter, matrice, heatmap, pivot | selezione celle/regioni, legende, drill |
| semantica | UMAP/proiezioni, cluster, dendrogrammi | selezione cluster/punti, n, seed/metodo; non ideologia |
| relazioni | grafi, network community, percorsi | selezione nodo/arco, espansione controllata, tipo/direzione |
| composizione/flussi | treemap, Sankey, alluvionali, sunburst | gruppi e livelli, quantità/link, no causalità implicita |
| geografica | choropleth/punti | solo coordinate/territori supportati da fonti; denominatori |
| testuale | concordanze, span, frequenze, tabelle | selezione evidenze, ispezione riga, termini in contesto |
| KPI | indicatore, delta, confronto benchmark | riferimento, periodo, unità e n, no numero isolato |

Non usare doppio asse ambiguo di default; scale e tagli assi visibili, barre con origine coerente, legenda accessibile. Pie/donut soltanto se composizione mutuamente esclusiva e comprensibile; evitare quote di categorie sovrapposte come partizione. Riduzione campioni e filtri per grafi pesanti espliciti. Fallback tabella e disponibili dati esportabili secondo policy.

### 6.2 Anatomia del widget

1. Titolo informativo generato o modificato (metrica, unità, ambito temporale quando serve).
2. Contesto minimo che serve a interpretarlo: n/denominatore, periodo, popolazione, se live/frozen, warning materiale.
3. Area grafico/risultato con selezione e tooltip.
4. Toolbar coerente: modifica grafico, metrica/dimensioni, metodo, filtri, dati sottostanti, fullscreen, interroga AI, salva nel Canvas/esporta.
5. Pannello metodologico espandibile (confermato): snapshot, query/AnalysisSpec, versione definizione e annotazione, unità, numeratore/denominatore, copertura/missing, possibili errori, incertezza e soglie, fonti, riproducibilità.
6. Claim o caption facoltativa, separata dai dati e marcata come interpretazione se appropriato.

Non nascondere nel pannello un limite che invalida il messaggio del grafico (copertura insufficiente, classificazione sperimentale, sample top-k, suppression, CI ampia): breve avviso direttamente accanto al risultato, dettaglio approfondibile. Incertezza disponibile anche nelle visualizzazioni che la rappresentano (intervalli, bande, n).

### 6.3 Dashboard builder e cross-filter

Origini: ufficiale, da template, utente, AI. Layout grid con drag/resize, duplicazione, ordine e salvataggio; editing mode distinto dalla fruizione. Builder: selezione dimensioni e metriche da catalogo, drag-and-drop group/serie/assi, aggregazioni e ordinamento, denominatore e filtri; alternativa con campi accessibili; suggerimento chart compatibile, edit ChartSpec. Query e metodo condivisi, non dipendenti dal renderer.

Event contract concettuale (da allineare a schema Architecture): chart_id, result/spec version, semantic object_id oppure dimensione e valore, action preview/highlight/filter/drill, scope, origin event_id. Event bus/store centralizzato, mapping tra widget esplicito, deduplica e nessuna cascata ricorsiva. Validare dimensione/valori, snapshot e policy. Highlight aggiorna solo stato visuale; filter genera spec nuova. Se un link configurato è incompatibile, avviso e nessun ricalcolo ambiguo. Permettere gruppi sincronizzati e collegamenti espliciti, filtri globali e widget subfilter. Compatibilità/propagazione visibili con inspector; undo/reset.

Widget live: query referenziata, aggiornabile; frozen: risultato pin, non mutato da filtri; trasformazione live→snapshot esplicita. Una dashboard mista distingue gli ambiti. Export conserva spec e/o risultato secondo scelta.

## 7. Entità, confronto e testo investigativo

Scheda combinata (D): header con identità, attributi documentati, appartenenze temporali, periodo/snapshot, azioni compara/AI/salva; panoramica modulare e tab semanticamente pertinenti. Politici: biografia e affiliazioni storiche; cronologia dichiarazioni; agenda; posizioni per proposizione; retorica/framing/stance; linguaggio discriminatorio; evoluzione e contraddizioni documentate; confronto con partito; reazioni aggregate; mappa semantica; AI contestuale. Partiti/coalizioni/eventi/argomenti adattati alla granularità, niente tab vuota per imitare profilo politico.

Compare tray persistente, rimuovi/ordina entità, mostra contesto comune e differenze di copertura, griglia allineata/small multiples, matrice di stance/proposizioni, timeline e evidenze. Non confrontare metriche con unità/periodi/denominatori non comparabili senza avviso e scelta esplicita. Attribuzioni storiche e partito alla data dichiarazione. Nessuna classifica morale automatica: indici compositi espliciti e pesi ispezionabili.

Viewer post/dichiarazioni: testo originale verificato, autore/data/fonte/snapshot, contesto, distinzione tra citazione originale e commento o annotazione. Layer evidenziabili per topic, span semantici, proposizioni, frame, stance, retorica e classificazioni; selezione singole porzioni testuali con offset/hash/source revision, copia citazione con fonte, crea nota/oggetto, cerca simili, contestualizza AI e apre annotazione/metodo. Overlap di layer gestito con underline, pattern e inspector, non arcobaleno illeggibile. Spiegazione classificazione e validazione/versione modello accessibili; contenuto discriminatorio riportato come evidenza e non endorsement editoriale. Commenti ordinari soltanto in forme ammesse dalla policy (aggregate/de-identificate), nessun profilo degli interlocutori.

Definizioni semantiche: editor di nome, tipo, descrizione operativa, criteri, esempi positivi/negativi, target, unità, output, prompt/modello, stato/versione, relazioni. Apri test su campione, confronto run, modifica come nuova versione, salva, trigger job; vecchi risultati non sovrascritti. Definizioni preset e dinamiche indistinguibili come capacità, distinguibili come provenienza e validazione. Non offrire slider ideologico senza proposizioni/criteri documentati.

## 8. AI come superficie trasversale

### 8.1 Tre modalità, un contract

- Copilot laterale: conserva area analitica e conversazione, minimizzabile e allargabile.
- Conversazione generativa: vista centrale per risultati multimediali, tabelle, grafici, riferimenti, dashboard e oggetti.
- Assistente contestuale: azione su filtro, chart, oggetto Canvas, selezione di testo, entità, gruppo; apre input e attach del riferimento.

Un thread può attraversare i tre layout senza duplicare conversazione o artefatti. Selezione modalità Rapido/Analisi/Deep Research/Discovery e preset specialistici dal registry (non diversi standard probatori). Input riferimenti tramite selezione e chip (@ concettuale), allega/rimuovi oggetto, grafico, query, definizione, porzione testo, filtro, entità, snapshot. AI può ispezionare e navigare il contesto autorizzato mediante tool, non leggere indiscriminatamente dati locali. Prima di invio/azioni, mostra scope del contesto e fonte mode (corpus, web, ibrida), possibilità di rimuovere allegati; minimizzare dati trasmessi al provider.

### 8.2 Autonomia e permessi

Risposta 34 recepita: **Manual permission** e **Allow all** per operazioni consentite. Proposta operativa in coerenza con Product/Architecture: autorizzazione esplicita per sessione/progetto/task e per classi di tool, revocabile, default Manual per modifiche e job non banali; letture già autorizzate possono procedere entro budget.

| Classe | Manual permission | Allow all (scope limitato) |
|---|---|---|
| Lettura/ricerca autorizzata | esegue entro contesto approvato | esegue entro contesto approvato |
| Filtri, grafici, navigazione | anteprima diff e conferma quando modifica stato | esegue, mostra azione/undo |
| Canvas/definizioni/dashboard | proposta strutturata con diff | modifiche versionate reversibili entro progetto |
| Annotazioni batch / deep research | costo indicativo, conferma piano/job se supera soglie | entro tetti e fonti approvati, stop/cancel |
| Azione distruttiva, pubblicazione, invio non autorizzato, budget fuori soglia | conferma separata o blocco | conferma separata o blocco |

Allow all non è superuser mode, non autorizza accesso a credenziali, esecuzione non isolata, fonti private, superamento budget, pubblicazione automatica o trasferimento dell'intero progetto. Preview, diff, expected revision, transazioni atomiche, undo e storico per azioni sullo stato. Stale revision richiede review; non sovrascrivere modifiche utente. Runner del codice Python resta vincolato ai gate Architecture.

### 8.3 Deep Research

Pannello di indagine con domanda, piano, fonti/ambito, stato e cronologia operativa. Eventi reali (non chain-of-thought privata): azioni in corso, strumento, query ispezionabile quando permessa, result artifact/numero record, fonte, warning, risultati intermedi rilevanti e controevidenze. Distinguere piano proposto vs operazioni realmente eseguite. Mostrare step completati, parziale/fallito/annullato/attesa, budget e ripresa possibile. Nessuna falsa percentuale di progresso se totale sconosciuto. L'utente può interrompere, scegliere/restringere strumenti/fonti e modificare piano quando il runner lo supporta; job già terminati non riscritti retroattivamente.

Output con testo, grafici interattivi, citazioni navigabili, tabelle, conflitti, limiti, azioni salva/riapri nell'analisi. Se fonti esterne, distinguerle dal corpus e non incorporarle automaticamente nelle statistiche. Risultati AI generati come artefatti tipizzati validati, mai esecuzione di JS/HTML arbitrario. Una risposta dinamica non diventa evidenza solo perché resa visivamente convincente.

### 8.4 Grammatica epistemica

| Tipo | Trattamento UI |
|---|---|
| Evidenza del corpus | etichetta NLP-POL, link record/span, data e snapshot |
| Evidenza web | etichetta Fonte esterna, URL/data/tipo, estratto e contesto |
| Risultato quantitativo | metrica, n, denominatore e metodo/riferimento query |
| Annotazione automatica | etichetta Modello/validazione/versione, incertezza |
| Interpretazione/Ipotesi | indicare esplicitamente, evidenze e controevidenze |
| Commento editoriale | identificare autore/redazione o community, distinto da risultato |
| Simulazione politica (fuori MVP) | indicazione permanente di simulazione, non citazione autentica, espone riscontri e discrepanze |

Rendere distinguibili con label, icone, bordi e layout (non solo colori); evitare falsa equivalenza grafica tra citazione e simulazione. Motivi di assenza/inconclusione chiaramente visibili. Una simulazione non deve apparire come dichiarazione reale o prova degli ideali privati di una persona.

## 9. Canvas-first e workspace investigativo

### 9.1 Modello di esperienza

Canvas infinito come superficie principale di composizione. Documento, dashboard e presentazione sono viste/organizzazioni degli stessi oggetti, non copie indipendenti. React Flow come baseline per canvas (non per grandi grafi analitici). Canvas è distinto da un GraphSpec analitico: le relazioni create dall'utente sono esplicite e semantiche; una linea non implica causa.

```text
┌────────────────────────────────────────────────────────────────┐
│ Progetto / Inchiesta        Canvas | Documento | Slide | Dash  │
├─────────────┬──────────────────────────────────────┬───────────┤
│ Oggetti     │              [Ipotesi]               │ Inspector │
│ Fonti       │                │ supporta           │           │
│ Analisi     │      [Fonte]───┼────[Grafico]        │ proprietà │
│ Definizioni │                │ contraddice        │ metodo    │
│ Sezioni     │             [Post]──[Nota]           │ link      │
│             │      [Gruppo / sezione dossier]     │ AI        │
├─────────────┴──────────────────────────────────────┴───────────┤
│ Zoom / minmap / modalità select-pan / stato salvataggio        │
└────────────────────────────────────────────────────────────────┘
```

Comandi: selezione semplice/multipla, pan/zoom, fit view, drag/resize, undo/redo, allinea/distribuisci, copia/incolla, gruppi, link semantici, note, annotazioni ed evidenziazioni, livelli, sottocanvas, cronologia, azioni AI organizzative. Toolbar contestuale non prolifera per ogni oggetto. Navigazione tramite ricerca oggetti/outline e collegamenti. Layout complesso, nesting/livelli e auto-organizzazione AI possono essere estesi progressivamente.

Oggetti: testo, ipotesi, post, span/citazione, fonte esterna, entità, collezione, definizione, analisi, tabella, grafico, dashboard, grafo, segnale/anomalia, immagine/asset, conversazione o risultato AI, sezione, documento, frame slide. Ogni oggetto ha identità, tipo, contenuto/riferimento, revisioni, provenance e layout separato. Legami tipizzati supporta/contesta/deriva/contraddice/associato e custom. Le proprietà distinguono oggetto e vista.

### 9.2 Conservazione della provenienza e persistenza

Progetto locale via IndexedDB/Dexie, stato salvato/errore/dirty, recupero e gestione quota del browser, export/import JSON versionato. Browser privato/clear storage può cancellare dati: spiegare rischio e offrire download backup. Nessuna promessa di cross-device/realtime. AI modifica mediante operazioni validate nel browser e storico locale, non mutazione arbitraria del server.

Per grafico/analisi/post, conservare quando disponibile ID record, snapshot, result/AnalysisSpec/GraphSpec/ChartSpec, fonte, definizione versionata, filtri, citazioni. Oggetti live marcati e aggiornabili; congelabili a risultato pin. Modifica della definizione produce nuovo risultato e nuovo riferimento, non aggiorna automaticamente un dossier pubblicato. Oggetti con fonte non più disponibile marcati e non inventati. Un export può incorporare risultati essenziali o riferimenti secondo formato/access policy.

### 9.3 Viste e trasformazione

- Documento: ordine a blocchi, sezioni, testo serif e chart live/frozen, citazioni, note metodologiche. Riordino cambia layout/ordine, non dati fonte.
- Presentazione: sequenza di frame/slide, aspect ratio proposto 16:9, note e reimpaginazione; present mode senza chrome, non promessa di esportazione PPTX.
- Dashboard: griglia, filtri global/group/local, widget e inspector, modalità view/edit.
- Selezione Canvas → crea documento/slide/dashboard/dossier con stessi object refs, preview, proposta AI modificabile. L'AI non perde le evidenze e non pubblica senza conferma.

## 10. Esperienza editoriale e pubblicazione

Tre template selezionabili: **articolo investigativo**, **scrollytelling interattivo**, **report scientifico**. Presentazioni/dossier come ulteriori formati di fruizione degli stessi oggetti, come Product. Layout editoriali più marcati (serif, gerarchia e rosso disciplinato), chrome ridotto, leggibilità prioritaria. Niente decorazioni antagoniste che alterano il significato dei dati.

- Articolo: titolo, autore/canale, data/versione, apertura, sezioni, evidenze, grafici/citazioni, metodo e limiti. Immagini solo pertinenti, con provenienza e indicazione illustrativa se non evidenza.
- Scrollytelling: grafico e narrazione progressiva, timeline, confronto delle dichiarazioni, step espliciti e skip; fallback statico e riduzione movimento. Animazioni narrative solo quando significative; fase evolutiva.
- Report: abstract/sintesi, domande, metodo, risultati, tabelle/grafici, limiti e appendici; link a fonti e analisi. Citazioni ancorate e riferimenti navigabili.
- Per ogni grafico pubblicato, link «Esplora questa analisi»: apre copia di lavoro/popolazione pin con configurazione originale, non muta pubblicazione. Esplorazione diretta in articolo dove possibile e con avviso se stato derivato. Stesso ChartSpec/renderer, layout di lettura.
- Pipeline di pubblicazione: seleziona oggetti, freeze, controlla fonti/metodo/privacy, anteprima desktop/mobile, conferma, salva immutabile/versionato e ritorna link. Officiale vs community etichettati; bozza privata non pubblica. Moderazione e correzione secondo Product/Architecture prima del lancio, non definite nuove regole operative.
- Export HTML navigabile, Markdown, JSON, Parquet per dati pertinenti; selezione di cosa includere, anteprima e feedback. Non allegare segreti o dati vietati, no codice remoto arbitrario. Il progetto non richiede account al lettore; perdita del token di gestione locale è eventualità documentata, procedura futura da concordare.

## 11. Mobile, accessibilità pratica e comandi

Desktop-first per editor BI, Canvas completo e composizione slide. Mobile prioritario: lettura, ricerca/esplorazione e chat AI come nello scope Product. UI a una colonna, header compatto, pannelli a drawer/bottom sheet, grafici adattivi/scroll orizzontale controllato quando necessario, tabella alternativa e tooltip su tap. Preferenze tema/feed coerenti. Filtri globali e chip accessibili; selezione multipla e menu senza hover obbligatorio. Tocca elemento → preview + azioni. AI come pannello a tutto schermo o bottom sheet, ritorno al contesto, input non copre gli output. Lettura dei progetti e delle dashboard, editing mobile semplificato quando utile; niente parità completa al lancio.

Accessibilità: nessun requisito di certificazione WCAG 2.2 AA dichiarato in questa fase, ma mantenere principi pratici di fruizione: contrasto, focus visibile, etichette, navigazione e operazioni essenziali senza mouse, feedback non solo cromatico, alternativa testuale/tabellare, riduzione movimento, target touch adeguati. Non dichiarare compliance non misurata.

Ergonomia desktop (proposta di mapping da testare; evitare conflitti browser/OS e non intercettare scorciatoie nei campi di testo):
- Ctrl+K per ricerca/command palette; ricerca di azioni ed entità nello stesso shell.
- Escape chiude overlay/annulla selezione contestuale progressivamente; non cancella oggetti.
- Tab/Shift+Tab focus nativo, Invio apre/attiva, Space e shortcut pan Canvas solo in modalità appropriata.
- Ctrl+Z/Ctrl+Shift+Z undo/redo nello scope attivo, Ctrl+C/V oggetti senza contenuti vietati.
- Menu contestuale via click destro, “altre azioni” e tastiera/touch equivalente.
- Selezione multipla, fullscreen, back/forward, ripristino sessione locale opzionale.
- Comandi esposti e documentabili; no shortcut nascosta indispensabile.

## 12. Component library e stati

shadcn/ui + Tailwind per primitive e accessibility behaviour; componenti custom di dominio con contract tipizzati. Nessuna dipendenza di dominio da una singola chart library. Story/prototype fixture sintetiche esplicitamente contrassegnate (non numeri politici reali).

| Livello | Componenti |
|---|---|
| Primitive | button, input, select, checkbox, slider, tabs, tooltip, dialog, popover, menu, drawer, split pane |
| Shell | AppShell, NavRail, SearchCommand, WorkspaceTabs, ContextBar, PanelDock, LayoutPreset |
| Contesto/ricerca | SearchMode, FilterChip, FilterBuilder, GroupScope, SelectionTray, EntityPicker, ResultList/Table, PreviewPanel |
| Evidenze | SourceRef, CorpusBadge, EvidenceSpan, AnnotationLayer, ValidationStatus, ClaimCard, MethodPanel, VersionPicker |
| Analitica | ChartFrame, ChartToolbar, ChartAdapter, FilterLinkInspector, AnalysisBuilder, MetricPicker, DashboardGrid, DataTable, CoverageWarning |
| AI | CopilotPanel, ConversationView, ContextAttachment, ToolEvent, ResearchPlan, PermissionPrompt, ActionDiff, EvidenceResult |
| Workspace | CanvasObject, ObjectInspector, Group, LinkEditor, ObjectTray, DocumentView, SlideFrame, DashboardView, UndoHistory |
| Editoria | ArticleLayout, ReportLayout, ScrollyStep, ChartEmbed, CitationPopover, PublishPreview, ExportDialog |

Stati da progettare per ciascun componente: default, hover, focus, selected, editing, disabled motivato, busy, skeleton, empty, errore recuperabile, errore persistente, dati parziali, stale, unavailable, frozen, experimental. Distinguere “0”, “non disponibile”, “non ancora calcolato”, “nessun risultato”, “soppresso per policy”. Ripresa e retry azionabili senza perdita dei filtri. Job status da eventi SSE veri; skeleton con layout prevedibile, non numeri fittizi. Persistenza e toast sintetici, errori inline presso il controllo. Conferma distruttiva solo dove serve; navigazione e highlight sono reversibili. Pannelli AI non devono coprire conferme operatori.

## 13. Contratti di stato e implementazione frontend

Riferimento Architecture: Next.js+React/TS, Zustand stato UI/progetto, TanStack Query server state, Dexie/IndexedDB, ECharts/D3/Sigma adapters, React Flow Canvas. FastAPI è autorità per risultato analitico e tool, browser per interazione/layout e progetto locale. Niente metrica duplicata nel frontend.

| Stato | Persistenza/autorità |
|---|---|
| tema, densità, layout preferito/preset | locale browser, versionabile |
| navigazione/tab, pannelli, selezioni | locale/session; optional resume; no analytics tracking |
| FilterSpec, global/group/widget, AnalysisSpec | validati server; local state e riferimenti/snapshot |
| risultati analitici, run, snapshot, definizioni | API, versioni/refs; query cache keyed by spec |
| ChartSpec/GraphSpec e mapping interazioni | comuni tipizzati, rendering adapter |
| progetto, oggetti, layout, undo | IndexedDB, local transactions/revision; JSON export |
| chat/job e context refs | sessione autorizzata e policy retention; salvataggio nel progetto deliberato |
| permission scope/budget | policy server prevale, UI mostra stato; segreti server-only |
| pubblicazione | artefatto server separato, pin di revisione/risultati |

Stati separati per selezione, filtro, preview, focus, highlight e tool actions; non sovraccaricare un selectedId globale. Scene di prototipo testano apertura contemporanea di chart, anteprima, AI e inspector. Performance: virtualizzazione dove dataset serve, paginazione, query cancellabili/debounce, loading per widget, lazy chart/editor, mount SSR solo idoneo. Non allargare scope in base alla semplice disponibilità della libreria.

## 14. Sequenza di progettazione e criteri di verifica

Questa sequenza è proposta di realizzazione UI da sincronizzare con Roadmap Product M0–M3 e futuro Implementation Plan; non elimina priorità MVP.

| Slice | Deliverable UX | Verifica |
|---|---|---|
| UX-0 | token, tipografia, tema/densità, shell e fixture; wireframe di home/esplora/chart/evidenza/AI/Canvas | desktop/mobile, contrasto pragmatico, nessun dato inventato |
| UX-1 | esplora, ricerca unificata, entità/anteprima, filtri, dashboard comparative, metodo, chat integrata | flussi di ricerca e confronto end-to-end con API reali |
| UX-2 | BI builder e chart adapters, AI chart generation, workspace local, Canvas+oggetti, Deep Research, definizioni | oggetti rif. verificabili, azioni permessi/undo, sincronizzazione gruppi |
| UX-3 | editorial views/export/publish, framing/stance/analisi discriminazione, anomalie, grafi e approfondimenti coerenti nello scope MVP | provenienza, snapshot immutabili, mobile lettura, gating pubblico |
| Evolutivo | tab interne complete, docking avanzato, livelli/sottocanvas, preset complessi, scrollytelling ricco, catalogo chart ampliato, simulazione separata | valutazione utilità e benchmark; non trattare opzionali come completati se assenti |

Criteri di accettazione concreti:
1. Tema chiaro/scuro e densità si cambiano senza perdere filtri, scroll, progetto o metrica; controlli coerenti tra superfici.
2. Ricerca universale torna risultati appropriati a modalità, con fonte e contesto; aprire preview non modifica inavvertitamente denominatore.
3. Due grafici sincronizzati e una tabella mostrano coerenza col risultato/backend; sotto-filtro impatta solo scope, highlight non cambia conteggi, gruppi non compatibili segnalati.
4. Utente può passare da post → selezione span → evidenza → AI → Canvas senza copiare manualmente fonte; lo span riapre revisione verificata.
5. Compare mantiene periodo/unità comparabile o espone differenze.
6. Output AI con grafico rimanda a dati e query; eventi e stato job reali; permesso manuale e Allow all rispettano limiti; azioni annullabili e stale revision gestita.
7. Un progetto locale si salva, si riapre dopo reload e può essere esportato/reimportato; perdita storage illustrata; oggetti documentali e grafici mantengono refs.
8. Articolo/report congelato riproduce risultati pin; “esplora” apre derivato, non muta l'originale; versioni e official/community distinguibili.
9. Mobile: home, lettura, ricerca/filtri, preview, grafico/tabella, fonti e chat navigabili senza chrome sovrapposto o azioni indispensabili solo hover.
10. Stati zero/unknown/error/no coverage/suppression distinguibili. Label di provenienza, annotazione, interpretazione e simulazione non ambigui.
11. Nessun account obbligatorio per visitatore; nessun tracking politico; nessun segreto o raw non consentito in export/context.
12. Test usabilità con compiti: generalista trova argomento e legge evidenze; giornalista confronta e crea inchiesta; ricercatore verifica definizione/denominatore e riproduce risultato. Misurare errori e difficoltà prima di fissare soglie.

## 15. Decision register delle 50 risposte

| # | Decisione consolidata | Sezione |
|---:|---|---|
| 1 | scientifica + investigativa + intelligence, accenti antagonisti editoriali | 1 |
| 2 | politica nei contenuti, UI prima funzionale | 1–2 |
| 3 | radicalità, precisione, accessibilità, indipendenza, complessità, urgenza | 1 |
| 4 | densità selezionabili | 2 |
| 5 | nessun riferimento esterno indicato; direzione originale | 2 |
| 6 | palette Editoriale antagonista | 2 |
| 7 | light/dark selezionabili | 2 |
| 8 | serif per contenuti, sans per grafici/dashboard/UI | 2 |
| 9 | elegante, pulito, iconografia lineare | 2 |
| 10 | colori evocativi dell'identità politica | 2 |
| 11 | shell workspace modulare | 3 |
| 12 | navigazione proposta approvata | 3 |
| 13 | tab interne se fattibili | 3 |
| 14 | pannelli configurabili, sicuramente minimizzabili | 3 |
| 15 | preset per esplorazione, analisi, AI, editoria | 3 |
| 16 | homepage ibrida | 4 |
| 17 | panoramica → dettaglio progressivo, tutte le categorie pertinenti | 4 |
| 18 | onboarding facoltativo se possibile | 4 |
| 19 | tutte le rappresentazioni di esplorazione | 5 |
| 20 | barra unica multimodale | 5 |
| 21 | tutti filtri, raggruppabili/salvabili/riutilizzabili | 5 |
| 22 | persistenza contesto attivabile/disattivabile | 5 |
| 23 | anteprima e azioni contestuali | 5 |
| 24 | tutte famiglie chart, evolutive | 6 |
| 25 | menu chart comune | 6 |
| 26 | globale + sottofiltri, gruppi e link espliciti | 5–6 |
| 27 | editor visuale BI | 6 |
| 28 | pannello metodo espandibile | 6 |
| 29 | scheda combinata | 7 |
| 30 | confronto persistente | 7 |
| 31 | evidenze interattive fino a span di testo | 7 |
| 32 | tre modalità AI | 8 |
| 33 | AI conosce/ispeziona contesto autorizzato e riferimenti utente | 8 |
| 34 | Manual permission/Allow all entro scope e gate | 8 |
| 35 | piano, timeline, azione corrente, strumenti/query, intermedi rilevanti | 8 |
| 36 | distinzione epistemica via UI | 8 |
| 37 | Canvas infinito, viste documento/slide/dashboard | 9 |
| 38 | tutte le interazioni Canvas | 9 |
| 39 | conservare collegamento dati/query/metodo dove fattibile | 9 |
| 40 | trasformazione selezioni in artefatti pubblicabili | 9–10 |
| 41 | tre template editoriali | 10 |
| 42 | grafico editoriale esplorabile | 10 |
| 43 | narrazione interattiva avanzata se possibile | 10 |
| 44 | mobile combina lettura, esplora, conversazione | 11 |
| 45 | tutte ergonomie elencate, dove possibili | 11 |
| 46 | niente requisito formale WCAG AA, fruibilità di base mantenuta | 11 |
| 47 | livelli/preset/progressive disclosure combinati | 4 |
| 48 | temi/densità prioritari, altro opzionale | 2–3 |
| 49 | preset configurazioni salvabili se fattibile | 3–5 |
| 50 | potenza analitica, libertà investigativa, qualità narrativa prioritarie | 1 |

## 16. Decisioni delegate e punti di validazione

La palette esatta, font candidati, scale tipografiche, spacings, breakpoints, mappatura delle scorciatoie, default di densità/persistenza e comportamento dei singoli componenti sono proposte operative e non scelte grafiche già validate dall'utente. Il Design System deve essere verificato mediante prototipo con dati effettivi, tema chiaro/scuro e vari livelli di densità. Non sono stati prodotti mockup visuali o implementati componenti in questa fase. Nessuna modifica ai quattro documenti precedenti.

Da verificare prima del lock UI: compatibilità con librerie selezionate, resa dei font e colori, casi di temi politici con colori simili, layout 3 pannelli su display reali, performance su dataset grandi e Canvas, touch/keyboard essenziali, stato del browser dopo reload, budget/permessi e navigazione AI, qualità pubblicazione su mobile. Da precisare nel piano: milestone e task, acceptance test eseguibili, prototipo, organizzazione del monorepo e istruzioni coding agent. Richiedere approvazione prima di esposizione pubblica, costi esterni, pubblicazione e qualsiasi cambio rilevante di requisiti.

**Esito:** quinta baseline di progettazione v1.0. Il documento definisce la grammatica visiva e di interazione necessaria per implementare un ambiente investigativo coerente, non cinque prodotti separati.
