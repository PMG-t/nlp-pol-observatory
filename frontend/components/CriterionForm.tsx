"use client";

import { useState } from "react";

import type { Schemas } from "@/lib/client";

const FIELDS = [
  { key: "criterion", label: "Definizione: quando un post soddisfa il criterio?", rows: 3, required: true },
  { key: "include", label: "Includi (casi che contano)", rows: 2, required: false },
  { key: "exclude", label: "Escludi (falsi positivi prevedibili)", rows: 2, required: false },
] as const;

type Props = {
  initial: Schemas["Criterion"];
  submitLabel: string;
  pending: boolean;
  error?: string;
  onSubmit: (criterion: Schemas["Criterion"]) => void;
};

export default function CriterionForm({ initial, submitLabel, pending, error, onSubmit }: Props) {
  const [value, setValue] = useState(initial);
  return (
    <form className="panel stack" onSubmit={(e) => { e.preventDefault(); onSubmit(value); }}>
      <label className="stack">
        <span className="meta">Nome</span>
        <input className="control" required minLength={2} maxLength={120} value={value.name} onChange={(e) => setValue({ ...value, name: e.target.value })} />
      </label>
      {FIELDS.map((field) => (
        <label key={field.key} className="stack">
          <span className="meta">{field.label}</span>
          <textarea className="control h-auto! w-full py-2" rows={field.rows} required={field.required} minLength={field.required ? 10 : undefined} maxLength={1500} value={value[field.key]} onChange={(e) => setValue({ ...value, [field.key]: e.target.value })} />
        </label>
      ))}
      {error && <p className="warn" role="alert">{error}</p>}
      <button className="btn btn-primary self-start" type="submit" disabled={pending}>{submitLabel}</button>
    </form>
  );
}
