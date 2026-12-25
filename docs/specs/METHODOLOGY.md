# Osservatorio NLP-POL — Methodology Specification

**Versione:** 1.0 · baseline metodologica consolidata dopo 36 risposte; validazione operativa e codebook specifici da realizzare  
**Data:** 25 dicembre 2026  
**Riferimenti:** [PRODUCT.md](PRODUCT.md) · [ARCHITECTURE.md](ARCHITECTURE.md) · [DATA_MODEL.md](DATA_MODEL.md)

## 1. Posizionamento e patto con il lettore

Osservatorio NLP-POL nasce come progetto di controinformazione a linea politica dichiarata, extraparlamentare, antirazzista e antifascista, anche antagonista nei confronti delle narrazioni dominanti. Non pretende neutralità editoriale. Il pubblico deve conoscere tale posizionamento e distinguere la scelta delle domande di ricerca dall'esecuzione delle misure.

**Il metodo è verificabile e simmetrico:** medesime definizioni operative, criteri di inclusione, soglie, campioni, procedure di correzione, standard probatori e possibilità di controllo, indipendentemente dallo schieramento. Presentare anche evidenze che contraddicono l'ipotesi iniziale. Non manipolare selezione, visualizzazione o denominatore per sostenere un esito. Criticare politiche, testi e argomentazioni sulla base di evidenze; non attribuire intenzioni o credenze private a partire da un classificatore.

Le statistiche sono riproducibili condizionatamente a dati, definizioni e query; incompletezza, misurazione imperfetta e interpretazioni restano contestabili. La forza dell'inchiesta sta nella possibilità di ripeterla, non nell'immunità dalla critica.

### Tre livelli editoriali sempre distinti
| Livello | Esempio astratto | Prova richiesta |
|---|---|---|
| Evidenza | n di post con una categoria osservata, fonte e data | Snapshot, query, denominatore, annotazioni e limiti |
| Interpretazione | Nel corpus, l'attore ricorre più spesso al frame X | Comparabilità, differenza, robustezza, controesempi |
| Giudizio editoriale | La redazione considera il frame X in contrasto con i propri valori | Etichetta esplicita, argomentazione e fonti; non fatto statistico |

## 2. Universo osservabile e unità statistiche

NLP-POL osserva Instagram di figure politiche selezionate e commenti raccolti; non è censimento dell'intera comunicazione, campione casuale dell'elettorato o prova dell'azione legislativa. Il periodo fortemente concentrato nel 2025 è una scelta ragionevole per il pilot, non una garanzia di copertura uniforme. Lapsed posts/deletions, raccolta dipendente dall'accesso, engagement, bot/ironia e account inattivi possono alterare il corpus; la procedura di campionamento dei commenti va chiarita. Il massimo count osservato non prova un limite di scraping.

| Unità | Uso consentito | Errore da evitare |
|---|---|---|
| Post canonico | Agenda/framing/stance documentata | Contare revisioni o frasi come post |
| Frase/claim | Evidenza fine e confronto proposizionale | Pseudoreplicazione di più frasi dello stesso post |
| Attore/partito | Confronto di aggregati | Trattare tutti i post del partito come voce ufficiale |
| Commento | Reazione testuale osservata | Generalizzare a elettori, inferire appartenenza dell'utente |
| Post con commenti | Analisi tra messaggio e audience osservata | Ignorare clustering dei commenti sotto stesso post |
| Keyphrase/saliency | Esplorazione di lessico/modello | Interpretare relevance come intenzione o discriminazione |

Affiliazione politica va riferita alla data del messaggio; se non nota, indicare proxy registrata allo snapshot e limiti. Un membro non è necessariamente portavoce: distinguere profili ufficiali del partito, dirigenti, altri affiliati e account con ruolo incerto. L'analisi di una posizione di partito deve basarsi su dichiarazioni ufficiali o essere qualificata come aggregato degli affiliati osservati.

## 3. Codebook iniziale — esempi di definizioni da validare

Le famiglie preliminari di questa sezione illustrano i criteri operativi; il catalogo completo confermato e le regole per i preset semantici dinamici sono nelle sezioni 12–19. Queste categorie non sono enum chiusi né label già validate.

### 3.1 Temi (multilabel gerarchico)

Immigrazione e asilo; lavoro e salari; welfare e povertà; fiscalità e disuguaglianza; diritti civili e genere; giustizia e sicurezza; politica estera e conflitti; ambiente e clima; sanità; istruzione; istituzioni; altro/incerto. Ogni nodo ha definizione, inclusioni/esclusioni, esempi positivi e negativi, versione, date di validità. Nuovi temi possono emergere da cluster oppure essere definiti liberamente dall’utente/AI: possono essere esplorati immediatamente, diventano preset ufficiali dopo revisione e misure validate solo dopo valutazione. Un testo può appartenere a più temi; nessuna assegnazione è valida significa unknown/non pertinente, non automaticamente neutro.

### 3.2 Stance: posizione su una proposizione definita

Classi: favorevole, contraria, mista/condizionata, non espressa, incerta, non pertinente. Una stance è relazionale (target + proposition_id), non un sentimento generale. Esempio: «sostenere l'espansione di un diritto» e «sostenere una restrizione» sono proposizioni differenti; invertire target può invertire interpretazione. Verificare che il parlante esprima o citi la posizione. Evitare di classificare la semplice menzione come sostegno.

### 3.3 Framing: modo di costruire il problema
| Frame candidato | Segnale osservabile | Non basta |
|---|---|---|
| Securitario | Problema presentato come rischio/ordine/controllo | Menzione neutrale del tema sicurezza |
| Diritti | Accesso a diritti, uguaglianza, protezione | Parola «diritto» isolata |
| Economico | Costi, salari, risorse, crescita, redistribuzione | Numero senza argomentazione |
| Umanitario | Sofferenza, protezione, dignità, solidarietà | Citazione senza contesto |
| Identitario | Confini identitari, appartenenza ed esclusione | Identità menzionata senza framing |
| Responsabilità | Attribuzione di colpa o merito a soggetto identificato | Nome di un attore in elenco |

I frame possono coesistere. Definire un codebook per ogni tema e registrare evidence span.

### 3.4 Discorso discriminatorio e retorica
Si misurano atti linguistici e posizioni pubbliche, non essenze di persone o gruppi. Le categorie sono proposte da validare con esperti/codebook:
| Categoria | Definizione operativa candidata | Cautela |
|---|---|---|
| Stigmatizzazione su base etnica/nazionale | Generalizzazioni svalutanti o attribuzione di caratteristiche negative a gruppo identificato per origine | Distinguere citazione di terzi e denuncia |
| Esclusione su base etnica/nazionale | Esplicita richiesta di trattamento deteriore legato a origine | Distinguere posizioni generiche su policy e target specifico |
| Svalutazione su base economico-sociale | Attribuzione di inferiorità morale o disprezzo in base a povertà/classe | Non equiparare scelta economica a classismo |
| Svalutazione su orientamento/genere | Insulti/stereotipi o negazione di dignità su orientamento/genere | Contesto, citazioni e sarcasmo |
| Esclusione di diritti su orientamento/genere | Posizione esplicita su restrizione di diritti a categoria definita | Registrare questione/proposizione precisa e fonte |
| Retorica disumanizzante | Lessico che nega umanità, compara gruppo a infestazione/oggetto, in contesto affermativo | Metafora, negazione, condanna |
| Delegittimazione / autoritarismo retorico | Invocazione esplicita di soppressione del pluralismo, violenza politica o diritti democratici; svalutazione dell'avversario come illegittimo | Separare critica politica da categoria; evidenza diretta e revisione |
| Apologia/nostalgia fascista esplicita | Elogio o rivendicazione esplicita di ideologia, regime o pratiche identificabili, con contesto | Citazione storica/condanna non equivalgono a sostegno |
| Paura, rabbia, indignazione | Appello emotivo documentato | Sentiment negative non identifica emozione o strategia |

