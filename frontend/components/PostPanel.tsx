"use client";

import { ExternalLink, X } from "lucide-react";
import Link from "next/link";
import { useEffect, useMemo, useRef } from "react";

import { useData } from "@/app/providers";
import type { Schemas } from "@/lib/client";
import { fmt } from "@/lib/format";
import { HATE } from "@/lib/palette";
import CiteEvidence from "./CiteEvidence";
import { Highlighted, Party } from "./PostList";
import Reactions, { LEGACY_WARNING, Proportions, useSentimentParts } from "./Reactions";
import SimilarPosts from "./SimilarPosts";

/** Contextual preview of one record: opening it never changes route or filters. */
export default function PostPanel({ id, q, onClose }: { id: string; q?: string; onClose: () => void }) {
  const params = useMemo(() => new URLSearchParams(q ? { q } : {}), [q]);
  const { data: post, error, isPlaceholderData } = useData<Schemas["PostDetail"]>(`/posts/${encodeURIComponent(id)}`, params);
  const sentimentParts = useSentimentParts();
  const panel = useRef<HTMLElement>(null);
  const close = useRef(onClose);

  useEffect(() => {
    close.current = onClose;
  }, [onClose]);

  useEffect(() => {
    panel.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      const typing = e.target instanceof HTMLElement && e.target.matches("input, textarea, select");
      if (e.key === "Escape" && !typing) close.current();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [id]);

  return (
    <aside
      ref={panel}
      tabIndex={-1}
      aria-label="Anteprima post"
      className="fixed inset-x-0 bottom-0 z-20 max-h-[80vh] overflow-auto border-t border-line bg-raised p-4 shadow-2xl md:inset-y-0 md:top-[53px] md:left-auto md:max-h-none md:w-[440px] md:border-t-0 md:border-l"
    >
      <div className="flex items-start justify-between gap-2">
        <h2>Anteprima</h2>
        <button className="btn btn-ghost" onClick={onClose} aria-label="Chiudi anteprima"><X size={16} aria-hidden /></button>
      </div>
      {error && <p className="warn" role="alert">{error.message}</p>}
      {(!post || isPlaceholderData) && !error && <p className="meta" role="status">Lettura del record e delle keyphrase dalla sorgente…</p>}
      {post && !isPlaceholderData && (
        <div className="stack mt-2">
          <div>
            <p className="font-semibold">
              {post.profile_id ? <Link className="link" href={`/entities/${post.profile_id}`}>{post.name}</Link> : post.name}
            </p>
            <p className="meta flex flex-wrap gap-x-3">
              <Party name={post.party} />
              <span>@{post.handle}</span>
              <span>{fmt.dateTime(post.published_at)}</span>
            </p>
            {post.roles.length > 0 && <p className="meta">{post.roles.join(" · ")}</p>}
          </div>
          <p className="prose-serif border-l-2 border-line pl-3">
            {post.caption.length ? <Highlighted segments={post.caption} /> : <em className="text-muted">Nessun testo</em>}
          </p>
          <div className="flex flex-wrap items-start gap-2">
            <a className="btn" href={post.uri} target="_blank" rel="noopener noreferrer">
              <ExternalLink size={14} aria-hidden /> Originale su Instagram
            </a>
          </div>
          <CiteEvidence key={post.id} postId={post.id} />
          {post.collaborators.length > 0 && (
            <p className="meta">Contenuto condiviso con: {post.collaborators.map((c) => c.name).join(", ")}.</p>
          )}
          <section>
            <h3>Reazioni del pubblico</h3>
            <p className="meta mb-2">Solo dati aggregati: testi e autori dei commenti non vengono letti.</p>
            <Reactions reactions={post.reactions} />
          </section>
          <section>
            <h3>Annotazioni legacy del post</h3>
            <p className="meta">Temi: {post.topics.join(", ") || "nessuno"}</p>
            <div className="mt-2">
              <p className="meta mb-1">Tono: punteggi del modello</p>
              <Proportions parts={sentimentParts(post.sentiment)} />
            </div>
            <details className="mt-2">
              <summary className="meta cursor-pointer">Punteggi discorso d&apos;odio (non validati)</summary>
              <ul className="meta num">
                {(Object.keys(HATE) as (keyof typeof HATE)[]).map((k) => <li key={k}>{HATE[k]}: {fmt.pct(post.hate[k])}</li>)}
              </ul>
            </details>
            <p className="meta mt-1">{LEGACY_WARNING}</p>
          </section>
          <section>
            <h3>Keyphrase estratte</h3>
            {post.keyphrases == null ? (
              <p className="meta">Non disponibili al momento.</p>
            ) : post.keyphrases.length === 0 ? (
              <p className="meta">Nessuna keyphrase per questo record.</p>
            ) : (
              <p className="flex flex-wrap gap-1">{post.keyphrases.map((k) => <Link key={k.keyphrase} className="tag hover:text-accent" href={`/concepts?term=${encodeURIComponent(k.keyphrase)}`} title={`Esplora concetto · score ${k.score.toFixed(2)}`}>{k.keyphrase}</Link>)}</p>
            )}
          </section>
          <SimilarPosts key={`similar-${post.id}`} postId={post.id} />
          <section className="meta border-t border-line pt-2">
            <p>ID sorgente <code>{post.id}</code> · shortcode <code>{post.shortcode}</code></p>
            <p>
              {post.observations > 1
                ? `Osservato ${post.observations} volte${post.caption_variants ? " con caption diverse" : ""}; mostrata l'osservazione con più commenti.`
                : "Una sola osservazione."}
            </p>
            <p>Snapshot <code>{post.snapshot.slice(0, 12)}</code> · orario come da sorgente, fuso non verificato.</p>
          </section>
        </div>
      )}
    </aside>
  );
}
