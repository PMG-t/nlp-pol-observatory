"use client";

import { usePreferences } from "@/app/providers";
import type { Schemas } from "@/lib/client";
import { fmt } from "@/lib/format";
import { HATE, SENTIMENT } from "@/lib/palette";

export function Proportions({ parts }: { parts: { label: string; value: number; color: string }[] }) {
  const total = parts.reduce((sum, p) => sum + p.value, 0);
  if (!total) return <p className="meta">Nessun dato.</p>;
  return (
    <div className="stack">
      <div className="flex h-3 overflow-hidden rounded-sm border border-line" aria-hidden>
        {parts.map((p) => <span key={p.label} style={{ width: `${(100 * p.value) / total}%`, background: p.color }} />)}
      </div>
      <ul className="flex flex-wrap gap-x-4 gap-y-1">
        {parts.map((p) => (
          <li key={p.label} className="meta num flex items-center gap-1.5">
            <span className="dot" style={{ background: p.color }} />
            {p.label} {fmt.pct(p.value / total)}
          </li>
        ))}
      </ul>
    </div>
  );
}

export function useSentimentParts() {
  const { theme } = usePreferences();
  return (values: Record<keyof typeof SENTIMENT, number>) =>
    (Object.keys(SENTIMENT) as (keyof typeof SENTIMENT)[]).map((key) => ({ label: SENTIMENT[key].label, value: values[key], color: SENTIMENT[key][theme] }));
}

const LEGACY_WARNING = "Classificazione automatica legacy, metodo non documentato e non validato: solo esplorativa.";

export default function Reactions({ reactions }: { reactions: Schemas["Reactions"] | null }) {
  const sentimentParts = useSentimentParts();
  if (!reactions) return <p className="meta" role="status">Reazioni del pubblico in lettura dalla sorgente…</p>;
  const { comments, likes_known, likes_sum, sentiment, hate } = reactions;
  return (
    <div className="stack">
      <p className="num">
        <strong>{fmt.int(comments)}</strong> commenti raccolti{reactions.posts_with_comments > 1 && ` su ${fmt.int(reactions.posts_with_comments)} post`}
        {comments > 0 && (
          <span className="meta">
            {" "}· like ai commenti: {likes_known ? fmt.int(likes_sum) : "n.d."} (noti per il {fmt.pct(likes_known / comments)})
          </span>
        )}
      </p>
      {reactions.suppressed ? (
        <p className="meta">Meno di 10 commenti: distribuzioni non mostrate per tutelare gli autori.</p>
      ) : (
        sentiment && hate && (
          <>
            <div>
              <p className="meta mb-1">Tono prevalente dei commenti</p>
              <Proportions parts={sentimentParts(sentiment)} />
            </div>
            <details>
              <summary className="meta cursor-pointer">Etichette di discorso d&apos;odio (non validate)</summary>
              <p className="warn my-2">{LEGACY_WARNING}</p>
              <ul className="num meta">
                {(Object.keys(HATE) as (keyof typeof HATE)[]).map((key) => (
                  <li key={key}>{HATE[key]}: {fmt.int(hate[key])} ({fmt.pct(hate[key] / comments)})</li>
                ))}
              </ul>
            </details>
            <p className="meta">{LEGACY_WARNING}</p>
          </>
        )
      )}
    </div>
  );
}

export { LEGACY_WARNING };