Non creare un indice opaco «fascismo», «razzismo» o «omofobia» per persona. È possibile produrre dossier critici su frequenza e natura di espressioni o posizioni pubbliche osservate, specificando definizione operativa, fonti, controevidenze e review. Allegazioni gravi richiedono verifica manuale del contesto prima della pubblicazione; non convertire score probabilistici in verdetti.

### 3.5 Claim e contraddizioni

Per ogni affermazione candidata, conservare parlante, proposizione, oggetto, negazione, modalità (promessa, ipotesi, descrizione), tempo/condizioni, fonte e evidence span. Contraddizione candidata richiede stesso soggetto, proposizioni incompatibili, contesto e condizioni confrontabili. Una variazione di contesto, citazione, aggiornamento dati o posizione esplicitamente evoluta non è automaticamente ipocrisia. Il rilevatore è un sistema di triage; un revisore conferma o rifiuta, documentando il motivo.

## 4. Standard di annotazione e validazione

### Protocollo proposto
1. Definire task, etichette, unità e scopo prima di conoscere i risultati per partito.
2. Campionare per periodo, partito/attore, tema, lunghezza; includere casi rari, ironia, negazione e citazioni; tracciare strato e sampling weight.
3. Pilot: 100–150 unità/task per iterare sul codebook; poi gold set iniziale 500–1500 unità per task prioritario, dimensione da adeguare a prevalenza e potenza/precisione.
4. Due annotatori indipendenti competenti sul dominio, ciechi alla predizione e ove possibile al partito/autore; adjudication e registro dei disaccordi. Non rimuovere disaccordi per gonfiare accordo.
5. Congelare codebook e gold test separato da tuning/prompt; split per attore/post cluster e tempo per limitare leakage.
6. Valutare metrica per classe e gruppo con n, IC e insiemi ambigui; audit errori sistematici.
7. Definire soglie prima dell'uso su scala; se modello non supera gate, resta esplorativo, non pubblicabile come comparazione quantitativa.

Misure: macro-F1, precision/recall per label (multilabel per categoria), confusion matrix, agreement Krippendorff alpha o kappa in base alla struttura; calibration error/Brier se probabilità interpretabili; coverage e selective accuracy in presenza di astensione. Target iniziali proposti (non performance osservate): macro-F1 ≥0,75, precision ≥0,85 per classi sensibili con supporto sufficiente; agreement ≥0,67 come gate esplorativo, obiettivo ≥0,80 per uso pubblico. Se una classe rara non ha supporto sufficiente, niente ranking o dichiarazione quantitativa pubblica. Ogni claim ad alto impatto verificato manualmente, anche se il benchmark supera soglia. Target da riesaminare per task, costi degli errori e IC.

L'LLM può annotare con JSON constrained, esempi neutrali, evidence span e astensione; loggare prompt/revisione, versione etichette, input hash, run ID, risposta, parametri e provider. Non assumere che temperature 0 assicuri determinismo; salvare annotazioni validate come artefatti. Non usare il medesimo LLM come unico gold annotator e giudice. Revalidare cambi di modello, codebook, prompt o preprocessing.

## 5. Embeddings e semantic retrieval

MiniLM-L12-v2 (384D) è baseline legacy, non automaticamente inutilizzabile. Campioni osservati sono float64, rappresentabili in float32; non normalizzati. Gli embedding document-level dei commenti hanno copertura numerica 35,14%, con sospetta selezione legata a likes mancanti; non usarli come campione rappresentativo.

### Protocollo di scelta del nuovo modello
- Candidati iniziali: MiniLM, BGE-M3, multilingual-e5-large, Qwen3-Embedding (taglia coerente con budget) e almeno una opzione API cloud. Non scegliere prima della prova; verificare disponibilità, revisione, licenza, lingua, costi e privacy provider al momento del test.
- Benchmark italiano politico: 100–200 query reali/pianificate stratificate per temi/partiti; pooling risultati dei candidati e giudizi rilevanza umani su query-documenti; query con persone, sinonimi, citazioni, frame simili e polarità opposte.
- Retrieval: Recall@k/MRR/nDCG@k, precision sui temi, perturbazioni/negazione, risultati per partito/periodo, latenza e costi.
- Confrontare lexical baseline, embedding, hybrid e reranking su stesso snapshot. Separare train/dev/test; evitare scegliere su test.
- Embedding non è stance: vicinanza semantica di testi favorevoli e contrari allo stesso tema è plausibile. Annotazione stance deve essere separata.
- Test long caption: max token, strategia chunking/late fusion/aggregazione, copertura e truncation; testo e revisione esatta.
- Dopo scelta: rigenerare caption e comment embedding completi in spazio dichiarato; valutare frasi/keyphrase in seconda fase. Float32 fixed-size se valida, normalizzazione cosine se appropriata; preservare legacy come riferimento.

## 6. Statistica e comparabilità

Per un gruppo g, definire popolazione eleggibile E_g, etichetta disponibile V_g e casi in categoria A_g. Mostrare sempre N_g=|E_g|, n_g=|V_g|, a_g=|A_g|, coverage n_g/N_g e quota a_g/n_g (quando appropriato). Quota sul totale eleggibile può essere riportata come «quota osservata» con unknown separato; non trattare unknown come negativo. Per categoria esclusiva si può mostrare distribuzione completa, per multilabel le quote possono superare 100% in somma.

### Pesatura e sensibilità
- Per post: tutti i post eleggibili hanno peso uguale; attori prolifici dominano.
- Per attore: media delle quote di ciascun attore con dati e soglia sufficienti, dichiarando numero di attori. Mostrare entrambe se divergono.
- Per commento: molto sensibile a pochi post, profili e utenti ripetuti. Confrontare con media per post; clustering nella stima di incertezza.
- Non pesare per likes senza copertura adeguata e validazione; unknown ≠ zero.
- Confrontare periodi comuni; descrivere composizione, attività differente, affiliazione e missing per gruppo. Sensitivity con dedup, scarti temporali, soglie e annotazioni incerte.
- Non fare causal inference da correlazioni di messaggi e audience. I commenti non rappresentano opinione pubblica o voto.

### Incertezza
Conteggi del corpus congelato sono esatti per la procedura; intervalli non sono automaticamente necessari per un censimento del corpus. Se generalizzare a processo/corpus più ampio serve modello campionario e ipotesi esplicite; bootstrap a livello post/attore quando pertinente, non record IID se clustering. Per errori di classificazione, riportare valutazione per gruppo e sensitivity, non solo intervalli di campionamento. Correzione confronti multipli (es. Benjamini-Hochberg se assumptions adeguate) per famiglie di test dichiarate; effetto pratico (differenze in punti percentuali, con denominatori) prima del p-value. Preferire descrizione e analisi di robustezza quando campionamento è ignoto.

Default proposto: n<30 unità valide → niente confronto/ranking automatico; celle piccole con n<10 in vista pubblica soppresse, con soglia più alta se rischio reidentificazione. Anche gruppi sopra soglia possono essere rischiosi; impedire differencing, export ricostruibili e slicing identificante. Queste soglie sono preliminari, non garanzie di privacy né sostituti di power analysis.

### Esempio illustrativo, non risultato NLP-POL
Gruppo A: 20/100 post validi; gruppo B: 30/300. Quote 20% vs 10%, differenza 10 punti percentuali. Prima di concludere, controllare copertura etichette, periodo, attori dominanti e errori del classificatore. Nessun giudizio su «ideali reali» oltre ciò che i dati pubblici supportano.

