# Osservatorio NLP-POL — Implementation Plan

**Versione:** 1.0 · baseline consolidata dopo 55 risposte di Implementation Discovery  
**Data:** 25 dicembre 2026  
**Ambito:** sviluppo locale, Python server-side, VS Code con GitHub Copilot.  
**Riferimenti:** [PRODUCT.md](PRODUCT.md) · [METHODOLOGY.md](METHODOLOGY.md) · [DATA_MODEL.md](DATA_MODEL.md) · [ARCHITECTURE.md](ARCHITECTURE.md) · [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md), tutti v1.0.  
**Stato:** piano orientativo; non è stato avviato lo sviluppo, non sono state eseguite pipeline o chiamate OpenAI.  
**Regola di lettura:** non è una lista di task obbligatori, una metodologia Scrum, un calendario o un processo automatico per agenti. È una mappa delle possibilità, dipendenze reali, rischi e obiettivi.

## 1. Principio guida: qualità e libertà di sviluppo

Il progetto deve essere realizzato interamente, ma non sotto una sequenza meccanica di compiti, documenti, fasi e controlli che possono diventare superflui, costosi o dannosi. Si privilegia la qualità della soluzione e la possibilità di lavorare rapidamente, cambiare direzione e concentrare l'attenzione su ciò che serve davvero.

Decisioni del promotore:
- Fondamenta tecniche e dati dove necessarie, poi sviluppi verticali o per modulo a seconda del problema. Non forzare vertical slice se produce compromessi o duplicazioni.
- Una webapp funzionante presto è desiderabile, non prioritaria rispetto alla buona progettazione e all'evoluzione futura.
- Una prima versione può contenere poche capacità reali se prepara la strada al prodotto completo. Nessuna riduzione implicita dei 12 obiettivi Product.
- Nessuna tassonomia obbligatoria di Alpha, Beta, Release o fasi di maturità. Nessuna deadline inventata, sprint o roadmap a date.
- Le milestone sono raggruppamenti concettuali, non barriere. Possono essere parzialmente sovrapposte, accorpate, suddivise o riordinate secondo le dipendenze e il giudizio del promotore.
- Non è richiesto che ogni blocco produca una demo utilizzabile. Un buon motore dati o contratto analitico può meritare sviluppo autonomo.
- Il coding agent è uno strumento versatile in VS Code via Copilot. Il promotore decide cosa esplorare e con quale profondità. Nessun sistema multi-agent obbligatorio per sviluppare il prodotto.
- Ricerca di soluzione migliore, non di rispetto del piano. Le attività di refactoring e consolidamento sono scelte in base alle necessità; il promotore può richiederle quando vuole.
- Non avviare operazioni a pagamento, modifiche sostanziali di stack, publish, migrazioni distruttive o operazioni Git di scrittura non autorizzate.

Il piano orienta ma non sostituisce le specifiche di prodotto, metodologia, modello dati e Design System. Qualità non implica sovraingegnerizzazione: costruire astrazioni utili per evolvere, non infrastrutture speculative.

## 2. Coordinamento delle specifiche e variazioni deliberate

Le decisioni più recenti di questa discovery prevalgono sugli aspetti operativi incompatibili dei documenti precedenti:

| Aspetto | Baseline operativa aggiornata |
|---|---|
| Corpus e storage (Architecture §6, §16; Product prerequisiti ingest) | Hugging Face è la sorgente remota interrogabile. Niente download preventivo del corpus completo. Local storage per risultati derivati, cache e indici strettamente necessari e autorizzati; l'accesso remoto sostituisce l'import raw obbligatorio. |
| Roadmap (Product M1–M3, Architecture M0–M3, Design UX-0–3) | Le sequenze precedenti sono mappe orientative, non vincoli. Le milestone M0–M7 di questo documento sono domini di lavoro flessibili; stessi obiettivi finali. |
| Dati nella UI | Sempre dati NLP-POL reali durante sviluppo integrato e prototipazione investigativa. Fixture sintetiche isolate per soli test tecnici, mai presentate come risultati politici. |
| Valutazione delle annotazioni | Controlli automatici come default di sviluppo, non obbligo di benchmark umano a ogni modifica. Lo stato di validazione resta esplicito, non trasformare un controllo automatico in prova di accuratezza. |
| Release iniziale | Uso locale; niente fasi di maturità obbligatorie e nessuna data di lancio pubblico. MVP funzionale minimo possibile, direzione completa invariata. |
| Sviluppo agentico | Adattivo, non workflow deterministico. Niente agent-review obbligatorio, commit/push/tag manuali. |

