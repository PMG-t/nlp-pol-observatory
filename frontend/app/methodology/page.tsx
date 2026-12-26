"use client";

import { useCorpusStatus, useData } from "@/app/providers";
import type { Schemas } from "@/lib/client";
import { fmt } from "@/lib/format";

export default function Methodology() {
  const { data: status } = useCorpusStatus();
  const { data: quality } = useData<Schemas["QualityReport"]>("/corpus/quality");
  return (
    <article className="stack max-w-3xl">
      <h1>Metodologia</h1>
      <p className="lede">
        L&apos;Osservatorio è un progetto di inchiesta computazionale con una linea editoriale dichiaratamente antirazzista e
        antifascista. Le misure sono documentate e applicate con gli stessi criteri a tutti i soggetti; i dati non sono
        forzati a confermare un&apos;ipotesi.
      </p>

      <section className="panel stack">
        <h2>Fonte e snapshot</h2>
        {status ? (
          <ul className="meta">
            {[status.snapshot.core, status.snapshot.embeddings].map((r) => (
              <li key={r.repo}>
                <a className="link" href={`https://huggingface.co/datasets/${r.repo}/tree/${r.revision}`} target="_blank" rel="noopener noreferrer">{r.repo}</a> @ <code>{r.revision}</code>
              </li>
            ))}
          </ul>
        ) : <p className="meta">Server non disponibile.</p>}
        <p>
          I dati sono letti da Hugging Face a revisioni fisse. In memoria vengono tenute solo le colonne necessarie; nulla del
          corpus viene salvato su disco, salvo l&apos;elenco dei file.
        </p>
      </section>

      <section className="panel stack">
        <h2>Unità e criteri</h2>
        <ul className="list-disc pl-5">
          <li><strong>Post</strong>: pubblicazione attribuita a un profilo. Le ri-osservazioni (stesso shortcode e autore) contano una volta; i contenuti condivisi tra profili compaiono per ciascuno.</li>
          <li><strong>Commenti</strong>: aggregati per post, letti dalla sola osservazione canonica. Testi e username non vengono mai richiesti; sotto 10 commenti le distribuzioni sono nascoste.</li>
          <li><strong>Partito</strong>: affiliazione registrata nello snapshot, non necessariamente alla data del post.</li>
          <li><strong>Ricerca per parole</strong>: criterio deterministico, senza maiuscole e accenti; <code>a|b</code> significa «una delle due». Misura le parole usate, non posizioni o intenzioni. Varianti tipografiche Unicode (es. corsivi decorativi) non sono normalizzate.</li>
          <li><strong>Ricerca per significato</strong>: somiglianza coseno esatta tra gli embedding OpenAI (text-embedding-3-small, 1.536 dimensioni) del testo cercato e delle caption. Produce una classifica, non una quota: non va usata per contare quanti post parlano di un tema.</li>
          <li><strong>Laboratorio</strong>: un modello OpenAI etichetta il solo testo del post secondo un criterio scritto dall&apos;utente (sì, no, incerto). Ogni modifica crea una versione. Le quote dei campioni usano soltanto la parte estratta a caso; quelle per partito e anno richiedono la classificazione dell&apos;intero ambito. Risultati esplorativi: il controllo manuale di alcuni post non equivale a una validazione.</li>
          <li><strong>Analista AI</strong>: il modello traduce la domanda in un&apos;analisi; i numeri sono calcolati dal server. Per capire come se ne parla legge un campione casuale di post senza sapere di chi sono e annota posizione, frame e linguaggio discriminatorio con citazione letterale, verificata dal server. Sono annotazioni non validate: indizi da controllare, non verdetti.</li>
          <li><strong>Temi, tono, discorso d&apos;odio</strong>: annotazioni legacy della sorgente, con modello e validazione non documentati. Solo esplorative: non sono prove.</li>
          <li><strong>Orari</strong>: privi di fuso nella sorgente; mostrati come registrati.</li>
          <li><strong>Embedding della sorgente</strong>: disponibili in remoto (MiniLM, 384 dimensioni) ma non ancora utilizzati.</li>
        </ul>
      </section>

      <section className="panel stack">
        <h2>Controllo qualità</h2>
        {!quality && <p className="meta">Calcolato al caricamento…</p>}
        {quality && (
          <>
            <p className="meta">Ambito: {quality.scope} dello snapshot <code>{quality.snapshot.slice(0, 12)}</code>.{!quality.complete && " Commenti ancora in lettura."}</p>
            <div className="overflow-x-auto">
              <table className="table">
                <thead><tr><th>Anomalia</th><th className="text-right!">Casi</th><th>Trattamento</th></tr></thead>
                <tbody>
                  {quality.findings.map((f) => (
                    <tr key={f.id}>
                      <td className="py-2!"><strong>{f.title}</strong><br /><span className="meta">{f.detail}</span></td>
                      <td className="num text-right">{fmt.int(f.count)}</td>
                      <td className="py-2!">{f.treatment}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </section>

      <section className="panel stack">
        <h2>Limiti</h2>
        <ul className="list-disc pl-5">
          <li>Profili selezionati di figure politiche italiane: non è tutta la comunicazione politica né un campione dell&apos;elettorato.</li>
          <li>La raccolta si concentra nel 2025: gli andamenti pluriennali riflettono in larga parte la copertura.</li>
          <li>Post cancellati, account inattivi e criteri di raccolta dei commenti possono alterare i risultati.</li>
          <li>I commenti descrivono reazioni osservate, non opinioni rappresentative.</li>
        </ul>
      </section>
    </article>
  );
}