## 7. Standard delle inchieste

Una scheda di inchiesta prima delle query include: domanda, ipotesi e ipotesi alternativa, teoria/definizione operativa, popolazione, periodo, unità, criterio tema, metriche/denominatori, soglie, missing e dedup, piano confronti, rischi, criterio di pubblicazione.

Un dossier pubblicato deve contenere:
1. Sintesi editoriale e dichiarazione del posizionamento.
2. Dati/snapshot, fonte e unità di analisi.
3. Metodo, versioni modello, codebook, esclusioni e warning.
4. Risultati con grafici e tabelle coerenti, n e coverage.
5. Evidenze testuali autentiche con link e contesto, anche contrarie.
6. Limiti, alternative interpretative, eventuali sensitivity check.
7. Query/spec e aggregati riproducibili compatibili con privacy.
8. Data/versione, autore/revisore, politica correzione e contatto.

Evidenze AI: solo citazioni/spans verificati della fonte; output sintetico etichettato, non prova. Non confondere fonti a sostegno di un esempio con prove di prevalenza. Non citare username di utenti comuni pubblicamente; frammenti di testo possono reidentificare anche senza username, richiedono review e redazione. Gli originali dei politici possono cambiare/scomparire: registrare snapshot e presenza, indicare se non più reperibili.

## 8. Simulazioni politiche: uso e limiti

Consentire «come potrebbe essere sintetizzata la posizione pubblica documentata di X su Y al periodo T?» con fonti puntuali; simulazione opzionale separata visualmente, sempre dichiarata artificiale, non citabile come evidenza. Risposte ipotetiche non rappresentano pensieri privati. Confronto tra più attori con la stessa richiesta e periodo, esporre carenza di fonti; non imitare l'identità in modo confondibile, non costruire messaggi persuasivi personalizzati. Per comunicazione ufficiale di partito distinguere programmi/dichiarazioni ufficiali da aggregazione degli affiliati. Non usare simulazioni per classificazioni o dataset di ground truth.

## 9. Etica, privacy, accountability

Le persone politiche pubbliche sono oggetto di analisi delle dichiarazioni pubbliche; il pubblico commentante non è oggetto di dossier individuali. Il progetto non offre inferenza di convinzioni o caratteristiche sensibili su cittadini, microtargeting, identificazione di persone o ricerca di username. Le redazioni private devono essere autorizzate e minimizzare i dati. Definire responsabile dei dati, policy accesso, retention e rimozione; per qualsiasi pubblicazione verificare con figure competenti diritti/licenze delle fonti, condizioni dei dati, privacy, rischi di reidentificazione e uso dei provider API. Non si presume che un dataset pubblico equivalga a permesso universale di trattamento/redistribuzione.

Trasparenza: pagina metodo, registro delle versioni, log degli errori corretti, percorso di contestazione, correzioni tempestive e riesame di accuse gravi. Editoriale firmato distinto da output automatico. Eventuali finanziamenti e conflitti dichiarati.

## 10. Checklist di pubblicabilità

- [ ] Snapshot approvato e manifest pin.
- [ ] Oggetto della dichiarazione chiaro: corpus, periodo, unità e affiliazione.
- [ ] Dati/orfani/timestamp/duplicati trattati per metriche pertinenti.
- [ ] Definizione operativa, modello e validazione disponibili.
- [ ] n, denominatori, coverage, unknown e confronti comparabili.
- [ ] Limiti di selezione e alternative interpretative discusse.
- [ ] Quote/citazioni autentiche, contesto, link e controevidenze verificate.
- [ ] Nessun testo simulato presentato come prova.
- [ ] Privacy/reidentificazione, diritti e policy provider verificati.
- [ ] Revisione umana e versionamento del dossier.

## 11. Questioni operative ancora da deliberare
Assegnare chi annota e chi revisiona; scegliere tema pilota e gold set; finanziare capacità di annotazione/revisione; definire soglie specifiche per task; verificare fonti ufficiali, privacy e rettifica; documentare accesso, moderazione e governance; risolvere copertura e anomalie dati. Fino a sufficiente validazione, le nuove categorie rimangono esplorative e non supportano verdetti o classifiche pubbliche. Le domande di discovery relative a fenomeni, granularità e approcci sono state chiuse e consolidate nelle sezioni seguenti.

## 12. Framework semantico estendibile — decisione metodologica centrale

Tutte le categorie, i frame, i fenomeni, le proposizioni, gli assi ideologici, le relazioni narrative, le richieste di analisi dei commenti, i bias e le contraddizioni sono **preset semantici predefiniti e modificabili**, non enum chiusi nel codice. L'utente può chiedere in linguaggio naturale una nuova analisi; l'assistente può definire, suggerire, estendere, suddividere e combinare categorie, senza modificare retroattivamente le analisi precedenti.

La conoscenza linguistica di un LLM permette di proporre definizioni e annotazioni, ma non garantisce validità, stabilità o comparabilità della nuova misura. Ogni richiesta deve passare da una descrizione semantica a un contratto di misurazione esplicito.

### 12.1 Semantic Definition (contratto logico, non schema DB definitivo)

| Elemento | Significato |
|---|---|
| definition_id, version, origin | ID stabile, versione immutabile, preset/redazione/utente/AI |
| task_type, target_kind | Tema, stance, frame, retorica, discriminazione, emozione, relazione, asse, bias, rilevazione di candidati o altro task definito |
| name, description | Nome leggibile e significato operativo |
| positive_rules / negative_rules | Inclusioni ed esclusioni; controesempi, negazione, citazione, ironia |
| label_schema | Booleano, multilabel, classi esclusive, ordinale, relazione o oggetto strutturato; unknown esplicito |
| unit, scope | Post/revisione, frase, claim, concetto, commento, aggregato; finestre e popolazione |
| target | Entità/proposizione/concetto/valore/riferimento rispetto a cui si misura stance, emozione o bias |
| examples, evidence_requirements | Esempi positivi e negativi, evidenza testuale, contesto minimo |
| preprocessing, model/run config | Versione, prompt, modello, normalizzazione, threshold/astensione |
| eligibility, denominator, missing_policy | Condizioni di inclusione, conteggio unknown, livello di aggregazione |
| evaluation_ref, validation_status | Gold set/benchmark, risultati, approvazione, limiti |
| lineage, dependencies | Definizioni sorgenti, tema/asse/modello versionati, snapshot e derivazioni |

Esempio puramente illustrativo: «associazione tra immigrazione e criminalità» non equivale a «razzismo». Una possibile definizione richiede una proposizione che associ persone migranti o immigrazione a criminalità/rischio di sicurezza, distingue citazione, negazione, contestazione e posizione propria; include evidence span, target e reason code. Misura proposta: share tra post sul tema validamente annotati e coverage. Per essere pubblicata come confronto di prevalenza richiede valutazione e protocollo.

### 12.2 Flusso di nuova categoria on demand

1. L'utente formula domanda o estende un preset; l'AI risolve ambiguità e propone una Semantic Definition in forma leggibile.
2. Anteprima di esempi e controesempi dal corpus con fonte; si può modificare definizione, target, unità, soglia e popolazione.
3. Congelare definizione/versione. Distinguere ricerca di esempi candidati, classificazione di campione, classificazione esaustiva e calcolo statistico.
4. Eseguire job su unità eleggibili con coverage e costo; salvare input, output strutturati, stato unknown/astensione, evidenza, modello/versione, errori e hash.
5. Presentare risultati esplorativi (metadati espliciti) e proporre revisione/validazione; se l'analisi è salvata, è ripetibile nella misura in cui sono congelati annotazioni, query e snapshot.
6. Promozione a preset riusabile dopo revisione; promozione a misura validata **solo** dopo verifica adeguata al task. Modificare un preset genera una versione distinta o un fork.
7. Una richiesta libera che non ha ancora un criterio computabile rimane domanda qualitativa o ipotesi, non un indice numerico.

