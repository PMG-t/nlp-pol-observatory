import type { Schemas } from "./client";
import { fmt } from "./format";

export const LABEL = { si: "Sì", no: "No", incerto: "Incerto" } as const;
export type Label = keyof typeof LABEL;

export const STRATUM: Record<string, string> = { random: "casuale", candidate: "candidato", all: "ambito intero" };

export const STATUS: Record<string, string> = {
  running: "In corso",
  paused: "In pausa",
  partial: "Incompleta",
  completed: "Completata",
};

export const usd = (value: number) =>
  `${value.toLocaleString("it-IT", { minimumFractionDigits: 2, maximumFractionDigits: value < 1 ? 4 : 2 })} $`;

/** Share of positive posts among those annotated; uncertain ones stay in the denominator. */
export const share = (tally: Schemas["Tally"]) => (tally.annotated ? fmt.pct(tally.si / tally.annotated) : "—");

export const EMPTY_CRITERION: Schemas["Criterion"] = { name: "", criterion: "", include: "", exclude: "" };

export const CLIMATE_EXAMPLE: Schemas["Criterion"] = {
  name: "Crisi climatica",
  criterion:
    "Il post parla del cambiamento climatico, dei suoi effetti o delle politiche per affrontarlo (emissioni, transizione energetica ed ecologica).",
  include:
    "Eventi estremi (alluvioni, siccità, ondate di calore) collegati al clima; rinnovabili, emissioni, accordi sul clima; anche posizioni critiche o scettiche sulle politiche climatiche.",
  exclude:
    "«Clima» in senso figurato (clima politico, clima di odio); meteo senza riferimento al cambiamento climatico; tutela ambientale o degli animali senza legame con il clima.",
};
