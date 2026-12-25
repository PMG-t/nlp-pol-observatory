"use client";

import { useMutation } from "@tanstack/react-query";
import { useRouter } from "next/navigation";

import { send, type Schemas } from "@/lib/client";
import { fmt } from "@/lib/format";
import { usd } from "@/lib/lab";

/** Paid runs are always two steps: see the estimate, then start. */
export default function RunLauncher({ request, label }: { request: Schemas["LabRequest"]; label: string }) {
  const router = useRouter();
  const estimate = useMutation({
    mutationFn: (body: Schemas["LabRequest"]) => send<Schemas["LabEstimate"]>("POST", "/lab/estimate", body),
  });
  const start = useMutation({
    mutationFn: () => send<Schemas["LabRun"]>("POST", "/lab/runs", request),
    onSuccess: (run) => router.push(`/lab/runs/${run.id}`),
  });
  // An estimate is only valid for the request it was computed on.
  const current = estimate.data && JSON.stringify(estimate.variables) === JSON.stringify(request) ? estimate.data : null;
  const remaining = current ? Math.max(current.budget_usd - current.spent_usd, 0) : 0;
  const blocked = current && (!current.key_configured || !current.eligible || current.estimated_cost_usd > remaining);

  return (
    <div className="stack">
      <button className="btn self-start" disabled={estimate.isPending} onClick={() => { start.reset(); estimate.mutate(request); }}>
        {estimate.isPending ? "Calcolo della stima…" : "Calcola la stima"}
      </button>
      {current && (
        <div className="stack" role="status">
          <p className="num">
            <strong>{fmt.int(current.posts)}</strong> post da esaminare su {fmt.int(current.eligible)} con testo;{" "}
            {request.kind === "sample" ? "al massimo " : ""}{fmt.int(current.to_classify)} testi da inviare a {current.model}. Costo stimato <strong>{usd(current.estimated_cost_usd)}</strong>,
            disponibile {usd(remaining)} di {usd(current.budget_usd)}.
          </p>
          {!current.key_configured && <p className="warn">Chiave OpenAI non configurata.</p>}
          {current.estimated_cost_usd > remaining && <p className="warn">La stima supera il tetto residuo: alza OBS_ANNOTATION_BUDGET_USD in .env o restringi l&apos;ambito.</p>}
          <button className="btn btn-primary self-start" disabled={!!blocked || start.isPending} onClick={() => start.mutate()}>
            {start.isPending ? "Preparazione…" : label}
          </button>
        </div>
      )}
      {(estimate.error || start.error) && <p className="warn" role="alert">{(estimate.error ?? start.error)!.message}</p>}
    </div>
  );
}
