export type Theme = "light" | "dark";

// Conventional party colours used only to identify series; they carry no judgement.
const PARTY: Record<string, [light: string, dark: string]> = {
  "Fratelli d'Italia": ["#1f3f7c", "#6c93da"],
  Lega: ["#1b8043", "#4fbf7a"],
  "Partito Democratico": ["#d0332e", "#f26a5f"],
  "Movimento 5 Stelle": ["#c99400", "#f2c23c"],
  "Forza Italia": ["#2a86cc", "#6dbcf2"],
  Azione: ["#0f7383", "#44b9c9"],
  "Italia Viva": ["#c23f87", "#ef7bbb"],
  "Alleanza Verdi e Sinistra": ["#5c8a17", "#9ccc55"],
  "Noi Moderati": ["#5a5fae", "#9a9ee8"],
  "+Europa": ["#7b3fa3", "#bb85e0"],
  "Sinistra Italiana": ["#8b1d3a", "#d8627f"],
  Misto: ["#77736c", "#a9a49a"],
};

export function partyColor(party: string, theme: Theme): string {
  return (PARTY[party] ?? PARTY.Misto)[theme === "dark" ? 1 : 0];
}

export const SENTIMENT = {
  positive: { label: "Positivo", light: "#2f7d5b", dark: "#78d5a5" },
  neutral: { label: "Neutro", light: "#a39e94", dark: "#8d887f" },
  negative: { label: "Negativo", light: "#a8452f", dark: "#f0906f" },
} as const;

export const HATE = {
  acceptable: "Accettabile",
  inappropriate: "Inappropriato",
  offensive: "Offensivo",
  violent: "Violento",
} as const;