Gli altri documenti non sono riscritti qui. L'interpretazione remote-first deve avere precedenza quando il coding agent incontra vecchie istruzioni che presuppongono una copia locale raw integrale. Se una decisione nuova cambia funzionalità o metodologia invece di attuare queste precisazioni, proporre variazione al promotore. Eventuale riallineamento dei documenti esplicito e versionato.

## 3. Primo grande risultato: una vera inchiesta end-to-end

L'obiettivo dimostrativo è costruire una prima inchiesta reale con la piattaforma: formulare una domanda, esplorare il corpus, confrontare soggetti, produrre un'analisi quantitativa, interrogare l'AI, collegare fonti, raccogliere risultati nel Workspace e generare un dossier consultabile.

A, B, C rappresentano capacità intermedie, non release obbligatorie:
- A — Esploratore politico: cerca, filtra e confronta post, entità, argomenti e periodi.
- B — Intelligence semantica: definisce e valuta un criterio, esegue un job incrementale e analizza risultati e limiti.
- C — Analista AI: dal quesito alla query, grafici e fonti verificabili, senza inventare numeri.
- D — Inchiesta: integra A/B/C, Canvas, evidenze, dossier.

Tema pilota proposto, non fissato: confronto di agenda su sicurezza, lavoro/povertà e clima tra partiti e periodi. Può essere sostituito liberamente. Usare copertura effettiva del corpus e definizioni versionate; niente risultati anticipati a priori. Obiettivo del confronto non è dimostrare necessariamente un'ipotesi ma rendere verificabile ciò che i dati sostengono, inclusi casi contrari e limiti. Un dossier può essere esportato localmente senza pubblicazione online.

## 4. Mappa delle aree di lavoro

Le aree qui sotto raggruppano possibilità e dipendenze. Non vanno trasformate automaticamente in ticket per tutte le righe. Se utile si anticipa un sottoinsieme di area futura, si sviluppa una parte completa o si fa uno spike isolato.

| Area orientativa | Obiettivo | Componenti candidati, non checklist obbligatoria |
|---|---|---|
| M0 · Fondamenta | far evolvere una base sana | monorepo, venv/pip, Compose, FastAPI/Pydantic, Next/TS, schema, configurazione, source adapter remoto, health, test minimi, contratti |
| M1 · Corpus Engine | rendere il corpus realmente interrogabile | manifest HF, QC e report, mapping, retrieval, query DuckDB remote-first, entità, versionamento, accesso embedding legacy, indici locali motivati |
| M2 · Observatory Core | rendere pratiche le ricerche | shell, design tokens, ricerca globale, anteprime, schede, confronti, dashboard, ChartSpec e filtro sincronizzato |
| M3 · Semantic Intelligence | misurare concetti dinamici | registry, laboratorio, definizioni, topic, proposizioni, stance/frame, annotazioni e relativi run, coverage, metrics |
| M4 · AI Analyst | interrogazione naturale e grafici | OpenAI SDK, tool registry, contextual copilot, generazione AnalysisSpec/ChartSpec, fonte, permessi, streaming e cost control |
| M5 · Investigation Workspace | organizzare e approfondire | Canvas e persistenza IndexedDB, deep research, riferimenti evidenza, azioni strutturate e undo, grafo, view documento/slide |
| M6 · Editorial Engine | comporre artefatti narrativi | template, live/frozen, report/dossier, HTML/Markdown/JSON/Parquet, anteprima, gestione editoriale locale; publish solo futuro esplicito |
| M7 · Advanced Discovery | nuove analisi e consolidamento | anomalie, contraddizioni, graph/ML avanzati, preset, ottimizzazioni quando dimostrate, simulazione se utile e coerente con scope |

### 4.1 Dipendenze effettive

