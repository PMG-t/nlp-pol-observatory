"use client";

import { useCallback, useState } from "react";

import { usePreferences } from "@/app/providers";
import type { Schemas } from "@/lib/client";
import { fmt } from "@/lib/format";
import { partyColor } from "@/lib/palette";
import PostPanel from "./PostPanel";
import { Party } from "./PostList";

const STANCES = {
  favorevole: { label: "Favorevole", light: "#2f7d5b", dark: "#78d5a5" },
  mista: { label: "Mista", light: "#c99400", dark: "#f2c23c" },
  contraria: { label: "Contraria", light: "#a8452f", dark: "#f0906f" },
  non_espressa: { label: "Non espressa", light: "#a39e94", dark: "#8d887f" },
} as const;

type Stance = keyof typeof STANCES;

const MECHANISMS: Record<string, string> = {
  insulto: "Insulto",
  stereotipo: "Stereotipo",
  generalizzazione: "Generalizzazione",
  colpevolizzazione_collettiva: "Colpevolizzazione collettiva",
  disumanizzazione: "Disumanizzazione",
  giustificazione_esclusione: "Giustificazione dell'esclusione",
  proposta_discriminatoria: "Proposta discriminatoria",
  allusione: "Allusione",
};

function Group({ group, byParty }: { group: Schemas["ReadingGroup"]; byParty: boolean }) {
  const { theme } = usePreferences();
  const stances = (Object.keys(STANCES) as Stance[]).filter((key) => group.stance[key] > 0);
  return (
    <section className="panel stack min-w-0" aria-label={group.name}>
      <div>
        <h3 className="flex items-center gap-1.5">
          {byParty && <span className="dot" style={{ background: partyColor(group.name, theme) }} aria-hidden />}
          {group.name}
        </h3>
        <p className="meta num">
          {fmt.int(group.relevant)} pertinenti su {fmt.int(group.read)} letti ({fmt.int(group.matching)} con le parole cercate)
        </p>
      </div>
      {group.relevant > 0 && (
        <div>
          <p className="meta mb-1">Posizione</p>
          <div className="flex h-3 overflow-hidden rounded-sm border border-line" aria-hidden>
            {stances.map((key) => (
              <span key={key} style={{ width: `${(100 * group.stance[key]) / group.relevant}%`, background: STANCES[key][theme] }} />
            ))}
          </div>
          <ul className="mt-1 flex flex-wrap gap-x-4 gap-y-1">
            {stances.map((key) => (
              <li key={key} className="meta num flex items-center gap-1.5">
                <span className="dot" style={{ background: STANCES[key][theme] }} />
                {STANCES[key].label} {fmt.int(group.stance[key])}
              </li>
            ))}
          </ul>
        </div>
      )}
      {group.frames.length > 0 && (
        <p className="meta">
          <strong>Frame:</strong> {group.frames.map((frame) => `${frame.name} (${frame.count})`).join(" · ")}
        </p>
      )}
      {group.words.length > 0 && (
        <div>
          <p className="meta mb-1">Parole più caratteristiche (in quanti dei post trovati)</p>
          <ul className="flex flex-wrap gap-1">
            {group.words.map((item) => <li key={item.word} className="chip num">{item.word} {item.count}</li>)}
          </ul>
        </div>
      )}
      <p className={group.flagged ? "warn" : "meta"}>
        {group.flagged ? `${fmt.int(group.flagged)} post segnalati per linguaggio discriminatorio` : "Nessuna segnalazione nei post letti"}
      </p>
    </section>
  );
}

function Quote({ item, label, byParty, onOpen }: { item: Schemas["Flagged"] | Schemas["Example"]; label: string; byParty: boolean; onOpen: () => void }) {
  return (
    <li className="border-t border-line py-2">
      <blockquote className="prose-serif">«{item.quote}»</blockquote>
      <p className="meta flex flex-wrap items-center gap-x-3">
        {byParty ? <Party name={item.group} /> : item.group}
        <span>{fmt.date(item.date)}</span>
        <span>{label}</span>
        <button type="button" className="link" onClick={onOpen}>Leggi il post</button>
      </p>
    </li>
  );
}

/** What the model found in the posts it read, with the evidence one click away. */
export default function ReadingView({ reading, byParty, q }: { reading: Schemas["Reading"]; byParty: boolean; q?: string }) {
  const [post, setPost] = useState<string | null>(null);
  const close = useCallback(() => setPost(null), []);
  return (
    <div className="stack">
      <p className="meta">
        Posizione misurata verso: <strong>{reading.target}</strong>
        {reading.other_posts > 0 && ` · ${fmt.int(reading.other_posts)} post di gruppi minori non letti`}
        {reading.unread > 0 && ` · ${fmt.int(reading.unread)} post non annotati (richiesta rifiutata o incompleta): i conteggi possono essere sottostimati`}
        {reading.unverified > 0 && ` · ${fmt.int(reading.unverified)} segnalazioni scartate perché senza citazione letterale`}
      </p>
      <div className="grid gap-3 md:grid-cols-2">
        {reading.groups.map((group) => <Group key={group.name} group={group} byParty={byParty} />)}
      </div>
      {reading.flagged.length > 0 && (
        <details className="panel" open>
          <summary className="cursor-pointer font-semibold">Segnalazioni da verificare ({fmt.int(reading.flagged.length)})</summary>
          <p className="meta my-2">Indicazioni automatiche: leggi il post intero prima di trarre conclusioni.</p>
          <ul>
            {reading.flagged.map((item) => (
              <Quote key={item.post_id} item={item} byParty={byParty} onOpen={() => setPost(item.post_id)}
                label={`${MECHANISMS[item.mechanism] ?? item.mechanism}${item.target && ` · verso ${item.target}`}`} />
            ))}
          </ul>
        </details>
      )}
      {reading.examples.length > 0 && (
        <details className="panel">
          <summary className="cursor-pointer font-semibold">Come ne parlano: citazioni ({fmt.int(reading.examples.length)})</summary>
          <ul className="mt-2">
            {reading.examples.map((item) => (
              <Quote key={item.post_id} item={item} byParty={byParty} onOpen={() => setPost(item.post_id)}
                label={`Posizione: ${STANCES[item.stance as Stance].label.toLowerCase()}`} />
            ))}
          </ul>
        </details>
      )}
      {post && <PostPanel id={post} q={q} onClose={close} />}
    </div>
  );
}
