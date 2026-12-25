"use client";

import { MessageCircle } from "lucide-react";
import type { ReactNode } from "react";

import { usePreferences } from "@/app/providers";
import type { Schemas } from "@/lib/client";
import { fmt } from "@/lib/format";
import { partyColor, SENTIMENT } from "@/lib/palette";

export function Highlighted({ segments }: { segments: Schemas["Segment"][] }) {
  return <>{segments.map((s, i) => (s.match ? <mark key={i}>{s.text}</mark> : <span key={i}>{s.text}</span>))}</>;
}

export function Party({ name }: { name: string }) {
  const { theme } = usePreferences();
  return (
    <span className="inline-flex items-center gap-1.5">
      <span className="dot" style={{ background: partyColor(name, theme) }} aria-hidden />
      {name}
    </span>
  );
}

type Props = {
  items: Schemas["PostItem"][];
  selected?: string | null;
  onSelect: (id: string) => void;
  note?: (id: string) => string;
  footer?: (id: string) => ReactNode;
};

export default function PostList({ items, selected, onSelect, note, footer }: Props) {
  return (
    <ul className="stack">
      {items.map((post) => (
        <li key={post.id}>
          <button
            className={`panel w-full text-left ${selected === post.id ? "bg-selection!" : "hover:border-accent"}`}
            aria-pressed={selected === post.id}
            onClick={() => onSelect(post.id)}
          >
            <span className="meta flex flex-wrap items-center gap-x-3 gap-y-1">
              <strong className="text-fg">{post.name}</strong>
              <Party name={post.party} />
              <span>{fmt.dateTime(post.published_at)}</span>
              <span className="inline-flex items-center gap-1" title="Commenti dichiarati dalla sorgente">
                <MessageCircle size={12} aria-hidden /> {fmt.int(post.comments)}
              </span>
              {post.sentiment && <span title="Etichetta legacy non validata">tono: {SENTIMENT[post.sentiment as keyof typeof SENTIMENT].label.toLowerCase()}</span>}
              {post.collaboration && <span className="tag">collaborazione</span>}
              {post.observations > 1 && <span className="tag">osservato {post.observations} volte</span>}
              {note && <span className="tag">{note(post.id)}</span>}
            </span>
            <span className="prose-serif mt-1 line-clamp-3 block text-[15px]!">
              {post.snippet.length ? <Highlighted segments={post.snippet} /> : <em className="text-muted">Nessun testo</em>}
            </span>
          </button>
          {footer?.(post.id)}
        </li>
      ))}
    </ul>
  );
}