- Resolver sorgente/revisione, schema e unità/ID prima delle analisi che li utilizzano.
- Definizione e popolazione/denominatore prima di aggregare e interpretare.
- Result/evidence refs prima di salvare grafici e dossier ripetibili.
- Tool contracts e policy prima di lasciare operare l'AI sugli stati.
- Persistenza e idempotenza prima di lanciare annotazioni massive.
- Shape UI e dati reali prima di valutare seriamente il cross-filter.
- Controlli di accesso/risorse prima di esecuzione Python generato e futuro accesso pubblico.
- Catalogo semantico dinamico prima dell'estensione sistematica dei preset, ma un prototipo mirato può precederlo per apprendere.

Non serve finire tutta la semantica per avviare un assistente analitico su statistiche descrittive. Non serve implementare tutti i grafici per verificare la prima dashboard. Non serve finire Canvas, articolo o tutte le definizioni per validare un contratto di evidenza. Anticipare uno spike qualora una decisione tecnica rischi di invalidare lavoro successivo.

### 4.2 Copertura degli obiettivi Product

| Product | Capacità | Aree prevalenti |
|---|---|---|
| P01 | Esploratore corpus | M1, M2 |
| P02 | Schede politici/partiti | M1, M2, M3 |
| P03 | Dashboard comparative | M2, M3 |
| P04 | Ricerca semantica | M1, M3 |
| P05 | Chat interrogabile | M4 (anche prima) |
| P06 | Grafici dinamici | M2, M4 |
| P07 | Workspace investigativo | M5 |
| P08 | Deep Research | M4, M5 |
| P09 | Framing e stance | M3 |
| P10 | Discorso discriminatorio | M3 |
| P11 | Dossier editoriali | M5, M6 |
| P12 | Anomalie | M7 (anticipabile) |

Non dichiarare prodotto completo fino alla reale copertura degli obiettivi; non obbligare il primo prototipo locale a includerli tutti. La simulazione politica separata dalle dichiarazioni reali viene collocata quando ha senso per qualità e sicurezza, senza priorità artificiale. Le feature opzionali “se possibile” seguono utilità/complessità, senza proliferare strumenti.

## 5. Strategia dati remote-first

### 5.1 Sorgenti e adapter

Sorgenti primarie:
- https://huggingface.co/datasets/NLP-POL/instagram-political-communication-it
- https://huggingface.co/datasets/NLP-POL/instagram-political-communication-it-embeddings

Il dataset viene interrogato su Hugging Face, **non scaricato integralmente per poi avviare l'applicazione**. Le analisi e il backend girano localmente, con accesso remoto ai dati e alle API AI. Nessuna promessa di funzionamento offline per query non in cache.

Strategia candidata da verificare sulle sorgenti:
1. Hub metadata e manifest per commit/revisione, config, split, percorsi effettivi Parquet, schema e copertura. Riferimenti a commit/hash/revisione immutabili dove esposti, non soltanto main.
2. Dataset Viewer API per preview, filter e search se supportati dal repository; endpoints limitati, paginazione e disponibilità da verificare.
3. DuckDB httpfs/hf:// o URL Parquet pin per SQL locale su sorgenti remote: proiezioni di colonne, predicati, aggregazioni e join nella misura tecnicamente efficiente; richieste di range e quantità effettiva di byte misurate. Non è un server SQL remoto arbitrario e una scansione globale può trasferire molti dati in rete senza conservarli permanentemente sul disco.
4. Accesso streaming/partizionato per annotazioni, QC e statistiche che richiedono scansione. Non avviare bulk ingest o scaricamento totale raw per comodità.
5. CorpusSource adapter comune, con feature/capability flags e metadati di provenienza; backend analitico e retrieval non dipendono da un endpoint specifico. Remote source canonica, proiezioni e risultati locali non fonti alternative.

Il Dataset Viewer documenta filter/search per dataset con esportazioni Parquet; filtri paginati (limite documentato di 100 righe per richiesta) non equivalgono a motore aggregazioni generiche. DuckDB documenta accesso a file Hugging Face via httpfs. In questa fase non si è verificata operativamente la disponibilità/velocità di tali strumenti per i due repository. Verificare anche la relazione fra revisioni dei repo sorgente e Parquet pubblicati (branch di conversione eventualmente distinto), e pin realmente riproducibile. Se non è possibile garantire un riferimento immutabile, non definire la cache come snapshot riproducibile senza alternativa approvata.