### 12.3 Stati di affidabilità (confermati)

I cinque stati sono badge/assi complementari, non una scala lineare che confonda qualità del classificatore con revisione editoriale.

| Stato/label | Significato |
|---|---|
| Esplorativo | Pattern, cluster, ipotesi o annotazioni nuove non validate |
| Calcolato | Aggregato deterministico ripetibile sui dati e annotazioni dichiarate; non implica validità delle etichette |
| Da verificare | Ambiguità, output probabilistico, claim o interpretazione non confermata |
| Validato | Metodo/annotazioni valutati sul dominio e popolazione pertinenti, entro i limiti documentati |
| Revisionato | Evidenza controllata manualmente per il contesto di pubblicazione |

Si può avere «calcolato + esplorativo» o «validato + da verificare» per un caso individuale incerto. Una revisione di poche citazioni non valida una misura quantitativa su tutto il corpus. Per pubblicazione di confronti inferenziali, serve misura validata e revisione del dossier. Le analisi esplorative condivise devono essere visibilmente etichettate e non presentate come stime di prevalenza affidabili.

### 12.4 Composizione semantica

- Preset di default usabili subito come definizioni candidate, poi estendibili. Un preset non è automaticamente una misura validata.
- AND/OR/NOT applicabili solo con logica esplicita e gestione unknown a tre valori; negazione di un'etichetta non osservata non è prova dell'opposto.
- Distinguere combinazione di caratteristiche sullo stesso span, sulla stessa affermazione o sullo stesso post, e co-presenza aggregata. Non moltiplicare righe con join multilabel.
- Tema + stance + frame + emozione + relazione narrativa possono essere incrociati e aggregati in un'unica AnalysisSpec.
- I confronti sono effettuati sulla stessa versione, modello/procedura, popolazione eleggibile e unità/denominatore. Confronti intermodello sono esperimenti separati, non mescolare score.
- Accesso avanzato a definizione e parametri; modalità semplice propone default, non nasconde le scelte con effetti sostanziali.

## 13. Ambiti confermati: catalogo iniziale completo

Il promotore ha confermato tutti i quindici fenomeni. La tabella indica il costrutto principale, non un verdetto o una classificazione assoluta della persona.

| Fenomeno | Evidenza e procedura iniziale |
|---|---|
| Ideologia e posizioni pubbliche | Proposizioni, stance, assi semantici ancorati; copertura e incertezza |
| Razzismo e xenofobia | Target, meccanismi discriminatori, evidence span e contesto |
| Fascismo e autoritarismo | Preset distinti e contestualizzati (§16) |
| Omofobia e transfobia | Espressioni/posizioni riferite a orientamento/genere, target, contesto |
| Classismo e disuguaglianze | Frame economico/sociale, svalutazione esplicita e stance su policy |
| Sessismo e misoginia | Stereotipi/esclusione/retorica a target definito |
| Populismo e demagogia | Contrapposizione popolo-élite, rivendicazione di rappresentanza esclusiva, appelli e argomentazioni; etichette separate |
| Polarizzazione | Distanza di stance, ostilità, distanza/convergenza semantica, segregazione tematica |
| Propaganda e manipolazione retorica | Tecniche retoriche osservabili; non dedurre intento manipolativo da sola frequenza |
| Contraddizioni e incoerenze | Claim, proposizioni, condizioni, confronto temporale/cross-actor, verifica |
| Agenda setting e omissioni | Quota di attenzione relativa, assenza osservata e baseline comparabile |
| Framing mediatico | Frame dei messaggi politici Instagram; un confronto con media richiede fonti esterne identificate |
| Disinformazione | Claim verificabili, fonti indipendenti, stato fact-check; intento non inferito |
| Convergenze tra forze politiche | Similarità tematica, narrativa, retorica e stance misurate separatamente |
| Rapporto tra politici e pubblico | Reazioni aggregate, associazioni tra linguaggio del post e commenti |

Confronti tra schieramenti e contraddizioni all'interno di uno schieramento sono entrambi prioritari. Consentire confronti politici, partitici e di coalizione e dinamiche temporali sullo stesso fenomeno. Non confondere «convergenza» con alleanza intenzionale: una vicinanza semantica o di posizione è una relazione misurata con specifiche condizioni.

### 13.1 Agenda setting e omissioni osservabili

Per tema T e gruppo g, misurare sia numero di post con T, sia quota sul corpus eleggibile, sia eventuale proporzione di frasi/claim dedicati a T (diversa dal volume di post). Distribuzione temi multilabel, trend mensile e confronti di attenzione relativa; denominatore e coverage sono parte del dato. Confrontare esempi come sicurezza, morti sul lavoro, povertà, crisi climatica. Se una fonte esterna definisce un evento o una priorità osservabile (es. serie statistica ufficiale), registrarla separatamente con periodo e fonte. Non costruire un benchmark di «attenzione dovuta» senza criterio dichiarato.

Assenza osservata = nessuna annotazione positiva nei documenti eleggibili effettivamente valutati, mostrando unknown e copertura. Non significa che l'attore non abbia mai parlato del tema, che l'omissione sia intenzionale o che il tema sia irrilevante. Confronti su attori poco attivi o periodi scarsamente raccolti richiedono prudenza. Analisi di salienza: frequenza, persistenza, priorità relative, variazioni prima/dopo evento, divergenza tra temi dei politici e dei commenti.

### 13.2 Disinformazione e claim verification

Separare proposizioni empiricamente verificabili, opinioni, promesse, previsioni, metafore e affermazioni ambigue. Per i claim fattuali:
1. Estrarre citazione letteraria, soggetto, data, contesto, unità, grandezza, scope e fonte richiamata.
2. Recuperare fonti primarie e secondarie indipendenti, contemporanee o pertinenti. Deep Research web permette consultazione di materiale pubblico esterno come evidenza separata, non modifica automaticamente il corpus Instagram.
3. Controllare compatibilità di definizioni, periodo, unità e contesto; identificare source conflict e dati mancanti.
4. Stati: non verificabile, da verificare, supportato dalle fonti consultate, contraddetto, parzialmente supportato/contesto mancante, inconcludente. Distinguere fonte che riporta la dichiarazione da fonte che ne prova il contenuto.
5. Review umana obbligatoria prima di attribuzioni pubbliche di falsità, manipolazione o disinformazione a un soggetto. Non inferire volontà di inganno dalla sola inesattezza; distinguere errore/falsità e intenzione non documentata.

## 14. Rappresentazione semantica strutturata di affermazioni e temi

### 14.1 Granularità da supportare

Tutti i livelli confermati: coalizione → partito → politico/account → post/revisione → frase → claim/proposizione → concetto/termine. Commento e frase/claim nel commento sono unità separate; il pubblico è osservato in aggregato. I livelli politici sono raggruppamenti relazionali, non documenti da classificare come se fossero una singola frase. L'aggregazione va dichiarata. La stessa unità può appartenere a più temi e a più categorie.

### 14.2 Claim atomici, relazioni e tracciabilità

