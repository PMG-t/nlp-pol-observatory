# Osservatorio NLP-POL — Data Model Specification

**Versione:** 1.0 · baseline logica consolidata dopo 36 risposte; schema fisico e DDL da definire in Architecture  
**Data:** 25 dicembre 2026  
**Riferimenti:** [PRODUCT.md](PRODUCT.md) v1.0 · [METHODOLOGY.md](METHODOLOGY.md) v1.0 · [ARCHITECTURE.md](ARCHITECTURE.md) (ancora v0.1, da riallineare)

## 1. Sorgenti e baseline verificata

Input iniziale:
- [NLP-POL core](https://huggingface.co/datasets/NLP-POL/instagram-political-communication-it)
- [NLP-POL embeddings](https://huggingface.co/datasets/NLP-POL/instagram-political-communication-it-embeddings)
- [API size core](https://datasets-server.huggingface.co/size?dataset=NLP-POL%2Finstagram-political-communication-it)
- [API size embeddings](https://datasets-server.huggingface.co/size?dataset=NLP-POL%2Finstagram-political-communication-it-embeddings)

Baseline dell'audit effettuato nella conversazione: tutte le tabelle centrali scaricate (363 profili, 73.585 post, 674.277 commenti); primo shard di ciascuna delle 11 tabelle derivate esaminato fisicamente; cardinalità totali Hugging Face API. L'audit precedente non ha registrato SHA esatti; questa baseline non è un manifest immutabile. Il primo ingest dovrà ripetere QC su revisioni pin e congelare gli hash.

| Tabella raw | Righe osservate/API | Granularità |
|---|---:|---|
| profiles | 363 | profilo |
| posts | 73.585 | record di post |
| comments | 674.277 | commento |
| post_keyphrases | 850.841 | keyphrase estratta |
| comment_keyphrases | 1.246.476 | keyphrase estratta |
| post_sentiment_saliency | 1.503.454 | termine saliente |
| post_hate_speech_saliency | 1.585.332 | termine saliente |
| comment_sentiment_saliency | 2.569.179 | termine saliente |
| comment_hate_speech_saliency | 2.549.295 | termine saliente |
| post_caption_embeddings | 73.585 | record caption / modello |
| post_sentence_embeddings | 396.485 | frase / modello |
| comment_embeddings | 236.934 | record commento / modello |
| post_keyphrase_embeddings | 850.841 | keyphrase / modello |
| comment_keyphrase_embeddings | 1.246.476 | keyphrase / modello |

Core: 11.052.802 righe, ~230 MB; embeddings: 2.804.321 righe, ~6,59 GB. Non confondere righe derivate con documenti indipendenti.

### Colonne sorgente e mapping essenziale

| Raw | Campi e semantica sorgente |
|---|---|
| profiles | _id, nome, instagram, x, partito, descriptions (lista), url_name, instagram_posts_count, dataset_version |
| posts | _id, uri, author (handle), datetime (timestamp naive), caption, topics (lista), sentiment_{positive,neutral,negative}, hate_speech_{acceptable,inappropriate,offensive,violent}, comments_ids_count, dataset_version |
| comments | _id, username, datetime, text, likes (nullable), post_info__id, post_info_author, post_info_datetime, gli stessi score, dataset_version |
| *keyphrases | post__id/comment__id, keyphrases_keyphrase, keyphrases_score, keyphrases_rank, dataset_version |
| *saliency | post__id/comment__id, {sentiment,hate_speech}_saliency_term, *_saliency_score, dataset_version |
| embeddings | post__id/comment__id, embedding_model, dataset_version, vettore list<float64>; campi specifici caption/sentence/keyphrase |
| post_sentence_embeddings | anche embeddings_sentences_sentence_idx e embeddings_sentences_sentence |
| *keyphrase_embeddings | anche keyphrases_keyphrase; nessun rank nella tabella embedding campionata |

I campi raw si preservano senza rinomina distruttiva. Terminologia topic originale in namespace legacy; non si assume equivalenza con nuova tassonomia.

## 2. Qualità osservata e trattamento

| Finding audit | Impatto | Trattamento iniziale |
|---|---|---|
| ID distinti in profiles/posts/comments | Buono, ma identità logica diversa da ID raw | Preservare PK raw, introdurre PK canoniche |
| 1.644 URL ripetuti oltre la prima occorrenza; 1.628 URL distinti duplicati, 3.272 righe coinvolte | Conteggi gonfiati; 1.080 gruppi con due caption diverse | Normalizzare URL/shortcode, policy dedup e osservazioni raw; nessuno storico editoriale caption richiesto |
| 117 commenti orfani rispetto a posts | Join perde record | Quarantena logica per analisi con post; report esclusioni |
| 148.340 commenti con timestamp post discordante (+1h/+2h) | Possibile timezone | Conservare entrambi; verificare fonte; audit di conversione |
| 6.856 commenti prima del timestamp della tabella posts (join) | Delta tempo inattendibile | Flag; escludere da latenza di risposta finché non chiarito |
| 236.934 commenti con likes null (35,14%) | Missing non casuale potenziale | NULL, mai convertire in 0; stratificazione missingness |
| 236.934 comment_embeddings | Copertura massima numerica 35,14%; primo shard esattamente associato a likes NULL nel relativo primo shard core | Verificare join completo e associazione; NON assumere copertura generale |
| 358 autori con post su 363 profili; 5 senza post | Popolazione non uniforme | Distinguere profili censiti e attivi |
| 90,2% post nel 2025; commenti ~77,2% nel 2025 | Tempo sbilanciato | Default pilot 2025, confronti per copertura e finestre comuni |
| Score sentiment/hate speech validi e somma ~1 sulle tabelle centrali | Probabilità del modello, non verità | Label legacy, provenance mancante esplicita |
| Vettori campionati 384D float64, MiniLM-L12-v2, non unit norm, float32 esatto nei campioni esaminati | Costi e retrieval | Verifica full before cast; nuovo spazio, normalizzazione dichiarata |
| Saliency campionata con somme circa 1; metodo non documentato | Alto rischio interpretativo | Indicatore legacy esplorativo, non prova del termine offensivo |

Date osservate: post da marzo 2017 al 2 gennaio 2026; commenti da agosto 2017 al 2 gennaio 2026. Non presumere aggiornamento successivo o completezza raccolta entro tali date. Un timestamp presente in Parquet non attesta timezone. Per snapshot pubblicabili, eventuali anomalie residue sono escluse dal calcolo pertinente o chiaramente riportate.


## 3. Modello logico confermato

**Ibrido:** tabelle tipizzate e relazioni esplicite per i dati di dominio, affiancate da registry estendibili di tipi, definizioni, annotazioni e relazioni. Non un EAV universale o un generico JSON senza contratti; non colonne nuove per ogni categoria analitica. Campi custom: namespace e schema convalidato, non sostituiscono le chiavi e i metadati indispensabili alla lineage.

### 3.1 Strati e confini

| Strato | Responsabilità |
|---|---|
| Raw | File sorgente immutabili, commit/path/checksum e metadata, area accesso ristretto |
| Canonical | Identità di dominio, periodi, contenuti, unità testuali, mapping raw, flag QC |
| Semantic registry | Tipi, definizioni, output schemas, relazioni, modelli e versioni |
| Semantic derived | Annotazioni, claim, proposizioni, topic membership, embeddings e relazioni prodotte |
| Analytics | Collezioni, metriche, aggregazioni, spec, risultati e viste analitiche |
| Evidence | Provenienza, fonte originale, excerpt/span, verifica e riferimenti a risultati |
| Investigation | Canvas locale, oggetti investigativi, viste documento/slide, progetti e export |
| Publication | Artefatti pubblicati selezionati/congelati, separati dal progetto privato |

Separare modello concettuale, modello logico e storage fisico. I documenti precedenti hanno proposto Parquet/DuckDB, PostgreSQL, indice vettoriale e altro; questo Data Model non decide quale DB fisico debba implementare ogni tabella o relazione. Schema, cardinalità, regole e contratti precedono benchmarking e Architecture. Evitare di duplicare tutte le tabelle in tutti i motori; una sola fonte di verità per ogni oggetto.

### 3.2 Principi di identità

ID opachi, stabili, tipizzati per entità persistenti; UUID/ULID/hash da scegliere in Architecture. ID della sorgente conservato in mapping, non necessariamente ID canonico. Concetti distinti: entity_id (identità durevole), version_id o revision ID per oggetto versionabile, snapshot_id (perimetro immutabile), run_id (operazione), content_key/fingerprint (revisione osservata del testo per riuso), native external ID. Hash non è automaticamente prova d'identità semantica. Timestamp/periodi UTC verificati e interval bounds espliciti.

**Decisione utente:** nessun requisito di mantenere uno storico editoriale di caption/post modificati, né UI di versioni dei contenuti. Tuttavia servono raw snapshot immutabili e impronte del testo osservato, per evitare di associare annotazioni vecchie a un testo cambiato e per riprodurre le inchieste. Il modello non introduce un sottosistema di revisioni editoriali; mantiene record di osservazioni per fonte/snapshot e un riferimento alla rappresentazione canonica selezionata per ciascuno snapshot. Non azzerare o cancellare le copie raw solo per semplificare dedup.

## 4. Entity model & relazioni di dominio

Tipi iniziali confermati: persone politiche, partiti, coalizioni, gruppi parlamentari, istituzioni, eventi politici, paesi e territori. Tipi ulteriori (movimenti, organizzazioni, sindacati ecc.) possono essere definiti dinamicamente in futuro, non sono da popolare sistematicamente nell'MVP. Gli account social sono oggetti tecnici associabili all'attore, distinti dall'identità politica. Non si crea un profilo politico, un'entità pubblica esplorabile o una classificazione di persone comuni che commentano.

```mermaid
erDiagram
  DOMAIN_ENTITY ||--o{ ACCOUNT : controls
  DOMAIN_ENTITY ||--o{ DOMAIN_RELATION : source
  DOMAIN_ENTITY ||--o{ DOMAIN_RELATION : target
  ENTITY_TYPE ||--o{ DOMAIN_ENTITY : types
  ACCOUNT ||--o{ CONTENT : publishes
  CONTENT ||--o{ CONTENT_OBSERVATION : observed_as
  CONTENT o|--o{ CONTENT : parent_of
  SNAPSHOT ||--o{ SNAPSHOT_CONTENT : includes
  CONTENT_OBSERVATION ||--o{ SNAPSHOT_CONTENT : selects
  CONTENT_OBSERVATION ||--o{ SEMANTIC_UNIT : contains
  SEMANTIC_UNIT ||--o{ ANNOTATION : labelled
  SEMANTIC_UNIT ||--o{ CLAIM : supports
  CLAIM ||--o{ PROPOSITION_LINK : expresses
  PROPOSITION ||--o{ PROPOSITION_LINK : normalized_as
  DOMAIN_RELATION ||--o{ RELATION_EVIDENCE : supported_by
```

Per commenti, account_id dell'autore comune rimane assente nella vista di dominio pubblica; il legame al post è consentito e le statistiche aggregate sono attribuite al contesto del post, non all'ideologia del commentatore.

### 4.1 Schema logico (grana, chiavi e attributi)

| Oggetto | PK / cardinalità | Attributi e vincoli |
|---|---|---|
| entity_type | type_id + version | name, description, parent_type nullable, attribute_schema, allowed relations, policy, status |
| domain_entity | entity_id | type_id, name, external_ids nullable, status, canonical_ref, coverage/provenance |
| person_detail | entity_id 0..1:1 | dati biografici pubblici verificati, ruoli, descrizioni, source refs |
| party_detail | entity_id 0..1:1 | denominazione, alias, identificatori ufficiali se noti |
| coalition/group/institution_detail | entity_id 0..1:1 | subtype/properties tipizzati; appartenenza via relazioni temporali |
| event_detail | entity_id 0..1:1 | event_date/range, luogo, timezone/status, source, confidence; evento dedotto ≠ verificato |
| territory_detail | entity_id 0..1:1 | codice e gerarchia territoriale documentati; niente geolocalizzazione individui |
| domain_property | property_id, entity_id 1:N | property_type/version, value typed, valid_from/to nullable, provenance; per estensioni non core |
| domain_alias | alias_id, entity_id 1:N | alias, lingua, valid period, source, disambiguation |
| account | account_id, owner_entity_id 0..1:N | platform, platform_account_id nullable, account_kind, identity status |
| account_handle | handle_id, account 1:N | handle, valid_from/to nullable, observed_at, evidence_ref, confidence/status |
| domain_relation | relation_id, entity source N:1 + target N:1 | relation_type_version, valid_from/to nullable, observed_at, status, evidence/extra |
| relation_evidence | relation_id+evidence_id (N:M) | ruolo supporta/contesta/contestualizza, confidence nullable |

Relazioni di dominio iniziali proposte: appartiene a partito, membro di gruppo, componente coalizione, ricopre ruolo/in istituzione, affiliazione temporale, evento riguarda entità, territorio parte di territorio. Definire direzione e cardinalità per tipo: più ruoli o appartenenze valide possono coesistere. Per party_at_post, resolver temporale basato su intervalli [valid_from, valid_to), con precisione nota o unknown; overlapping/ambiguous non assegna arbitrariamente un solo partito. Se si dispone solo dell'affiliazione registrata nello snapshot, esporre proxy esplicita, non retrodatazione. Membro ≠ portavoce ufficiale. Account ufficiale party e profilo individuale distinti.

## 5. Content e unità semantiche

### 5.1 Modello Content generico confermato

| Oggetto | PK / cardinalità | Campi essenziali |
|---|---|---|
| content_type | content_type_id + version | post/comment/article/transcript/document futuro, schema subtype, policy |
| content | content_id | content_type_id, platform/source_id, canonical URI nullable, platform_content_id nullable, account_id nullable, parent_content_id nullable, identity_confidence |
| content_observation | observation_id | content_id, source_file_id/row_ref, raw_content_id, raw_datetime, timestamp_utc nullable, time_status, observed_at nullable, text_restricted_ref o testo autorizzato, redacted_text_ref, language nullable, raw_meta_ref, text_hash, metadata_hash |
| post_observation_detail | observation_id 0..1:1 | caption, topics legacy, source comments_ids_count e riferimenti raw |
| comment_observation_detail | observation_id 0..1:1 | raw_parent_post_id, likes nullable, post_info_author/time raw, optional restricted pseudonym ref se autorizzato |
| snapshot_content | snapshot_id + content_id + selection_policy_version | observation_id, selection_status, flags; al massimo una selezione canonica per policy |
| raw_content_mapping | snapshot_id + source + raw_content_id | content_id, observation_id, identity/QC status |
| semantic_unit_type | unit_type_id + version | full_content, sentence, claim_span, keyphrase, concept/context, description future |
| semantic_unit | unit_id | parent_observation_id o semantic subject ref, unit_type_version, parent_unit_id nullable, text_hash, text_ref, span/coordinate space, index/rank nullable, normalization/segmenter run, status |

Post e commenti sottotipi tipizzati: raw campi preservati, campi comuni interrogabili via Content/ContentObservation, dettagli specifici non obbligatori per altri tipi. Relazione padre: post 1:N commenti; commento 0..1 parent valido (0 se orfano), future reply support solo se fonte lo documenta. Article/transcript sono estensione schema, non ingest sistematico MVP.

Per una SemanticUnit: riferimento a osservazione testuale oppure oggetto semantico (es. descrizione tema), non due parent proprietari incompatibili. Un post ha 1..N unità, una frase 0..N claim span o unità figli; una claim può avere più span in un testo. Offsets in schema esplicito (testo raw o redatto/normalizzato e mapping alla fonte; unità di offset documentata). Testo normalizzato non sovrascrive l'originale. Termini e concetti non sono automaticamente spans; memorizzare tipo/extraction/relazione. L'annotazione opera sulla granularità compatibile, non su un aggregato che non rappresenta una singola dichiarazione.

### 5.2 Identità post, dedup e assenza di revisioni editoriali

- Content ID canonico: platform + shortcode/ID nativo verificato, fallback URI normalizzato o mapping raw con confidence. Conservare URI originale.
- Snapshot content seleziona un'osservazione per post canonico. Record differenti con identico testo e stessa identità: dedup logico; differenze di caption: raw conservati e conflitto documentato, non revision timeline editoriale; scegliere una rappresentazione solo con regola dichiarata e supporto. Conflitto irrisolto: status ambiguous, esclusione delle metriche sensibili al testo o sensitivity esplicita.
- Nuovi dati attesi principalmente append: ingest nuove identità e nuovi derivati. Se upstream modifica un testo già noto, nuova osservazione/hash in nuovo snapshot, nessun overwrite dei vecchi risultati. Non occorre presentare all'utente tutte le revisioni di Instagram.
- I 117 orfani osservati restano raw e nel report QC, esclusi dai join stretti. Correzioni future supportate tramite nuovo snapshot.
- Keyphrase join: parent raw ID + keyphrase + modello, verificare collisioni, usare rank/ID derivato se necessario; non assumere univocità su tutto il dataset sulla base del primo shard.

## 6. Semantic registry: definizioni dinamiche e composizione

### 6.1 Definizioni e versioni (confermate tutte le tipologie)

Una SemanticDefinition è l'identità di un concetto/task/preset riusabile; una SemanticDefinitionVersion è una specifica immutabile eseguibile o esplorabile. Ogni definizione riferisce un tipo estendibile e uno schema di risultato. Sono ammessi topic, frame, emozione, stance, proposizione, concetto, discriminazione, retorica, bias, fenomeno, relazione narrativa, asse ideologico, categorie e composti custom.

| Oggetto | PK / cardinalità | Attributi |
|---|---|---|
| semantic_definition_type | type_id+version | name, task_family, allowed_unit_types, allowed outputs, schema |
| semantic_definition | definition_id | type_id, namespace, origin preset/AI/user/community, visibility, owner_scope (nessun tracking persona visitatrice), status |
| semantic_definition_version | definition_id + version_id | name, description, operational_definition, inclusion/exclusion, positive/negative examples, unit_spec, target_ref/spec, output_schema_id, annotation_prompt_ref, model_constraints/ref, validation_status, source/evidence, dependency_hash, forked_from nullable, created_at |
| definition_example | version_id + example_id | class/positive/negative/ambiguous, text/span o synthetic esplicito, evidence_ref nullable |
| definition_component | composite_version_id + node_id | expression tree: operand version, operator, scope, position, parameters, unknown policy |
| definition_relation | relation_id, source_version 1:N + target_version 1:N | relation_type_version, attrs, strength nullable, evidence, status |
| definition_evaluation | evaluation_id, version 1:N | goldset_version, task/metrics, run, reviewer/status, limitations |
| output_schema | schema_id + schema_version | type, JSON schema/typed fields, range/unit/allowed labels, validation rules |

I campi richiesti in discovery sono tutti inclusi: nome, descrizione, tipo, definizione operativa, esempi positivi/negativi, inclusione/esclusione, unità, target, struttura output, prompt, modello, stato validazione, versione, fonte/origine e relazioni. Modello/prompt nel registry indicano configurazione prevista/compatibilità; il run registra l'esecutore effettivo. Tipo e output sono estendibili, con schema convalidato e versionato; tipi nuovi non ricevono automaticamente operatori statistici incompatibili.

Visibility/scope confermati: preset ufficiale centrale, definizione personale nel progetto locale, temporanea proposta dall'AI, community pubblicata/importabile. Definizioni locali o temporanee possono essere inviate al servizio come spec immutabile per analisi on-demand senza copiarle nel catalogo ufficiale. Può essere pubblicata/importata una specifica separata, non l'intero workspace. Fork mantiene origine e versione; modifica crea nuova version_id. Non sovrascrivere una versione referenziata da annotazioni o dossier.

### 6.2 Relazioni semantiche tipizzate ed estendibili

Preset confermati tutti i 12: sottotipo di; parte di; sinonimo di; concettualmente simile a; associato a; contrasta semanticamente con; implica logicamente; specializzazione di; generalizzazione di; variante di; composto da; definizione derivata da. Consentire nuovi tipi custom con specifica delle proprietà, non solo stringhe arbitrarie.

| Oggetto | Attributi |
|---|---|
| relation_type_version | ID/version, name, description/semantics, allowed endpoint kinds/types, direction, symmetric/inverse/transitive flags dichiarati, cardinality constraint nullable, attribute_schema, evidence_requirement, validation_status |
| graph_node_ref | typed_kind + object_id + version_ref dove applicabile; ref risolvibile, non duplicato del contenuto |
| graph_relation | relation_id, source_ref, target_ref, relation_type_version, observed/valid time nullable, origin manual/model/calculated, strength/confidence nullable, evidence refs, run_id nullable, status, additional_attributes validati |

Un edge deve risolvere due endpoint esistenti o essere quarantinato come incompleto; riferimenti cross-snapshot espliciti. Relazioni tipizzate core rimangono in tabelle di dominio con constraint; il layer graph le proietta o referenzia, evitando due copie manualmente divergenti dello stesso fatto. Attributi extra custom opzionali (es. note, misura di supporto, unità) con schema/namespaced keys; non bypassare campi core. Distinguere similarità calcolata in embedding space, associazione/co-occorrenza, relazione testuale estratta, fatto verificato e inferenza logica. Simmetria e inverse dichiarate non autorizzano inferenze ulteriori; implica logicamente, equivalenza e contraddizione richiedono validazione/review adeguata. Vincoli per gerarchie acicliche (sottotipo/parent) e relazioni generiche che possono essere cicliche. Dedup di edge simmetrici/reciproci dove significato lo consente; per edge temporali e più evidenze non appiattire le condizioni.

Viste confermate: cluster, gerarchia, grafo concettuale, topic membership multilabel. Grafo non equivale a storage graph database: proiezione calcolabile da relazioni tipizzate. Cluster membership ha score/probability opzionale, outlier/unknown, parametri, run e version. Tema user/AI contiene definizione di membership, esempi e versione; query top-k non è insieme esaustivo. Relazioni tra concetti, claim e attori possono coesistere senza trasformare ogni proprietà in edge.

### 6.3 Composizione di definizioni

Composizione tramite expression tree strutturato, operand versionati, operatori AND/OR/NOT e condizioni compatibili, target e scope (stessa unità, stessa claim, stesso post, aggregato). Logica unknown esplicita: NOT unknown = unknown, non false; non espressa non implica contrario. Verificare che gli operand siano stati valutati sul medesimo universo o computabili. Prevenire cicli di dipendenze in definizioni composte; se input non disponibile, job calcola la parte mancante oppure restituisce insufficient data. Dipendenza hash incorpora version e parametri. Una composizione può riusare annotazioni compatibili; non riusa se testo, modello richiesto, target o definizione sono cambiati.

## 7. Annotazioni, claim, proposizioni e rappresentazioni strutturate

### 7.1 Annotation model (tutti gli output confermati)

```mermaid
erDiagram
  SEMANTIC_DEFINITION ||--o{ DEFINITION_VERSION : has
  DEFINITION_VERSION ||--o{ ANNOTATION_RUN : configured_for
  MODEL_VERSION ||--o{ ANNOTATION_RUN : executed_by
  SEMANTIC_UNIT ||--o{ ANNOTATION : target
  ANNOTATION_RUN ||--o{ ANNOTATION : produces
  ANNOTATION ||--o{ ANNOTATION_VALUE : holds
  ANNOTATION ||--o{ EVIDENCE_LINK : supported_by
  ANNOTATION ||--o{ ANNOTATION_REVIEW : reviewed
  OUTPUT_SCHEMA ||--o{ DEFINITION_VERSION : governs
  DEFINITION_VERSION ||--o{ DEFINITION_EVALUATION : validated_by
```

| Tabella | Grana / attributi |
|---|---|
| model | model_id, provider/name, task, license/retention metadata, status |
| model_version | model_version_id, model_id, revision/weights hash nullable (se provider non disponibile flag unpinned), tokenizer/dim/params, release, config hash |
| prompt_template_version | prompt_id/version, template, constraints, codebook/examples refs, prompt hash; nessun segreto |
| annotation_run | run_id, snapshot_id, definition_version, model_version, prompt_version, pipeline/preproc version, params_hash, scope_collection/version, coverage, cost/elapsed opzionali, status, validation_ref, created_at |
| annotation | annotation_id, unit_id, run_id, definition_version, target_ref/spec nullable, decision_status, confidence nullable, calibrated flag, short rationale nullable, context refs, source_hash, reviewer status, created_at |
| annotation_value | annotation_id + value_index/key, value_kind, scalar/label/bool/number/ordinal/text/ref/distribution/structured union, schema_version, label/target nullable, score nullable, units |
| annotation_evidence_link | annotation_id+evidence_id, role, target_class/field nullable |
| annotation_review | review_id, annotation_id, reviewer_scope, status accepted/corrected/rejected/uncertain, correction_ref nullable, reason, time |
| gold_set / gold_label | goldset_version, task/definition, unit refs, split/stratum, labels, annotator/adjudication refs, status |
| evaluation | evaluation_id, model/run/schema/definition version, goldset_version, per-label/subgroup metrics, support, limitations, approved_status |

**Output support confermato:**
- Booleano a tre stati (vero/falso/unknown), categorie esclusive, multilabel, ordinale e numerico tipizzato, unità/range dichiarati, testo breve, riferimento/relazione, struttura nidificata (es. problema/causa/soluzione), distribuzione sulle classi e vettore.
- Unknown/astensione/non pertinente/non espressa/missing distinti dai valori numerici 0 e false. Status dell'annotazione separato dal valore. Distribuzioni: cardinalità/range/somma verificate solo per classi mutuamente esclusive quando lo schema richiede normalizzazione.
- Per aggregazioni frequenti usare colonne/vista tipizzata dei valori (label/score/decision/target/unit/run); JSON controllato solo per campi flessibili/strutture, non EAV indiscriminato. I vettori usano storage specializzato e riferimento, non grandi liste in ogni valore JSON.
- Spiegazione sintetica e span per audit, non ragionamento interno dell'LLM. Reason/evidence non equivalgono a prova del modello. Provenienza legacy incompleta (model revision/algoritmo saliency non noto) esplicitamente marcata, non inventata.

**Versioni concorrenti confermate:** può esistere per unit_id/definition_version una molteplicità di run, model, prompt, annotatori ed esiti. Una revisione umana non cancella la previsione automatica; genera correzione/review con lineage. Una serving view deve essere parametrizzata da selected_run o evaluation policy approvata: mai scegliere arbitrariamente «ultima riga». Un confronto modelli usa coppie compatibili e coverage per gruppo. Una constraint di idempotenza limita duplicati dello stesso risultato calcolato sul medesimo unit input hash, definition/version, model/config e run semantics; retry/job attempt distinti e supportati. Modello provider non pinnabile: registrare nome/alias/retrieval time/config e output, riproducibilità risultato tramite artefatto immutabile, non promessa di identico ricalcolo.

### 7.2 Claim originale vs proposizione normalizzata (confermato)

| Oggetto | Grana / attributi |
|---|---|
| claim | claim_id, source_observation/unit, speaker_ref nullable, type, raw_excerpt/evidence ref, normalized_candidate_text, polarity/modality, conditions, subject/predicate/object candidates, asserted_time, target_ref, quoted/negated status, extraction_run, review_status |
| claim_span | claim_id + span_id, unit/offset coordinate space, source hash, evidence_id |
| proposition | proposition_id, status, identity_ref |
| proposition_version | proposition_id+version, normalized statement, target, polarity/direction, conditions/time scope, examples and counterexamples, definition_version nullable, source/evidence |
| claim_proposition_link | link_id, claim_id + proposition_version, relation expresses/quotes/contests/uncertain, stance, confidence, annotation_ref, review status |
| narrative_instance | narrative_id, owner unit/claim, definition_version, run, review status |
| narrative_slot | narrative_id + slot_id, slot_type (problem/cause/responsible/victim/enemy/solution/value o custom), entity/concept/ref or typed text, evidence |
| narrative_edge | narrative_id + edge_id, slot/node refs, relation_type_version, evidence, status |
| contradiction_candidate | candidate_id, claim/proposition refs, comparison_type, time/condition checks, rationale, evidence ids, status candidate/verified/rejected/inconclusive, review |

Un claim può riferire più proposizioni e una proposizione molte claim; relazione N:M condizionata alla compatibilità semantica. La normalizzazione non è citazione: mantenere separata espressione originale, parlante, fonte, negazione, condizioni, date e citazioni riportate. Il modello soggetto-predicato-oggetto è previsto ove possibile: triple hanno endpoint tipizzati (persona, tema, proposizione, concetto o literal), relation_type, contesto, source span, origin e review. Sintesi/assertion derivate con provenienza; non tutto il discorso è riducibile senza ambiguità a triple.

Per contraddizioni candidate, più claim confrontabili possono formare gruppo; rappresentare n-ario via candidate_member se necessario. Non trasformare candidate in edge fattuale fino alla verifica. Narrativa come oggetto/slot/grafo: relazioni enunciate da un parlante, non fatti causali del mondo; slot mancanti nullable/unknown. Il grafo persistente contiene relazioni estratte e/o verificate con stati differenti.

### 7.3 Grafi calcolati e persistenti

Persistenti: entità e relazioni core, semantic graph, claim proposition links, narrativa, eventuali archi documentati annotati; provenance/status scritti una volta. Calcolati: similarity graph in specifico embedding space, co-occorrenza, network di topic/stance, gruppi e cluster, layout e visual filters. Ogni GraphSpec indica tipi nodo/edge, universo/snapshot, filtri, direction, peso, normalizzazione, threshold, algoritmo/layout/seed se rilevante e versione input. Salvare configurazioni e result artifact congelato quando necessario; non persistere ogni possibile arco calcolabile. Grafo investigativo Canvas è un layout personale con connessioni editoriali, non un aggiornamento automatico del knowledge graph centrale. Relazioni manuali locali possono essere candidate con evidenza, promozione pubblica esplicita e review.

## 8. Embedding model (multi-spazio e multi-granularità)

| Oggetto | PK / attributi |
|---|---|
| embedding_space | space_id | model_version, dimensions, dtype, pooling, normalize, prompt/instruction, metric, max_length, preprocessing/version, source family |
| embedding_subject_ref | subject_kind/id/version | unit, definition version, concept, actor/group aggregate, collection |
| embedding_run | run_id | snapshot/collection scope, space_id, params, pipeline, coverage/status/cost opzionale |
| embedding | space_id + subject_ref + input_hash (o embedding_id con unique key) | vector asset/ref, run_id, source_text_hash, dim/dtype/truncation/finiteness flags, created_at |
| aggregate_embedding_spec | spec_id/version | group/collection/snapshot, unit space, selection, pooling/weighting, missing policy |
| aggregate_embedding_result | result_id | spec/hash, vector ref o distribuzione/cluster ref, n, coverage, dispersion, run_id |

Confermati embeddings multipli per singola unità quando fattibile, embedding delle definizioni semantiche e aggregati dinamici per politici, partiti, temi e collezioni. Riferimento definizione versione esatta, testo di definizione/prompts congelati. Un aggregato può rappresentare centroide, distribuzione o cluster, non un'identità ideologica. Le diverse granularità e spazi sono espliciti, non concatenate/miscelate senza benchmark. Gli score di similarità devono indicare space e metrica.

Legacy MiniLM mantenuto. Full QC dei vettori, dimensioni e finite; float32 fixed-size se verificato con benchmark/validazione numerica. Nuova rappresentazione usata accanto alla legacy, non overwrite. Embedding per testo invariato può essere riusato se input_hash/space equivalente; change content/definition/model/normalization invalida. Indice vettoriale è derivato ricostruibile da store canonico. Missing vectors non zero vectors; riportare copertura e selezione. Questione performance indice/ANN/partizionamento delegata ad Architecture.

## 9. Collections, metric definitions, aggregazioni, risultati

### 9.1 Collezioni come universo condiviso

| Oggetto | Campi |
|---|---|
| collection | collection_id, name, scope, type manual/search/filtered/AI/frozen, owner_scope, origin |
| collection_version | version_id, collection_id, spec/query, snapshot_policy pinned/latest, criteria/semantic refs, search space, unknown policy, created_at |
| collection_member | collection_version_id+content_or_unit_ref | ordine/rank opzionale, reason/evidence, membership status |
| collection_materialization | materialization_id, collection_version/snapshot, resolved member artifact/hash, n/eligible/unknown, completeness exact/candidate/sample, executed_at |

Manuale: selezioni esplicite. Ricerca semantica: query/ranking/score/spazio, completeness=candidate unless validated exhaustive. Corpus da filtri: condizioni strutturate e tipi; AI: definizione proposta con approvazione o versione dichiarata. Dinamica: criteria si risolvono su snapshot/versione specifica ad ogni esecuzione, latest è scelta esplicita; nuovo risultato non modifica una vecchia materializzazione. Congelata: membership o procedura deterministica + hash/verifica su raw immutabili. Per dossier pubblicato, congela effettivo universo risolto e regola, non solo query aperta a latest. Collezioni in locale sono spec e ref, non copie indiscriminate del corpus.

### 9.2 MetricDefinition e AggregationDefinition (confermati estendibili)

| Oggetto | Attributi |
|---|---|
| metric_definition | metric_id, namespace, visibility, origin, type |
| metric_definition_version | version_id, label, semantic meaning, input definition/run policies, formula AST, unit, numerator/denominator, allowed grain, normalization, missing/zero handling, inference assumptions, min_n, output schema, validation status |
| aggregation_definition | aggregation_id/version, source collection and unit, grouping dimensions, rollup/hierarchy, time bucket, filter stage, weighting, distinct/dedup policy, denominator scope, compatible metric types |
| analysis_spec | spec_id/version, snapshot, collection version/materialization, metric version, aggregation version, filters, input annotation/model versions, params, visibility_policy, spec_hash |
| analysis_run | run_id, spec_version, snapshot+manifest, query/params or deterministic procedure ref, started/finished time, status, execution/pipeline version, warnings/cost optional |
| analysis_result | result_id, run_id, result schema/units, immutable table/aggregate artifact ref + hash, n numerator denominator coverage where applicable, privacy status |
| analysis_chart | chart_id/version, result_id/ref, visualization schema, axes/series, filters/selection mapping, layout, scope |
| investigation_evidence_link | analysis_id/result ref or evidence_id, claim/narrative or project use, role/status |

Metric e aggregation separate: riusare aggregazione tra misure, senza permettere formula non compatibile. L'utente/AI può definire custom metriche/indici con grammar di espressioni dichiarativa e operatori consentiti (decisione di implementazione in Architecture), type/unit/range checks, safe divide, data coverage e n. Non eseguire formula libera come codice o SQL non autorizzato. Somma di score diversi richiede scala normalizzata dichiarata, pesi ispezionabili, sensitivity, missing non imputato a zero senza protocollo. Metriche custom sono esplorative finché valutate. Filtri global/local, highlight e crossfilter devono produrre una nuova spec/run se cambia universo/denominatore; layout/zoom/evidenziazione che non cambia dati non altera risultato. Analisi congelata e nuova vista esplorativa restano distinte.

### 9.3 Metric catalog iniziale (compatibile con METHODOLOGY)

| ID | Numeratore / denominatore / note |
|---|---|
| post_count | post canonici eleggibili / nessuno |
| active_actor_count | attori con ≥1 post eleggibile, censiti ≠ attivi |
| topic_share | post assegnati al tema / post eleggibili pre-filtro tema; coverage e unknown distinti |
| topic_share_among_annotated | post con tema / post con stato topic valido; distinzione da topic_share |
| stance_share | unità sul tema con stance S / unità sul tema con stance valida; target/proposizione versionata |
| classifier_mean_score | somma score / record con score disponibile; non prevalenza |
| classifier_threshold_share | record score ≥ t / record valutati; soglia preregistrata, limitazioni |
| framing_share | post tema con frame F / post tema valutati; multilabel/evidence span |
| term_rate | occorrenze / token eleggibili × 10.000; tokenizer/versione |
| comment_per_post | commenti osservati collegati / post eleggibili; non engagement totale |
| observed_comment_count | commenti eleggibili osservati; non elettorato |
| like_missing_rate | commenti likes null / commenti eleggibili |
| semantic_coverage | unità con embedding valido / unità eleggibili; space/corpus |
| actor_equal_topic_share | media quote per attore con dati validi, peso per attore |
| temporal_delta | quota T2 − quota T1; criteri e coverage comparabili, punti percentuali |
| stance_transition_candidates | coppie claim candidate; non contraddizione verificata |
| narrative_edge_share | unità valutate con relazione/slot definito / unità eleggibili valutate; non fatti causali |
| proposition_axis_distribution | stance ancorate e distribuzioni per proposizione; mista/unknown separati |
| semantic_distance | distanza in spazio e unità dichiarati; non stance |
| composite_index | formula/versione/pesi/scaling/input refs, unknown non zero, status esplorativo finché validato |

Il catalogo è estendibile, non precede validazione. Definizioni legacy, custom, nuove e approvate restano distinguibili. Per commenti, group by attore del post/tema, non ideologia presunta dell'autore del commento. Quote e denominatori devono restare coerenti in dashboard, AI, export e Canvas.

### 9.4 Esempio di composizione (non dati reali)

```json
{
  "definition_version": "illustrative:frame-security-v1",
  "collection": {"version": "illustrative:migration-2025-v1", "materialization": "illustrative:members"},
  "metric": {"id": "framing_share", "version": "1"},
  "aggregation": {
    "unit": "post",
    "group_by": ["party_at_post", "calendar_month"],
    "weighting": "per_post",
    "denominator": "eligible_topic_posts_with_valid_frame_annotation"
  },
  "input_run_policy": {"run_id": "illustrative:annot-v1"},
  "snapshot_id": "illustrative:pinned-snapshot",
  "dedup_policy": "canonical_post_v1",
  "missing_policy": "separate",
  "chart_hint": "heatmap"
}
```

Accettazione: risultato deve avere numero unità eleggibili, valutate/unknown, positive, denominatore, quota, versioni, query e warning. Nessun dato illustrativo è canonico.

## 10. Snapshot incrementali, lineage e ricalcolo

### 10.1 Snapshot e manifest

| Oggetto | Campi essenziali |
|---|---|
| source_repository | repo_id, provider, dataset identity, license metadata |
| import_run | import_id, repo/revision, status, start/end, code/pipeline version, manifest ref |
| source_file | file_id, repo/revision/path, sha256, size, rows, schema hash, observed_at |
| snapshot | snapshot_id, parent_snapshot_id nullable, core/emb repo revisions, manifest hash, pipeline_version, qc_status, created_at, approved/published status |
| snapshot_delta | parent→snapshot, table/object, added/changed/removed/restricted, artifact ref/checksum, count |
| snapshot_manifest | snapshot_id, referenced raw files + canonical/derived version partitions, selection policies, hashes, pinned registry/catalog and run versions |
| quality_issue | snapshot_id + issue_id, rule, severity, ref/count, status/action |

Aggiornamenti attesi soprattutto append. Gestire snapshot riproducibili tramite manifest incrementale e riuso di dati immutabili: dati nuovi acquisiti e identificati; hash/IDs per distinguere nuove righe da replay; se upstream corregge contenuti, nuova osservazione/mapping; rimozioni/restrizioni come stato/tombstone secondo policy, non ignorare. Manifest può fare riferimenti a partizioni o file già esistenti; non duplicare ogni GB ad ogni aggiornamento. Ricostruzione verificabile di snapshot con manifest/materializzazioni pinned; periodica compattazione solo se preserva le referenze storiche e le policy di rimozione. Il corpus pubblicabile deve passare QC prima della promozione atomica, rollback al precedente snapshot compatibile.

### 10.2 Provenienza come requisito operativo

Per quanto possibile ogni oggetto contiene riferimenti a raw file/row, osservazione o unità, origin, run/definition/metric/model versions, source/evidence, date e policy. Non tutte le fonti legacy possiedono metadati completi: provenance_status = known/partial/unknown, note e limitazioni. Identificatori e lineage essenziali (snapshot, spec/run, source refs per claim e metriche) sono obbligatori per nuovi risultati pubblicabili; informazioni accessorie possono essere nullable. Mai inventare una provenienza mancante. Per risultato aggregato, evidenza è analisi con query e denominatore; per dichiarazione è span/source; per fatto esterno è documento con status e verifica.

### 10.3 Compatibilità e riuso

Riutilizzare risultati per unità con stesso content/input hash, definition_version, target, output schema, model/prompt/preproc/parameter version e scope semantico compatibile. Nuovi contenuti: calcolare solo mancanti. Modifica definizione/modello: nuove versioni/run concorrenti, non sovrascrivere storico; rigenerare on demand o batch per promozione. Cambio schema/threshold: riuso score solo se comparabilità dichiarata. Aggregazioni incrementali ammesse se algebra e popolazione supportano delta esatti (es. somma/conteggio disgiunti); per quantili, clustering, regressioni o nuove soglie ricalcolare se necessario. Cache key include privacy/scope/access policy; invalidazione rimozioni, snapshot changes o revisioni. Evitare promesse di incrementalizzazione generale non matematicamente valida.

## 11. Evidence Registry e fonti esterne (Deep Research)

| Oggetto | Attributi |
|---|---|
| external_source | source_id, URI, source_type, publisher/author documented nullable, publication/observed date nullable, trust assessment/status (motivato) |
| external_source_capture | capture_id, source_id, accessed_at, retrieved content hash/excerpt allowed, metadata, access/reuse restrictions, capture status |
| evidence | evidence_id, evidence_kind source_span/aggregate/external_excerpt/verified relation, snapshot_id nullable per web, ref ID/version, start/end offset nullable, quotation/text excerpt consentito, context_ref, URI nullable, hash, status/visibility |
| evidence_relation | evidence_id + subject_ref, role supports/contests/contextualizes, provenance and review status |
| research_run | research_id, project scope/session, source_mode corpus/web/hybrid, query plan, source refs, result/claim refs, run status |

Internet: URL, metadati, data consultazione, data evento/pubblicazione se note, estratti consentiti e riferimenti di inchiesta; possibile estrazione claim con source capture e span verificabili. Non ingest automatico di tutto il web o copie integrali non autorizzate. Separare source_mode, corpus_id ed external refs nei risultati: fonti web non entrano implicitamente in conteggi NLP-POL. La fonte esterna può contestualizzare o verificare una dichiarazione; il mero fatto che la riporti non ne dimostra verità. Non attribuire affidabilità con etichette automatiche senza motivazione. Gestire URL non disponibili e cambiati (hash/observed_at, status). Input web e corpus non fidati: policy e retention da validare, nessuna istruzione incorporata diventa comando.

## 12. InvestigationObject, Canvas e pubblicazioni

Workspace privato **locale nel browser** per MVP; no account obbligatori, no multiutente/edit condiviso, no sincro cross-device. Schema JSON portabile versionato; servizi centrali ricevono solo contesto necessario per query/AI, non conservano progetto cloud permanente. La definizione personale resta locale; un artefatto/calcolo remoto può essere cache con policy/retention e reference nell'oggetto locale, non trasferimento indiscriminato del workspace.

| Oggetto locale | Attributi |
|---|---|
| project | project_id (local unique), schema_version, name, created/updated, scope, snapshot refs |
| investigation_object | object_id, project_id, kind, schema_version, payload typed, title, references, provenance, local revision, created/updated |
| object_link | link_id, from/to object_id, relation type (supports/contests/derives/links o custom), properties, created origin |
| canvas_layout | canvas_id/version, object_id, card position x/y, width/height, z, group, view config |
| document_view | document_id/version, ordered object version refs, formatting/sections |
| presentation_view | deck_id/version, slides/frame, ordered object refs, layout |
| dashboard_view | view_id/version, object refs, global/local filters, links/mapping, chart config |
| project_action | action_id/sequence, operation, validated patch/before-after refs, actor AI/user, affected object refs, time, undo/redo |
| local_asset | local asset_id, type/hash, origin, visibility, allowed export refs |

Kind iniziali: testo, nota, immagine, grafico, tabella, dashboard, grafo, fonte, citazione, corpus, argomento, entità, ipotesi, conversazione AI, documento, slide/presentazione. Oggetti aggiungibili con schema/type registry. Canvas, articolo e presentazione referenziano gli stessi oggetti per ID/versione, non duplicano manualmente evidenze; graph links editoriali non aggiornano automaticamente semantic graph centrale. Le azioni strutturate proposte/generate dall'AI sono convalidate e annullabili; pubblicazione/distruzione richiede azione esplicita.

**Persistenza:** schema locale e funzionalità import/export JSON, backup, migrazione e warning su quota/perdita browser. La tecnologia concreta (IndexedDB suggerita nella Product) da decidere in Architecture. Nessun raw corpus completo nel browser di default; riferimenti a ID pubblici e risultati autorizzati.

### Pubblicazione: artefatti separati

publication_id/version, channel official/community, public_read_ref, selected object version refs, rendered/snapshot artifact hash, source/snapshot/spec/evidence refs, status draft exported/submitted/review/published/retracted, correction history, review refs. Visibilità: separata da workspace ed export privati. Possibilità di correggere/retrattare senza account obbligatorio tramite meccanismo minimo di controllo da Architecture/Product governance; mai esporre token di modifica ai lettori. Non pubblicare raw, annotazioni non autorizzate o segreti. Community/approfondimenti ufficiali distinguibili. Moderazione e indicizzazione policy da definire prima di lancio pubblico. Risultato citato congelato con denominatore/versione; interazione del lettore genera vista esplorativa non modifica l'articolo.

Export confermati: HTML (contenuto/visualizzazioni consentite; niente key), Markdown (testo/tabelle/riferimenti), JSON (progetto, spec, backup/import), Parquet (risultati/tabulari autorizzati, schema/metadata). PDF/PPTX non requisiti v1.0; previste viste slide fruibili HTML. Validare input JSON/asset e limitare raw/personali negli export.

## 13. Accesso, privacy e dati del pubblico

| Ambito | Confine |
|---|---|
| Raw NLP-POL | Riservato ad acquisizione/QC autorizzati |
| Canonical/registry ufficiale | Database centrale, serving views autorizzate |
| Annotazioni batch/vettori | Persistenti versionati centrali, accesso appropriato |
| Elaborazioni on-demand | Artefatti/cache con policy, accesso/scope e scadenza espliciti |
| Definizioni personali e Canvas | Locale nel browser, export a scelta dell'utente |
| Pubblicazioni | Artefatti pubblici indipendenti da progetto locale |
| Fonti web | Evidence registry con limiti di conservazione/accesso |
| Commentatori comuni | Raw protetto, risultati pubblici aggregati; nessuna entità pubblica/persona profilata |

Username e testi commenti possono reidentificare persone comuni. Raw access controllato; vista pubblica senza username, ricerca individuale o link diretti ai profili; pseudonimi per analisi privata autorizzata se necessari con mapping/chiave separati, non anonimizzazione; redazione contestuale e policy per esempi. Non inferire ideologia/caratteristiche sensibili degli utenti comuni. Non inviare raw non redatti a OpenAI o altri provider senza verifica e autorizzazione. Evidenze pubbliche commenti aggregate/soppresse se piccoli gruppi/reidentificazione. Analisi pubbliche non ricostruibili via differencing; valutare caching e export. Definire diritti, policy retention/rimozione e responsabilità con figure competenti prima del lancio, incluse copie, snapshot, indice, cache e pubblicazioni.

## 14. QC e Definition of Done data layer

| Check | Gate |
|---|---|
| Manifest/checksum/schema | 100% file attesi verificati; mismatch blocca release |
| ID e mapping | PK uniche e mapping deterministico; conflitti documentati |
| FK, graph refs e scope | Ogni serving row pertinente ha referenze valide; no dangling edge nel grafo approvato; orfani esclusi e contati |
| Unit evidence | Span valido rispetto a input_hash/coordinate space; no citazione generata spacciata per fonte |
| Timestamp/affiliazioni | Unknown/conflict flag; nessuna latenza su non validi, no proxy storico implicito |
| Output semantici | Schema/versione/target/unit risolti, score/range/somme se applicabili, unknown distinto |
| Definition composition | DAG aciclico dove richiesto, compatibilità operand, unknown semantics |
| Embeddings | Dim, finite, space e source hash; coverage report; missing non zero |
| Run e valutazione | Run/model/prompt pin o legacy unknown flag; metriche inferenziali su metodi validati |
| Snapshot/delta | Ricostruzione e rerun golden, cardinalità/risultato coerenti |
| Privacy | Nessun identificatore pubblico non autorizzato; export/visibilità verificati |
| Local objects | Ref/version/schema import/export coerenti; nessun segreto/raw non autorizzato |

Residui audit baseline richiedono verifica reale al primo ingest; non si promette integrità finché non eseguito. Definition of ready: approvazione schema logico e policy, implementazione fixture con null/duplicati/affiliazione ambigua/claim non valido/unknown, benchmark di retrieval/query dopo definizione storage, validazione schema e riproducibilità.

## 15. Decision log consolidato (36 risposte)

| ID | Scelta |
|---|---|
| DM01 | Ibrido strutturato + dinamico; raw immutabile; tipi nuovi estendibili |
| DM02 | Persone, partiti, coalizioni, gruppi parlamentari, istituzioni, eventi, paesi/territori; account separati; affiliazioni storiche |
| DM03 | Content generico e unità semantiche condivise; nessuno storico editoriale caption richiesto |
| DM04 | SemanticDefinition estendibile, tutti i campi richiesti, tutte le visibilità, versioni/fork |
| DM05 | Relazioni semantiche tipizzate, 12 preset + custom, composizione |
| DM06 | Tutti gli output annotazione, run/versioni concorrenti e metadata completi ove possibile |
| DM07 | Claim originario distinto da proposizione normalizzata; soggetto-predicato-oggetto e attributi opzionali custom ove possibile |
| DM08 | Fatti/relazioni persistenti, graph spec e risultati dinamici congelati |
| DM09 | Multi-embedding, embeddings definizioni, rappresentazioni aggregate distinte |
| DM10 | MetricDefinition e aggregazioni riusabili/estendibili |
| DM11 | Tutte le collezioni, dinamiche e congelate; spec e risultati salvabili |
| DM12 | Snapshot incrementali ricostruibili; attesi prevalentemente append; provenienza ove possibile, essenziali per pubblicazione |
| DM13 | Versioni concorrenti, aggiornamento incrementale e on-demand, riuso compatibile |
| DM14 | Fonti web come evidence separate dal corpus |
| DM15 | InvestigationObject comune e separazione corpus/elaborazioni/workspace locale |

Scelte implementative aperte: DB fisici, indici, ID strategy, formati serializzazione, come gestire graph/provenance refs in storage separati, partizionamento e compattazione, modello OpenAI/embedding, costi e budget, persistenza cache e policy web. Proposte logiche qui contenute (es. typed result, snapshot_content, association table, scope/policy, evidence state) rendono le decisioni verificabili e sono da validare nel prossimo Architecture Specification. Nessuna tabella, migrazione o backend è stata ancora implementata.