### 5.2 Stato locale deliberato

PostgreSQL rimane per registry, job e metadati; pgvector per proiezioni di ricerca vettoriale motivate, DuckDB per analisi, Parquet per derivati/dati arricchiti. No postulato che il raw sia tutto presente localmente.
- Cache/verifica di singole partizioni o campioni solo quando utili e entro budget disco. Politica esplicita di TTL/eviction e versioni. Non cachare di nascosto l'intero corpus.
- Indici lessicali e vettoriali possono richiedere trasferimento/indicizzazione del contenuto che devono cercare. Iniziare con ambiti utili e misurati; mostrare copertura e non presentare un indice parziale come corpus completo. Se diventa necessario un indice completo o una materializzazione consistente, discutere byte, rete, spazio, costo e alternative prima di eseguirla.
- Le annotazioni, embedding nuovi, risultati di clustering, evidenze, analisi, manifest e snapshot derivati sono propri artefatti, conservabili localmente e versionati; eventuale pubblicazione/aggiornamento su HF è separato e non automatico.
- Un dataset viewer/retrieval top-k non consente stime di prevalenza corpus-wide. Aggregazioni devono dichiarare universo e completezza scansione. Se manca copertura o fonte remota indisponibile, stato partial/unavailable, mai zero inventato.

### 5.3 Profili di accesso dati

| Profilo | Scopo |
|---|---|
| test | record sintetici piccoli, deterministici per validazione tecnica isolata, non demo politica |
| sample | campione reale selezionato/identificato da HF per sviluppo e prova, non obbligo di download bulk |
| full | accesso all'universo remoto selezionato; non copia raw integrale sul disco |
| snapshot | manifest pin e risultati/annotazioni congelati per riproducibilità, non necessariamente copia corpus |

Preservare gli embedding e le annotazioni originali mediante riferimenti/metadati dove utili, importarli/indexarli su effettiva necessità, mai sovrascriverli con lo spazio OpenAI. Preparare aggiornamento incrementale: confronto manifest/revisioni/partizioni, delta record e invalidazione di derivati; fare concreto solo quanto serve.

QC pragmatico: schema, ID, duplicati, null, date/relazioni e coverage, anomalie effettivamente rilevanti. Report HTML semplice consultabile localmente o dal pannello admin. Niente piattaforma QC separata in assenza di necessità. I controlli devono rispettare costo/rete, dichiarare sample vs full e isolare record in errore senza alterare la fonte.

### 5.4 Primo spike tecnico candidato

Prima di fissare le ottimizzazioni, provare su un campione reale:
- scoperta config/split/schema/revisioni e percorso file;
- query di un sottoinsieme (colonne/periodo/entità) e aggregazione nota verificabile;
- misurare latenza, memoria, byte trasferiti, compatibilità, comportamento su rete interrotta;
- confrontare retrieval/lookup remoto con eventuale caching ristretto, senza chiamate API AI o ingest massivo;
- individuare vincoli reali prima di decidere indice e storage.

Questo è un candidato iniziale a basso costo non una fase cerimoniale. Se le query remote non reggono i casi d'uso, il promotore sceglie fra ottimizzazione, cache o indice/materializzazione selettiva; nessuna decisione unilaterale di download generale.

## 6. Pipeline semantiche, job riprendibili e costi

Ordine metodologico indicativo confermato: statistiche descrittive, tempo/comparazioni, topic/retrieval, registry dinamico, proposizioni, stance, framing/retorica, linguaggio discriminatorio, assi ideologici, contraddizioni, reazioni aggregate, anomalie. Si può anticipare ciò che serve al primo caso reale. Le metodologie restano semantiche estensibili, non enumerazioni rigide.

### 6.1 Embedding

- Benchmark iniziale piccolo su campione reale, baseline legacy quando utile, candidato OpenAI; test automatici pragmatici e qualità retrieval, costo/token/dimensione/risorse. Non imporre una campagna di valutazione complessa. Modello e dimensione scelti secondo risultati e Architecture.
- Calcolo on demand o incrementale sulle unità necessarie (candidate post/testi, poi altri livelli se utili), riusa risultati compatibili, versiona modello, testo e preprocessing.
- Estensione progressiva verso l'intero set utile, eventuale batch completo solo se motivato e approvato. Non è obbligatorio ricalcolare tutti i commenti/frasi prima di costruire la prima feature.
- Distingui coverage e spazi vettoriali, non unire confronti fra modelli incompatibili. Cache per testo hash + config + unità, non perdita di provenienza. Il benchmark precede spesa massiva, non obbliga un modello definitivo.