L'estrazione automatica delle affermazioni è confermata. Una claim representation logica conserva:
- source_unit_id, source_revision, offset/span e citazione esatta; eventuali più span se claim distribuito.
- parlante effettivo, soggetto grammaticale, target, predicato/relazione, oggetto; distinguere autore, speaker citato e persona menzionata.
- proposizione normalizzata (non nuova dichiarazione attribuita), tipo (fattuale, normativo, promessa, valutazione, accusa, ipotesi, citazione, altro/incerto), modalità/negazione, condizioni, data e riferimento temporale.
- posizione sul target/proposizione, frame e relazioni narrative, quando applicabili, ciascuna con prova e stato.
- derivation/model/run/version, confidence dichiarata e astensione; annotazione giudicabile, non ricostruzione delle intenzioni private.

Claim extraction può generare errori e più claim per frase; verificare span e preservare unità proprietaria. Una deduzione inferita dal modello si etichetta come inferenza, non citazione. Non assegnare stance a un parlante solo per aver menzionato una proposizione. Normalizzazione e canonicalizzazione dei claim preservano qualificazioni e condizioni.

### 14.3 Topic discovery ibrido: cluster, gerarchia e grafo (confermato)

Il tema è un oggetto semantico versionato con descrizione, esempi positivi/negativi, concetti, definizione di membership, relazioni, metodo e annotazioni. L'utente può visualizzare ed esplorare contemporaneamente:
- Cluster indipendenti (struttura emergente): raggruppamento di unità in embedding space, parametri fissati, outlier e rappresentanti reali.
- Gerarchia di temi e sottotemi: manuale o proposta AI, parent/child versionata; non assumere che la gerarchia sia l'unica rappresentazione possibile.
- Grafo semantico: nodi concetti/temi/documenti/claim e archi tipizzati (co-occorrenza, similarità, relazione estratta, inclusione, contrasto), con peso e provenienza. Un arco di similarità non implica identità concettuale, supporto o causalità.
- Topic libero top-down: l'utente crea descrizione e/o esempi, l'AI propone espansione, esclusioni, subtopic e collegamenti. Approvazione delle modifiche produce nuova versione.

Candidati tecnici per benchmark, non scelta definitiva: clustering su embeddings (HDBSCAN, k-means/spherical k-means, gerarchico), graph/community discovery, topic model ibrido; UMAP/PCA per visualizzazione. La proiezione 2D non è misura di distanza scientifica affidabile da sola; confrontare nel vettore originario o con metrica dichiarata. Misurare stabilità a seed/parametri, interpretabilità da esempi, qualità membership e coverage; evitare cherry-picking. Clustering non forza assegnazione a tutti; multi-label ottenuto tramite assegnazione esplicita (non equiparare cluster hard label a tema univoco). Seguire drift temporale e usare baseline comune quando si comparano periodi.

### 14.4 Concetti politici e differenze di significato

Confrontare «libertà», «famiglia», «sicurezza», «popolo», «giustizia» e concetti custom per gruppi/tempi. Metodi: concordanze e contesti, collocazioni/PMI con soglia supporto, distribuzione topic/frame per contesto, vicini semantici, clustering dei contesti di occorrenza, estrazione di definizioni o proposizioni. Distinguere termine lessicale da concetto (sinonimia, polisemia, uso citato) e controllare frequenza/argomenti. L'eventuale distanza tra rappresentazioni di contesti è differenza d'uso osservata, non «vera intenzione». Mostrare esempi rappresentativi e controesempi.

## 15. Stance e assi ideologici semantici personalizzabili

### 15.1 Proposizioni specifiche come unità fondamentale

Confermati sia cataloghi di proposizioni definiti da redazione/utente, sia proposizioni suggerite automaticamente dal corpus e selezionabili. Una proposition_definition include soggetto/target, azione o policy, direzione, condizioni, periodo, esempi/controesempi e versione. Proposizioni estratte sono candidate finché non normalizzate/riviste. Esempi: «introdurre un salario minimo legale»; «aumentare le spese militari», non generica stance «economia» o «guerra».

Valutare favorevole, contraria, mista/condizionata, non espressa, incerta, non pertinente; target specifico e posizione espressa dal parlante, con span. Distinguere stance di una claim da distribuzione di stance in un post; per aggregare post multi-claim dichiarare regola (es. mixed se posizioni incompatibili sul medesimo target, multi-label altrimenti). Mai interpretare non espressa o unknown come neutralità ideologica. La posizione aggregata per partito è quella documentata nell'universo attribuito al partito, con ufficiale/affiliati distinto.

### 15.2 Assi di default (tutti confermati, estendibili)

1. Intervento economico ↔ liberismo.
2. Redistribuzione ↔ riduzione della redistribuzione.
3. Universalismo ↔ nazionalismo.
4. Apertura ↔ restrizione migratoria.
5. Estensione ↔ restrizione dei diritti civili.
6. Garantismo ↔ inasprimento punitivo.
7. Ambientalismo ↔ produttivismo.
8. Pluralismo ↔ autoritarismo.
9. Integrazione europea ↔ sovranismo.
10. Pacifismo ↔ interventismo militare.

Sono preset semantici, non presupposti che tutti i fenomeni siano bipolarmente esclusivi. Possono essere multidimensionali, parzialmente sovrapposti, contestati o non supportati dai dati. L'utente può creare assi custom, con poli definiti, concetti e proposizioni di ancoraggio, contesti, regole di orientamento, esempi e versione. Se i poli non sono realmente contrari, usare due misure indipendenti o un piano a più dimensioni.

### 15.3 Misurazione proposta degli assi

Metodo principale: composizione di stance su proposizioni ancorate e validate per asse, con peso e direzione dichiarati. Possibile codifica discreta +1/-1 per stance chiare; mista come categoria distinta o regola esplicita; unknown/non pertinente non contribuiscono. Aggregare con peso per post/attore o altra unità dichiarata; mostrare contributi per proposizione, coverage, distribuzioni, dissenso interno ed esempi. Non equiparare 0 da media di posizioni contrastanti a neutralità. Se n è insufficiente, asse non stimabile.

Metodo esplorativo alternativo: proiezione nel vettore rispetto a centroidi di esempi ancorati ai due poli (es. differenza di similarità coseno) con spazio fisso e centratura dichiarata. Non basta per inferire stance/ideologia; temi identici con polarità opposta possono essere vicini. Calibrare e confrontare con gold stance e analisi di sensibilità prima di validare. Nessuna coordinata ideologica sintetica basata sul solo embedding di un politico.

Visualizzazioni: asse con distribuzione e n, heatmap proposition × attore, profilo multi-asse, differenza tra gruppi e trend per periodo, drill-down fonti. I grafici distinguono campioni piccoli/non stimabili da valori centrali e mostrano la versione del mapping.

## 16. Preset semantici estendibili: narratività, frame, retorica, discriminazione, autoritarismo e bias

### 16.1 Frame iniziali tutti confermati

Securitario, umanitario, economico, identitario, nazionalista, morale, religioso, sovranista, diritti individuali, diritti collettivi, conflitto sociale, conflitto di classe, ordine pubblico, emergenza, responsabilità e colpevolizzazione, vittimizzazione, minaccia culturale. Ogni frame ha codebook e relazioni sovrapponibili; «securitario» non coincide necessariamente con «ordine pubblico» e «nazionalista» non equivale a «fascista». Preset generali estendibili al tema e alla domanda. Usare multilabel, evidence span e copertura, non presenza di singola parola.

### 16.2 Narrazioni strutturate (priorità esplicita)

| Slot | Annotazione |
|---|---|
| Problema | Qual è la situazione rappresentata come problematica? |
| Causa | Quale meccanismo o evento è indicato come origine? |
| Responsabile | A chi/che cosa sono attribuiti colpa o merito? |
| Vittima/beneficiario | Chi viene presentato come danneggiato/favorito? |
| Nemico/alleato | Chi viene costruito esplicitamente come minaccia/risorsa? |
| Soluzione | Quale azione o politica è proposta? |
| Valore | Quali principi, diritti o interessi sono invocati? |

