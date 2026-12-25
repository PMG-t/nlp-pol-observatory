"use client";

import { SlidersHorizontal, X } from "lucide-react";
import { useEffect, useState } from "react";

import { useData } from "@/app/providers";
import type { Schemas } from "@/lib/client";
import { fmt } from "@/lib/format";
import type { Filters } from "@/lib/filters";
import { SENTIMENT } from "@/lib/palette";

type Props = {
  filters: Filters;
  onChange: (patch: Partial<Filters>) => void;
  onReset: () => void;
  fields?: ("q" | "party" | "topic" | "period" | "sentiment" | "comments")[];
  placeholder?: string;
};

export function PeriodPresets({ filters, onChange }: Pick<Props, "filters" | "onChange">) {
  const is2025 = filters.date_from === "2025-01-01" && filters.date_to === "2025-12-31";
  return (
    <div className="flex gap-1" role="group" aria-label="Periodo rapido">
      <button className="btn" aria-pressed={!filters.date_from && !filters.date_to} onClick={() => onChange({ date_from: "", date_to: "" })}>Tutto</button>
      <button className="btn" aria-pressed={is2025} onClick={() => onChange({ date_from: "2025-01-01", date_to: "2025-12-31" })}>2025</button>
    </div>
  );
}

export default function FilterBar({ filters, onChange, onReset, placeholder, fields = ["q", "party", "topic", "period", "sentiment", "comments"] }: Props) {
  const { data: facets } = useData<Schemas["Facets"]>("/facets");
  const { data: profiles } = useData<Schemas["ProfileList"]>("/profiles", undefined, filters.profile.length > 0);
  const [text, setText] = useState(filters.q);
  const [open, setOpen] = useState(false);
  useEffect(() => setText(filters.q), [filters.q]);

  const has = (field: (typeof fields)[number]) => fields.includes(field);
  const chips: { key: string; label: string; remove: () => void }[] = [
    ...(filters.q ? [{ key: "q", label: `Testo: ${filters.q}`, remove: () => onChange({ q: "" }) }] : []),
    ...filters.party.map((v) => ({ key: `party-${v}`, label: v, remove: () => onChange({ party: filters.party.filter((x) => x !== v) }) })),
    ...filters.profile.map((v) => ({ key: `profile-${v}`, label: profiles?.items.find((p) => p.id === v)?.name ?? "Profilo", remove: () => onChange({ profile: filters.profile.filter((x) => x !== v) }) })),
    ...filters.topic.map((v) => ({ key: `topic-${v}`, label: `Tema: ${v}`, remove: () => onChange({ topic: filters.topic.filter((x) => x !== v) }) })),
    ...(filters.date_from || filters.date_to ? [{ key: "period", label: `Periodo: ${filters.date_from ? fmt.date(filters.date_from) : "inizio"} – ${filters.date_to ? fmt.date(filters.date_to) : "fine"}`, remove: () => onChange({ date_from: "", date_to: "" }) }] : []),
    ...(filters.sentiment ? [{ key: "sentiment", label: `Tono: ${SENTIMENT[filters.sentiment as keyof typeof SENTIMENT]?.label}`, remove: () => onChange({ sentiment: "" }) }] : []),
    ...(filters.min_comments ? [{ key: "comments", label: `Almeno ${filters.min_comments} commenti`, remove: () => onChange({ min_comments: "" }) }] : []),
  ];

  return (
    <div className="stack">
      {has("q") && (
        <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); onChange({ q: text.trim() }); }}>
          <input className="control flex-1" value={text} onChange={(e) => setText(e.target.value)} placeholder={placeholder ?? 'Cerca nelle caption: parole, "frase esatta", -escludi'} aria-label="Cerca nelle caption" />
          <button className="btn btn-primary" type="submit">Cerca</button>
        </form>
      )}
      {(has("party") || has("topic") || has("period")) && (
        <button className="btn self-start md:hidden" aria-expanded={open} onClick={() => setOpen(!open)}>
          <SlidersHorizontal size={14} aria-hidden /> {open ? "Nascondi filtri" : "Filtri"}
        </button>
      )}
      <div className={`flex-wrap items-end gap-2 md:flex ${open ? "flex" : "hidden"}`}>
        {has("party") && (
          <select className="control" value="" aria-label="Aggiungi partito" onChange={(e) => e.target.value && onChange({ party: [...filters.party, e.target.value] })}>
            <option value="">+ Partito</option>
            {facets?.parties.filter((p) => !filters.party.includes(p.party)).map((p) => <option key={p.party} value={p.party}>{p.party} ({fmt.int(p.posts)})</option>)}
          </select>
        )}
        {has("topic") && (
          <select className="control" value="" aria-label="Aggiungi tema" title="Temi legacy della sorgente" onChange={(e) => e.target.value && onChange({ topic: [...filters.topic, e.target.value] })}>
            <option value="">+ Tema (legacy)</option>
            {facets?.topics.filter((t) => !filters.topic.includes(t.topic)).map((t) => <option key={t.topic} value={t.topic}>{t.topic} ({fmt.int(t.posts)})</option>)}
          </select>
        )}
        {has("period") && (
          <>
            <PeriodPresets filters={filters} onChange={onChange} />
            <label className="meta flex items-center gap-1">Dal <input type="date" className="control" value={filters.date_from} max={filters.date_to || undefined} onChange={(e) => onChange({ date_from: e.target.value })} /></label>
            <label className="meta flex items-center gap-1">al <input type="date" className="control" value={filters.date_to} min={filters.date_from || undefined} onChange={(e) => onChange({ date_to: e.target.value })} /></label>
          </>
        )}
        {has("sentiment") && (
          <select className="control" value={filters.sentiment} aria-label="Tono prevalente (legacy)" title="Etichetta legacy non validata" onChange={(e) => onChange({ sentiment: e.target.value })}>
            <option value="">Tono: tutti</option>
            {Object.entries(SENTIMENT).map(([k, v]) => <option key={k} value={k}>Tono {v.label.toLowerCase()} (legacy)</option>)}
          </select>
        )}
        {has("comments") && (
          <select className="control" value={filters.min_comments} aria-label="Commenti minimi" onChange={(e) => onChange({ min_comments: e.target.value })}>
            <option value="">Commenti: qualsiasi</option>
            {[1, 10, 50, 100].map((n) => <option key={n} value={n}>Almeno {n} {n === 1 ? "commento" : "commenti"}</option>)}
          </select>
        )}
      </div>
      {chips.length > 0 && (
        <div className="flex flex-wrap items-center gap-2" aria-label="Filtri attivi">
          {chips.map((chip) => (
            <span key={chip.key} className="chip">
              {chip.label}
              <button className="rounded p-0.5 hover:bg-surface" onClick={chip.remove} aria-label={`Rimuovi filtro ${chip.label}`}><X size={12} aria-hidden /></button>
            </span>
          ))}
          <button className="link text-sm" onClick={onReset}>Azzera filtri</button>
        </div>
      )}
    </div>
  );
}