### 6.2 Laboratorio semantico nella webapp

Editor di definizioni dinamiche, esempi, prompt e modello; campione reale, anteprima, confronto run, stima spesa, validazione schema/output, avvio batch e ispezione errori/risultati. Attività manuale opzionale. Sequenza suggerita definizione → prova → costo → run → ispezione/estensione, liberamente saltando passaggi già soddisfatti o tornando indietro. Non automatizzare ogni definizione in un workflow rigido. Conservare output raw/normalizzati secondo policy, provenance, astensioni, run e versioni.

Default per sviluppo: controlli automatici (schema, enum/range, span, cardinalità, duplicati, consistency, casi di riferimento, output mancanti); non richiedere revisori umani, gold set o confronti multi-modello per ogni iterazione. Limite: convalida strutturale e regressione non accertano accuratezza semantica. Finché validazione scientifica sufficiente non disponibile, mostrare esplorativo/non validato e non presentare come prova conclusiva diagnosi sensibili. I gate di Methodology per affermazioni pubbliche restano, e la pubblicazione è fuori dalle attività attuali; eventuale cambio sostanziale da concordare. Benchmark o revisione specifici solo dove valore/affidabilità lo richiedono.

### 6.3 Ripresa dopo spegnimento PC

Requisito esplicito: poter spegnere il computer durante elaborazioni lunghe e riprendere.
- Job persistenti PostgreSQL e worker locale; unità/chunk/lease e checkpoint incrementali con chiavi idempotenti. Ogni chunk committato separatamente, stato/riferimenti durabili.
- Stati queued/running/paused/completed/partial/failed/cancelled, retry selettivo e riconciliazione all'avvio. Un processo terminato non implica un job completato. Verificare lease scadute e attività orfane.
- Stop volontario: chiudi chunk corrente quando possibile, persisti checkpoint, sospendi nuove chiamate. Stop improvviso: riparti dal checkpoint consistente.
- API batch remota se appropriata: memorizzare ID remoto e input/output metadata prima della disconnessione; dopo riavvio controllare stato e scaricare/riconciliare output del job già avviato, non reinviare alla cieca. Un job già accettato dal provider può proseguire e generare costi a PC spento.
- Nel caso di timeout di invio con esito incerto, non promettere exactly-once billing né ripetere chiamate automaticamente senza verifica. Deduplicare risultato locale, registrare spesa stimata/reale e avvertire dei casi incerti.
- Nuovi dati/revisione invalidano solo ciò che è incompatibile, non ricalcolo generale obbligatorio. Prima di lanciare full batch testare un'interruzione controllata su pochi elementi.

Budget: massimi per job, giorno e mese, stima preventiva e limiti applicati server-side, avviso e conferma sopra soglie definite dal promotore, dashboard uso/costi, pause/resume/cancel, modello per task con possibilità manuale e selezione automatica solo entro policy approvata. Non assumere prezzi o budget monetari e non configurare limiti arbitrariamente. Nessuna chiave in repo/log/UI. Test AI comuni mock; reali solo autorizzati per benchmark o feature specifica.

## 7. Sviluppo dell'interfaccia e servizi locali

Usare dati reali dal primo flusso investigativo, non creare demo falsa. Se la sorgente non è pronta, prototipare componenti neutri o iniziare dal source adapter; fixture tecniche solo nei test. Component library interna leggera, utile per temi/densità, chart frame, filtri, tabelle, pannelli e nodi Canvas; non costruire tutto il design system prima di una feature se inefficiente.

Sequenza frontend adattiva: primitive necessarie, una superficie utile, estrazione di componenti quando risolve riuso/coerenza, prototype isolati per problemi ad alto rischio (cross-filter, Canvas, generative UI, testo span, builder), refactor se giustificato. Test visuali/screenshot manuali o agentici su richiesta/necessità, non obbligatorietà per ogni feature. Responsive dal principio per home/lettura/esplorazione/chat; desktop-first editing BI/Canvas (Design System).