Struttura narrativa come grafo di nodi testuali normalizzati collegati da relazioni estratte, multiple per post e opzionali. Non obbligare tutti gli slot: unknown/non espresso per quelli mancanti. Verificare che ogni ruolo/edge sia attribuito al parlante, non al classificatore. Esempio: «attore X associa problema P a responsabile R e propone soluzione S» con source span per edge; il grafo rappresenta il discorso, non attesta causalità reale. Aggregazione di ricorrenze narrative per gruppo/periodo, frame e target; denominatori e co-occorrenza dichiarati. Confronto di strutture narrative tramite frequenze di edge, configurazioni, catene/raggruppamenti e grafi; query semantiche custom e recovery delle fonti.

### 16.3 Retorica (preset confermati)

Capro espiatorio, omissione di contesto/citazione selettiva, falsa dicotomia, generalizzazione, appello alla paura, appello all'autorità, attacco personale, whataboutism, delegittimazione dell'avversario, noi-contro-loro, vittimismo politico, dichiarazioni contraddittorie, appello al senso comune. Rilevare schemi linguistici e argomentativi con definizione, span e contesto; distinguere strategia osservata da intenti, validità dell'argomento e falsità fattuale. Omissione di contesto o citazione selettiva richiede fonte esterna o contesto originale confrontabile, non semplice classificazione testuale. Applicare rilevatori di contraddizioni con revisione, non solo tonalità. Permettere preset ulteriori generati su richiesta.

### 16.4 Discriminazione — dimensione × meccanismo × target

Dimensioni confermate: etnica/nazionale, economica/sociale, sessuale/genere, religiosa, disabilità/abilismo, politica. Le dimensioni sono distinte e multilabel. I meccanismi confermati sono insulto, stereotipo, generalizzazione, colpevolizzazione collettiva, disumanizzazione, giustificazione dell'esclusione, proposta di trattamento discriminatorio, retorica implicita/dog whistle.

Annotazione logica: dimensione + meccanismo + gruppo/target richiamato nel testo (non caratteristica inferita di singoli utenti) + span + posizione rispetto al contenuto (afferma/cita/condanna/incerto) + contesto + stato. Rilevamento di dog whistle è particolarmente ambiguo: richiede fonti/contesti e revisione umana per conclusioni pubbliche, non dizionario rigido o auto-verdetto. Valutare anche severità solo se definita in codebook; non trasformare livelli di gravità, punteggi LLM o registri emotivi in misura di ideologia privata. Misura: quota dei testi/claim valutati con dimensione X/meccanismo Y e relativo coverage; drill-down su fonti; confronti controllati per tema/periodo. Classi rare, errori e significato delle parole vanno documentati.

### 16.5 Fascismo e autoritarismo (tutti i preset confermati)

Apologia o nostalgia esplicita del fascismo; nazionalismo radicale; culto del leader; legittimazione della violenza politica; delegittimazione dell'opposizione; attacchi al pluralismo democratico; retorica repressiva; gerarchizzazione esplicita dei gruppi sociali; antipluralismo; retorica dell'unità nazionale contro nemici interni. Per ciascuno, definire il criterio semantico e controesempi, target, contesto, evidenza diretta e review. Non equiparare automaticamente una categoria a un'altra, né tracciare un indice unico «fascismo» non validato. Uso editoriale di qualificazioni politiche esplicito e argomentato, distinto dall'osservazione. Valutare aree di sovrapposizione nei risultati, con i singoli componenti sempre consultabili. Nessuna soglia arbitraria per etichettare una persona.

### 16.6 Bias analizzabili (tutti confermati)

| Bias candidato | Metodo di osservazione |
|---|---|
| Selezione argomenti | Quote relative, distribuzioni temporali e universe di confronto |
| Trattamento asimmetrico di gruppi | Casi comparabili, frame/stance/target, denominatori |
| Standard differenziati su casi simili | Matching esplicito di scenario/condizioni, claim ed evidenze, review |
| Linguaggio verso gruppi | Meccanismo/target, associazioni e concordanze |
| Distribuzione colpa/merito | Edge narrativi di attribuzione, target e co-occorrenze |
| Selettività nell'uso di dati/evidenze | Fonti citate, contesto originale, confronto fonti alternative |
| Bias dei modelli AI | Prestazioni e missing/astensione per gruppo/tema, error analysis, counterfactual controllati |

Non dichiarare bias se le situazioni di confronto non sono comparabili o se la fonte di riferimento manca. Il termine bias indica un'asimmetria operazionalizzata o un limite di misurazione, non un movente. L'analisi della prospettiva editoriale è dichiarata; la valutazione modello/dati segue il protocollo di §4. I preset utente possono estendere il catalogo con baseline specifiche.

### 16.7 Polarizzazione e convergenze

Mantenere misure individuali: distanza semantica, distanza di stance, ostilità intergruppo, convergenza di frame/relazioni narrative e segregazione tematica. Per esempio: similarità coseno tra distribuzioni/centroidi comparabili come descrizione; distanza tra distribuzioni dei temi (es. Jensen-Shannon dopo definizione della distribuzione; multilabel normalizzato dichiarato); divergenze di stance sulle stesse proposizioni; quote di ostilità a target politico nei testi valutati. Annotare scala, spazio, criteri, supporto e CI/sensitivity se appropriati. Possibilità di composizione trasparente (§19), non un indicatore globale obbligatorio. Convergenze tra attori formalmente distanti vanno disaggregate per tipo: stessa agenda non implica sostegno reciproco o stessa stance.

### 16.8 Contraddizioni (tutte le famiglie confermate)

Actor nel tempo; actor/partito; partito al proprio interno; principi dichiarati/posizioni concrete; standard diversi in casi simili; parole/azioni documentate. Candidato relazionale con due o più claim, compatibilità di soggetto, oggetto, tempo, condizioni, fonte primaria e interpretazione di incompatibilità. Classi distinte: contraddizione logica candidata, cambiamento di posizione, tensione tra principi e proposta, asimmetria di standard, divergenza tra affiliati, inconcludente. Non attribuire incoerenza personale sulla base di soggetti distinti. Review dei casi pubblicati e possibilità di rigetto; query semantiche custom individuano ulteriori candidati, non sostituiscono verifica. Parole vs azioni solo con atti, voti o altre fonti adeguate recuperate separatamente dal database Instagram.

## 17. Sentiment, emozioni orientate al target e analisi del pubblico

### 17.1 Legacy e nuove annotazioni

Confermato preservare sentiment/hate speech/saliency NLP-POL come annotazioni legacy e confrontarli con nuovi modelli, senza riscrivere gli originali. Nel corpus auditato le probabilità sommano circa a 1; assenza di metadati/revisioni e metodo saliency limita interpretazione. Nuovi modelli nello stesso task richiedono comparabilità schema/target, calibrazione e valutazione; probabilità di modelli diversi non si confrontano direttamente se scale differenti. Non confondere saliency con motivo causale della previsione o parola discriminatoria.

Emozioni/preset confermati: paura, rabbia, disprezzo, indignazione, speranza, orgoglio, empatia, vittimismo, minaccia. Vittimismo e minaccia sono posture/appelli comunicativi, non emozioni psicologiche: tipo distinto nel registry. Annotare emozione espressa dal testo, postura/appello potenzialmente evocativo, target verso cui è orientato, autore/citazione, span e ambiguità. Non inferire emozioni effettivamente provate dal lettore o stato mentale del politico. Target di sentiment/emozione opzionale quando identificabile; un post può contenere più direzioni verso target diversi. Per sarcasmo/negazione/ambiguità, unknown o review.

