"use client";

import { Search } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";

import { useData } from "@/app/providers";
import type { Schemas } from "@/lib/client";
import { filterParams } from "@/lib/filters";

type Option = { id: string; kind: string; label: string; hint?: string; href: string };

export default function SearchPalette() {
  const router = useRouter();
  const dialog = useRef<HTMLDialogElement>(null);
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const needle = query.trim();
  const params = useMemo(() => new URLSearchParams({ q: needle.slice(0, 80) }), [needle]);
  const { data } = useData<Schemas["Suggestions"]>("/suggest", params, needle.length >= 2);

  const open = () => {
    setQuery("");
    setActive(0);
    dialog.current?.showModal();
  };

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        if (dialog.current?.open) dialog.current.close();
        else open();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const options: Option[] = needle
    ? [
        { id: "text", kind: "Testo", label: `Cerca "${needle}" nei post`, href: `/explore?${filterParams({ q: needle })}` },
        { id: "meaning", kind: "Significato", label: `Post vicini a "${needle}"`, hint: "ricerca semantica", href: `/explore?mode=meaning&${filterParams({ q: needle })}` },
        ...(needle.length >= 2 ? (data?.profiles ?? []) : []).map((p) => ({ id: p.id, kind: "Profilo", label: p.name, hint: `@${p.handle} · ${p.party}`, href: `/entities/${p.id}` })),
        ...(needle.length >= 2 ? (data?.parties ?? []) : []).map((party) => ({ id: party, kind: "Partito", label: party, hint: "post degli affiliati", href: `/explore?${filterParams({ party: [party] })}` })),
      ]
    : [];

  const go = (option: Option) => {
    dialog.current?.close();
    router.push(option.href);
  };

  return (
    <>
      <button className="btn min-w-0 flex-1 justify-start sm:max-w-md" onClick={open} aria-label="Ricerca universale">
        <Search size={14} aria-hidden />
        <span className="truncate text-muted">Cerca post, persone, partiti</span>
        <kbd className="tag ml-auto hidden sm:inline">Ctrl K</kbd>
      </button>
      <dialog
        ref={dialog}
        className="mx-auto mt-[10vh] w-[min(640px,92vw)] rounded-md border border-line bg-raised p-0 text-fg backdrop:bg-black/40"
        onClick={(e) => e.target === dialog.current && dialog.current?.close()}
      >
        <form
          className="stack p-3"
          onSubmit={(e) => {
            e.preventDefault();
            if (options[active]) go(options[active]);
          }}
        >
          <input
            autoFocus
            className="control w-full"
            placeholder='Parole, "frase esatta", -escludi, nome o partito'
            value={query}
            aria-label="Termine di ricerca"
            onChange={(e) => {
              setQuery(e.target.value);
              setActive(0);
            }}
            onKeyDown={(e) => {
              if (e.key === "ArrowDown" || e.key === "ArrowUp") {
                e.preventDefault();
                const step = e.key === "ArrowDown" ? 1 : -1;
                setActive((a) => (options.length ? (a + step + options.length) % options.length : 0));
              }
            }}
          />
          <ul role="listbox" aria-label="Suggerimenti">
            {options.map((option, i) => (
              <li key={`${option.kind}-${option.id}`} role="option" aria-selected={i === active}>
                <button type="button" className={`flex w-full gap-3 rounded px-2 py-1.5 text-left ${i === active ? "bg-selection" : ""}`} onMouseEnter={() => setActive(i)} onClick={() => go(option)}>
                  <span className="meta w-14 shrink-0">{option.kind}</span>
                  <span>{option.label}</span>
                  {option.hint && <span className="meta ml-auto truncate">{option.hint}</span>}
                </button>
              </li>
            ))}
          </ul>
          <p className="meta">«Testo» cerca le parole; «Significato» ordina i post per vicinanza semantica.</p>
        </form>
      </dialog>
    </>
  );
}