Pannello amministrativo locale da sviluppare quando i servizi lo rendono utile, con stato fonti/revisioni, job, report QC HTML, registry, modello e costo, errori, diagnostica e gestione contenuti ufficiali. Gestione segregata dall'interfaccia di lettura e futura area pubblica. Nessun obbligo di replicare ogni funzione in CLI Python: script/entry point solo dove effettivamente necessari.

Setup locale Windows 11/WSL2, Docker Compose, pip/venv/pyproject, Node, niente GPU/AI local. Non imporre ulteriore orchestratore, libreria o servizio senza vantaggio. Script essenziali di start/stop, health/diagnostica, backup/ripristino; reset soltanto se utile, esplicito e protetto da cancellazioni accidentali. Backup metadati, derivati, manifest, progetti export, credenziali escluse; non duplicare sorgente HF raw. Nessun deploy pubblico/hosting corrente.

## 8. Sviluppo con Copilot: protocollo adattivo

Il promotore usa GitHub Copilot in VS Code. Non dipendere da funzioni particolari di una versione di Copilot né dall'esistenza di un sistema di coordinamento agenti. Scrivere linee guida portabili in AGENTS e, se necessario, una breve configurazione nativa Copilot senza duplicare la documentazione. L'AI dell'applicazione (OpenAI SDK) e il coding agent sono sistemi distinti.

### 8.1 Autonomia proporzionata

L'agente può scegliere tecnica, ordine, granularità e percorso più adatti al compito. Leggere il contesto rilevante, rispettare i contratti esistenti, preservare modifiche dell'utente. Non deve per forza compilare un template di task, generare un piano dettagliato, nominare agent-review o eseguire tutti i test per ogni operazione.
- Bug piccolo: ispeziona, correggi, verifica miratamente.
- Feature verticale: scegli una soluzione e una verifica end-to-end pertinenti.
- Refactor complesso: analizza dipendenze e regressioni; proponi eventuali alternative e controlla i confini.
- Ricerca/decisione tecnica: spike o benchmark mirato se utile; niente implementazione indiscriminata.
- Modifica ad alto impatto (nuova dipendenza/infra rilevante, cambiamento delle tecnologie scelte, nuovi requisiti, costi, dati, sicurezza, pubblicazione): documentare motivo e opzioni, ottenere scelta del promotore.
- Compito vago: usa assunzioni ragionevoli e reversibili, domanda solo quando la differenza è significativa. Non inventare obiettivi o approvazioni.

Le attività non richiedono tutte lo stesso livello di autonomia/rituale. Nessun obbligo di task piccoli, per milestone intere o paralleli. Un piano può essere una riga, una lista breve o più dettagliato secondo bisogno; può essere abbandonato/aggiornato. Non trasformare il lavoro in un agente orchestratore che esegue la roadmap senza richiesta. Un agente che rileva una soluzione migliore deve poterla proporre. Nessun review agent obbligatorio; revisione specifica su richiesta o quando il rischio lo giustifica, nel rispetto delle autorizzazioni.

### 8.2 Stato di lavoro leggero

Mantenere una roadmap/backlog leggibile fra sessioni Copilot, senza generare decine di file o stati burocratici. Aggiornare quando cambia una scelta, un obiettivo, un blocco o una capacità significativa. Può essere una lista di note in ROADMAP/TASKS con o senza dipendenze; niente checklist fittizia e nessun obbligo di un task per ogni micro-operazione. L'utente può cambiare priorità, aprire un'esplorazione o saltare una feature. Non archiviare conversazioni complete, segreti o ragionamenti privati nel repo.

Report finale utile per task/milestone: cosa è cambiato, cosa funziona, cosa è stato verificato, limiti/problemi e decisioni da prendere. Lunghezza proporzionata: poche righe normalmente; report articolato solo se necessario. Non richiedere di default demo, screenshot o approvazione cerimoniale per ogni milestone.

### 8.3 Git e cambiamenti