### 17.2 Commenti: le nove analisi confermate, estendibili tramite preset

| Analisi | Come osservare | Limite |
|---|---|---|
| Sentiment sul messaggio | Annotazione orientata al testo/proposizione del post | Negatività verso tema ≠ dissenso verso autore |
| Consenso e dissenso | Stance verso claim esplicito o messaggio complessivo | Unknown quando target non identificabile |
| Linguaggio discriminatorio | Dimensione/meccanismo/target + contesto | Solo risultati aggregati pubblici |
| Polarizzazione | Ostilità, divergenze di stance e distribuzioni tematiche osservate | Non inferire affiliazione dei commentatori |
| Differenze temi post/commenti | Quote tema per sorgente, coverage e unità separate | Corpus/totali diversi |
| Amplificazione narrativa | Riutilizzo claim/frame/relazioni osservabili | Non coord. intenzionale o reach non osservata |
| Contestazione narrativa | Contestazione esplicita del claim/frame con span | Sarcasmo e negazione da gestire |
| Reazioni a tecniche retoriche | Associazioni tra categorie del post e distribuzione dei commenti | Confondenti; non effetto causale |
| Distanza semantica messaggio/reazioni | Distanza in spazio comune e coverage; distribuzione pre/post per tema | Similarità ≠ accordo; comment embedding incompleti |

Unità post→insieme commenti e commento, con confronto per-commento vs per-post, clustering e supporto. Esaminare per periodo/tema/attore del post e coverage della raccolta, non per ideologia presunta o categorie sensibili del singolo utente del pubblico. Non profilare persone comuni. Le reazioni sono campione osservato, non pubblico generale, reach, voti o effetti causali. Prima di analisi semantiche complete dei commenti correggere copertura bias potenziale (236.934 embedding, pari a 35,14% dei commenti nella baseline). UX pubblica aggregata, niente ricerca o esposizione di account privati; eventuali estratti redatti e revisionati secondo §9.

## 18. Pipeline ibrida multi-metodo (OpenAI cloud principalmente)

Confermati tutti e sei i metodi, selezionabili nella modalità avanzata compatibilmente con unità e task. Il modello non decide da solo cosa deve essere una misura: il registry valida prerequisiti e restituisce warning, non risultati fittizi.

| Metodo | Operazioni candidate | Input/output |
|---|---|---|
| Lessicale | Tokenizzazione, n-gram, concordanze, co-occorrenze, collocazioni, entity extraction | Conteggi/rate, span, contesto |
| Semantico | Retrieval ibrido, embeddings, topic discovery, similarità, clustering | Spazio/cluster/score e coverage |
| Classificazione | Stance, emozioni, frame, discorso discriminatorio, categorie custom | Label, target, evidenza, uncertainty |
| LLM extraction | Claim, proposizioni, narrazione, relazioni, schema semantico, triage anomalie | Output strutturato, source span, run |
| Rete | Grafi tipizzati concetti, attori, temi e claim, community, co-occorrenza | Edge, peso, provenance e layout dichiarati |
| Statistico | Aggregazioni, test, regressioni, time series, robustezza | Numeri deterministici, assumption/check, n e IC |

Pipeline logica:
1. Snapshot e QC → canonicalizzazione, dedup, timestamp e affiliazioni status → testo originale + versione normalizzata/segmentata con mapping offset.
2. Lessicale e embeddings → retrieval, cluster e candidate topics, evidence retrieval.
3. Segmentazione e claim extraction → unità/proposizioni e relazioni. Non fidarsi di auto-generated span senza risoluzione/verifica.
4. Annotazioni per task (legacy preservato, LLM cloud strutturato, modelli specializzati se appropriati) → validation, coverage, registry e run.
5. Composizione di analisi, grafi, metriche e risultati statistici → versioni.
6. Deep Research/discovery → ipotesi, ricerca interna ed esterna distinta, controevidenze, evidenze e revisione prima di pubblicare.

OpenAI API principalmente (conforme alla scelta prodotto), modelli e configurazioni da selezionare con benchmark e budget in Architecture. Possibili strumenti specializzati indipendenti dall'LLM per embedding, segmentazione, classificazione e extraction (se validati). Modelli cloud non accedono a raw username/commenti non redatti senza autorizzazione e verifica della policy. No segreti nei prompt o dati pubblicati. Prompt injection nei testi trattata come contenuto non fidato. Non far calcolare numeri liberamente al modello: definizione e strumenti controllati, risultati deterministici e citabili.

### 18.1 Embeddings a più granularità (tutti confermati)

Post completi, commenti, frasi, claim, keyphrase, concetti, descrizioni di temi, aggregati di politico/partito. Distinguere spazi/modelli, unit_type, revisione del testo, pooling, normalizzazione, istruzione/prompt e truncation. Per assi o query usare embeddings confrontabili nello stesso spazio. Centroidi per politico/partito: declared weighting, n, varianza/distribuzione, coverage e criterio; un baricentro non rappresenta una posizione ideologica, soprattutto se l'attore parla di molti temi. Prima di confronti usare finestre e universo comparabili; più spazi servono usi diversi, non devono essere concatenati senza validazione. Baseline MiniLM e almeno candidato moderno/API in benchmark (§5). Ricalcolo per unità variate e composizione versionata.

### 18.2 Precalcolo e on-demand (confermati)

- Batch: embedding, segmentazione, annotazioni stabili/default validate, coverage, catalogo di topic candidato, metriche frequenti. Conservare output immutabile con run ID.
- On demand: tema libero, proposizione, asse, categoria nuova, grafo specifico/metriche custom o estensione alla popolazione richiesta; definire unità, scope, modello/dataset version, costo, selezione e stato di validazione. Job parziale visibile; non confondere preview subset con corpus intero.
- Cache/riutilizzo: stesso snapshot, unit revisions, definition_version, model/run e parametri. Una modifica semantica cambia la chiave e invalida riuso improprio. Mantenere definizioni e risultati nel progetto; eventuale promozione a preset/annotazione globale richiede review e policy.
- Discovery periodica e manuale: usare metriche/pratiche validate quando disponibili, proporre segnali con baseline e robustezza; non pubblicare automaticamente un'ipotesi scoperta.

## 19. Statistica avanzata, metriche e indici componibili

Tutti i metodi avanzati proposti sono confermati come capacità desiderate per utente avanzato/agente investigativo, con gate per assunzioni e disponibilità dati. Non sono disponibili senza prerequisiti solo perché richiesti dal modello.

| Metodo | Caso d'uso appropriato e vincolo |
|---|---|
| Intervalli di confidenza / bootstrap | Stima oltre osservazione esatta, processo e unità resampling dichiarati; cluster post/attore |
| Test significatività | Ipotesi esplicita, confronti legittimi, assunzioni/potenza, correzione multiple comparisons |
| Effect size | Delta in punti percentuali, odds ratio o altro effetto con unità e supporto |
| Correlazioni | Associazione, possibili confondenti, non causalità |
| Regressioni | Outcome/feature e modello dichiarati, missing, diagnostica, covariate e plausibilità |
| Modelli multilivello | Annidamento commento→post→attore/partito, dipendenza temporale; adeguato numero gruppi |
| Serie temporali | Copertura e scala comuni, stagionalità/attività e timestamp validi |
| Change-point/anomaly | Baseline, supporto, errore e verifica; nessuna intenzione inferita |
| Sensitivity | Cambiare dedup, finestra, peso, soglia, definizione e annotation missing policy in scenari ripetibili |

