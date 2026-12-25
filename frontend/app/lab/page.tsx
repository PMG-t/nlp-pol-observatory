"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import CriterionForm from "@/components/CriterionForm";
import { api, send, type Schemas } from "@/lib/client";
import { CLIMATE_EXAMPLE, EMPTY_CRITERION } from "@/lib/lab";

export default function Lab() {
  const router = useRouter();
  const client = useQueryClient();
  const [draft, setDraft] = useState<Schemas["Criterion"] | null>(null);
  const { data, error } = useQuery({
    queryKey: ["lab", "definitions"],
    queryFn: ({ signal }) => api<Schemas["CriterionVersion"][]>("/lab/definitions", undefined, signal),
    retry: false,
  });
  const create = useMutation({
    mutationFn: (criterion: Schemas["Criterion"]) => send<Schemas["Definition"]>("POST", "/lab/definitions", criterion),
    onSuccess: (definition) => {
      client.invalidateQueries({ queryKey: ["lab"] });
      router.push(`/lab/${definition.id}`);
    },
  });
  return (
    <div className="stack max-w-4xl">
      <h1>Laboratorio</h1>
      <p className="lede">
        Scrivi un criterio, provalo su un campione di post reali, controlla le risposte e solo dopo estendilo. Le
        classificazioni sono automatiche ed esplorative: non sono prove.
      </p>
      {error && <p className="warn" role="alert">{error.message}</p>}
      {data && data.length > 0 && (
        <ul className="stack">
          {data.map((v) => (
            <li key={v.definition_id}>
              <Link href={`/lab/${v.definition_id}`} className="panel block no-underline hover:border-accent">
                <h3>{v.name} <span className="tag">versione {v.number}</span></h3>
                <p className="meta">{v.criterion}</p>
              </Link>
            </li>
          ))}
        </ul>
      )}
      {draft ? (
        <>
          <h2>Nuovo criterio</h2>
          <CriterionForm key={draft.name} initial={draft} submitLabel="Salva criterio" pending={create.isPending} error={create.error?.message} onSubmit={create.mutate} />
          <button className="link self-start text-sm" onClick={() => setDraft(null)}>Annulla</button>
        </>
      ) : (
        <div className="flex flex-wrap gap-2">
          <button className="btn btn-primary" onClick={() => setDraft(EMPTY_CRITERION)}>Nuovo criterio</button>
          <button className="btn" onClick={() => setDraft(CLIMATE_EXAMPLE)}>Parti dall&apos;esempio «Crisi climatica»</button>
        </div>
      )}
    </div>
  );
}