Strategia scelta: feature branch integrati progressivamente in un branch di sviluppo. Commit, push, pull request, merge e tag gestiti manualmente dal promotore; non eseguirli autonomamente, non creare script che li facciano. Creazione branch e cambi di branch solo quando coerenti con richiesta/autorizzazione, evitare perdita modifiche. I tag li fa il promotore. Non effettuare reset/rebase distruttivi o sovrascrivere cambiamenti non propri. L'agente può suggerire messaggi commit e riepiloghi diff senza effettuare operazioni Git di scrittura.

Aggiornare documentazione tecnica quando cambia davvero l'implementazione; non modificare silenziosamente Product/Methodology/Data Model per giustificare il codice. Sostituzione di una tecnologia scelta: documentare motivo, alternative, costo/compatibilità, scelta esplicita del promotore. Refactoring/debito tecnico caso per caso; consolidamento su richiesta o proposta motivata, non obbligatorio a fine milestone.

## 9. Qualità, test e verifiche proporzionate

Approccio pragmatico: Pytest, integrazione, schema/type checks, test pipeline e UI/Playwright dove utili, CI GitHub Actions selettiva quando attivata; niente Ruff già concordato. Nessun test automatico esegue API OpenAI paganti per default, preferire mock e casi deterministici, consentire opt-in per test reali espliciti. Fixture test isolate e distinguibili dal corpus reale.

Verifiche adatte al rischio:
- standard logica pura: casi di riferimento e edge case rilevanti;
- dati/schema: validità, null/duplicati, count/snapshot e policy;
- API: shape, contratti, auth/limiti ove pertinenti;
- semantica/AI: output schema, citation/claim/evidence, coverage, regressioni, stime e mock tool loop;
- UI: interazioni, filtri/cross-filter, salvataggio, errore e responsive dove rilevanti;
- job: ripresa/retry dopo spegnimento, nessuna duplicazione locale o moltiplicazione spesa silenziosa;
- sicurezza: query consentite, no segreto, code sandbox e azioni agentiche entro autorizzazioni;
- performance: misura su sorgente remota e hardware reale se problema, prima di ottimizzare.

Non imporre identica batteria per ogni task o un obiettivo astratto di coverage. Applicare verifiche pertinenti, segnalare test non effettuati e regressioni note. Non chiamare funzionante ciò che non è stato verificato. Non allentare in silenzio test o policy per ottenere esito verde. Test di sicurezza e invarianti di provenienza non sono procedure inutili quando si implementa una capacità rischiosa.

Definition of Done orientativa: funzionalità utile, rispetto dei contratti rilevanti, verifica concreta, gestione dei problemi prevedibili, assenza di regressioni note e documentazione adeguata al cambiamento. Non è gate universale vincolante o template da spuntare. Per un esperimento può bastare esito e limiti, per una pipeline massiva occorre affidabilità durabile. Per il primo dossier valutare possibilità di riprodurre evidenze, risultati/grafici reali e dossier locale; nessun obbligo di pubblicare.

## 10. Repository operativo minimo

File concordati da introdurre quando utili, evitando duplicazione delle stesse informazioni:
- README.md: setup/uso effettivamente riproducibile.
- AGENTS.md: istruzioni sintetiche ai coding agent, vincoli e modi di lavorare.
- ROADMAP.md: mappa aggiornata obiettivi/stato, non lista prescrittiva.
- IMPLEMENTATION_PLAN.md: questo documento, aggiornabile su decisioni sostanziali.
- TASKS.md: appunti/backlog se necessario, non migliaia di operazioni generate.
- CHANGELOG.md: cambiamenti significativi quando utile.
- docs/adr/: decisioni effettive, non diario di tutto.
- docs/specs/: baseline di Product/Methodology/Data Model/Architecture/Design System, link dal root.
- docs/runbooks/: setup, ripresa job, backup/restore e procedure realmente implementate.

Niente filesystem artificiosamente complesso. Nessuna implementazione/scaffolding del repository viene avviata da questo piano; prossimo passo proponibile è consolidare AGENTS, poi iniziare il lavoro scelto dal promotore.

## 11. Decision register delle 55 risposte