I risultati del corpus congelato sono conteggi descrittivi; inferenza riguarda un processo/popolazione sotto ipotesi dichiarate. Campionamento ignoto limita generalizzazione. Correzione per molteplicità e test preregistrati/controlli holdout quando l'agente esplora molte ipotesi. Evitare p-hacking e uso di grafici come prova statistica. Non scegliere retroattivamente periodo o denominatore solo perché produce un risultato utile editorialmente.

### 19.1 Aggregazioni selezionabili ed estendibili

L'utente può selezionare modo di aggregazione e costruire definizioni aggiuntive compatibili, non cambiare un denominatore occultamente. Preset: per-post; per-attore (peso uguale), per-partito in aggregazioni di coalizione, per-claim, per-commento, per-post con commenti; normalizzazione su token per lessico; per-tempo/popolazione eleggibile. Dichiarare sempre unità, gerarchia, criterio di inclusion, peso, numerosità per gruppo, coverage e missing. Necessario supportare design-based/campioni stratificati quando documentati e impedire una pesatura con likes mancanti trattati come 0. Le quote multi-label non devono sommare artificialmente a 100%.

Esempio illustrativo: A ha 100 post con frame X su 1000, B 60 su 100. Per post = 160/1100 = 14,5%; per attore = media(10%,60%) = 35%. Entrambi veri per le rispettive definizioni, non intercambiabili.

### 19.2 MetricDefinition (contratto logico)

metric_id/version, label/descrizione, unit e universe, numerator/denominator o formula, input measure/definition_versions, grouping e weighting, missing/zero rules, normalization, support min, inference/assumptions, output_unit e range, validazione, provenance. L'utente può comporre metriche/indici da ingredienti disponibili, creando formule versionate e ispezionabili; registrare il risultato non implica approvazione scientifica. Proposta implementativa: expression grammar controllata con operazioni/funzioni consentite, controlli dimensione/range, safe divide, nessuna esecuzione codice arbitrario. L'LLM propone formule e spiega denominatore; l'engine valida, compila ed esegue.

### 19.3 Indici compositi espliciti (confermati)

Separare ingredienti misurabili, direzione e scala, normalizzazione comune, pesi, policy missing, correlazione/ridondanza, incertezza e versione. Esempio **illustrativo non validato**: indice I = somma(w_i * s_i) / somma(w_i), con componenti normalizzate su range dichiarato orientate nella stessa direzione. Non utilizzare componente assente come 0, non rinormalizzare pesi su sottogruppi senza dichiararlo (può alterare comparabilità); score non stimabile se coverage insufficiente, oppure scenario alternativo esplicito. Ogni indice mostra componenti, punteggi e peso, distribuzione, sensitivity a pesi/normalizzazioni e accesso ai dati. Indici custom sono esplorativi finché non valutati, nessun indice personale di «razzismo/fascismo/omofobia» opaco o privato. Mantenere sempre le misure individuali. Un indice editorialmente scelto può essere discusso come convenzione, mai presentato come verità oggettiva.

## 20. Metodologia in pratica: percorsi investigativi

### Esempio A — agenda setting e frame sicurezza/immigrazione
Domanda → universo dei post 2025 con affiliazioni note/proxy dichiarate → topic security, migration, lavoro/povertà/clima con versioni → quote su eleggibili e per attore → frame nei post pertinenti con coverage → grafici sincronizzati, esempi contrari → sensibilità temporale e dedup → interpretazione limitata al corpus. Non dedurre intenzione dall'assenza.

### Esempio B — analisi semantica di un concetto
Definire concetto «libertà», disambiguare contesti e citazioni; retrieval lessicale/semantico produce esempi per discovery → costruire insieme ripetibile/validato → estrarre frame, target e stance → confronto per attore/partito con bilanciamento e distribuzioni → fonti originali. Similarità dei concetti non prova accordo politico.

### Esempio C — Deep Research su contraddizioni
Ricerca claim → proposizioni, condizioni, tempo e parlante → retrieval di possibili claim incompatibili → revisione span e contesto → consultare eventuali fonti web ufficiali separate da NLP-POL → classifica candidato vs cambio posizione vs inconcludente → dossier con controevidenze e risultato revisionato. Nessuna citazione sintetica come prova.

### Esempio D — associazione post e commenti
Selezione posta/popolazione → frame validato o stato esplorativo → distribuzioni aggregate commenti, stance e target → confronto per tema, periodo e autore → bootstrap cluster se appropriato, sensitivity missing/coverage → conclusione associativa non causale. Nessun profiling delle persone che commentano.

## 21. Registro decisioni metodologiche dopo 36 risposte

| ID | Conferma |
|---|---|
| M01 | Tutti i 15 fenomeni in §13, agenda/omissioni e confronti intra/inter schieramento |
| M02 | Tutti i livelli di unità e claim extraction |
| M03 | Cluster, gerarchia e grafo contemporanei, topic multilabel, analisi concetti |
| M04 | Assi ideologici semantici custom; partire da stance su proposizioni specifiche; cataloghi manuali e automatici |
| M05 | Tutti i frame e narrazioni strutturate |
| M06 | Tutti i preset retorici, dimensioni/meccanismi discriminatori, autoritarismo/fascismo |
| M07 | Legacy preservato e benchmark con nuovi modelli; emozioni e target quando possibile |
| M08 | Tutti i bias proposti, misure individuali e compositi espliciti; contraddizioni/convergenze custom |
| M09 | Nove analisi aggregate commenti e associazioni politico-pubblico |
| M10 | Sei metodi multi-metodo, embedding multi-granularità, pipeline ibrida principalmente OpenAI API |
| M11 | Annotazioni precalcolate e on-demand, aggregazioni selezionabili/estendibili |
| M12 | Statistica avanzata per utenti/AI, metriche e indici personalizzati |
| M13 | Validazione umana e automatica complementare, stati di affidabilità distinti |
| M14 | Metodologia dinamica, versionata, customizzabile e riusabile |

Accordo generale confermato; quantità di annotazione umana, benchmark, soglie, hardware, provider/modelli/revisioni, codebook completo di ogni preset e staffing rimangono da dimensionare. La validazione umana viene interpretata come revisione campioni, gold set multi-annotatore e feedback controllato (risorse non ancora assegnate). Feedback utente non è automaticamente ground truth. Nulla è stato eseguito o validato sperimentalmente in questa fase.

## 22. Conseguenze per Data Model e Architecture

**Data Model** deve rappresentare versioni di definizioni semantiche, taxonomy/cluster/graph, unità/claim/proposizioni, annotazioni strutturate, target/relation/stance/frame, evidence span, assi/anchor, metric registry, aggregations/weights, run status, evaluation, source lineage e oggetti investigativi. Non una colonna per ogni possibile categoria; evitare enum chiusi. Vincoli e capacità di query efficienti dovranno preservare granularità e provenienza.

**Architecture** deve supportare compiler di analisi deterministiche, registry di preset e metriche, job on demand/batch con budget, modelli/API versionati, retrieval ibrido, strumenti per grafo e statistica, verifiche automatiche di span/citazioni, validation gate, cache per revisioni, integrazione Canvas, privacy e limiti pubblici. Non consentire codice arbitrario o query pericolose; elaborazioni avanzate attraverso primitive validate.

**Gate successivo:** riallineare schema dati alla metodologia prima di selezionare modelli/stack e iniziare sviluppo. Il catalogo è uno specification di ciò che si intende poter analizzare: non garantisce che l'attuale NLP-POL contenga già annotazioni appropriate o che tutti i task possano essere validati con un'unica pipeline.