| # | Decisione |
|---:|---|
| 1 | Ibrido fondamenta + vertical slice quando sensato |
| 2 | Webapp presto se non compromette qualità/futuro |
| 3 | MVP minimo possibile, raggiungere tutti gli obiettivi nel tempo |
| 4 | Nessuna gerarchia di maturità imposta |
| 5 | Roadmap per qualità e dipendenze, non scadenze |
| 6 | M0–M7 accettate come orientamento, non vincolo |
| 7 | Milestone utilizzabile non obbligatoria se peggiora la qualità |
| 8 | Dati reali in sviluppo/prototipi integrati |
| 9 | Riordinare in base alle necessità |
| 10 | Simulazione quando sensata per qualità e sviluppo |
| 11 | Hugging Face interrogabile, non download integrale |
| 12 | test/sample/full/snapshot, remote-first |
| 13 | Preservare/importare legacy quando utile |
| 14 | Campione, poi on demand/incrementale ed eventualmente batch completo |
| 15 | Predisporre aggiornamenti incrementali |
| 16 | QC pragmatico e report HTML |
| 17 | Ordine metodologico proposto approvato, adattabile |
| 18 | Laboratorio semantico interno |
| 19 | Elaborazione incrementale, spegnimento e ripresa |
| 20 | Workflow semantico facoltativo, non limitante |
| 21 | Controlli automatici come default |
| 22 | Budget, stima, conferma, dashboard, pause/resume e modello |
| 23 | Strategia frontend funzionale a qualità e completamento |
| 24 | Component library interna |
| 25 | Prototipi isolati per interazioni rischiose |
| 26 | Responsive prioritario lettura/esplora/chat, desktop-first editor |
| 27 | Nessun screenshot/verifica visuale agentica obbligatoria per feature |
| 28 | Autonomia adattiva |
| 29 | Dimensioni task adattive |
| 30 | Copilot su VS Code; nessun obbligo multi-agent |
| 31 | Chiedere solo decisioni ad alto impatto |
| 32 | Aggiornare documentazione tecnica, non riscrivere specifiche in autonomia |
| 33 | Nessun ciclo deterministico imposto |
| 34 | Nessun agente revisore obbligatorio |
| 35 | Stato persistente flessibile |
| 36 | Feature branch integrati nel branch sviluppo |
| 37 | Commit manuali |
| 38 | Push e PR manuali |
| 39 | Set documentazione operativa accettato, senza duplicazioni |
| 40 | Testing pragmatico |
| 41 | Verifiche bloccanti dipendono dal compito/rischio |
| 42 | Mock AI nei test ordinari |
| 43 | Casi di riferimento permanenti |
| 44 | Definition of Done orientativa e flessibile |
| 45 | Debito tecnico caso per caso |
| 46 | Consolidamento richiesto quando necessario |
| 47 | Sostituzione tecnologia con opzioni e scelta promotore |
| 48 | Opzionali secondo utilità/complessità |
| 49 | Pannello admin locale |
| 50 | Nessuna CLI completa obbligatoria |
| 51 | Script operativi essenziali |
| 52 | Report di verifica |
| 53 | Tag Git manuali |
| 54 | Solo locale per ora, pubblicazione non pianificata |
| 55 | Prima inchiesta completa, tappe intermedie A/B/C |

## 12. Riferimenti tecnici e decisioni ancora da verificare

Documentazione consultata il 25 dicembre 2026:
- Hugging Face Dataset Viewer filter: https://huggingface.co/docs/dataset-viewer/en/filter
- Hugging Face Dataset Viewer search: https://huggingface.co/docs/dataset-viewer/en/search
- DuckDB Hugging Face/httpfs support: https://duckdb.org/docs/lts/core_extensions/httpfs/hugging_face

Non sono stati eseguiti accesso live ai file dei repo in questa fase, benchmark, misurazioni, test delle pipeline, né chiamate AI. Da verificare per primo caso reale: comportamento HF remote/pin, efficienza e limiti di ricerca/metadata, schema fisico necessario, eventuali indici/cache motivati, costi AI e scelta delle unità di annotazione. Non esiste un budget monetario già fissato né un argomento pilota definitivo. Non è stato imposto un calendario. Possibile integrazione nativa Copilot specifica da decidere durante AGENTS; nessuna configurazione di agenti di sviluppo introdotta.

**Esito:** piano di riferimento adattivo. Non eseguire automaticamente un'area perché è la prossima nella tabella. Il vero criterio è il valore del lavoro per il prodotto, la qualità delle decisioni e la possibilità di raggiungere tutti gli obiettivi.
