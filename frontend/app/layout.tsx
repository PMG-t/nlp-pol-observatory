import type { Metadata } from "next";
import type { ReactNode } from "react";

import "@fontsource-variable/inter";
import "@fontsource-variable/source-serif-4";

import AppShell from "@/components/AppShell";
import "./globals.css";
import Providers from "./providers";

export const metadata: Metadata = {
  title: { default: "Osservatorio NLP-POL", template: "%s · Osservatorio NLP-POL" },
  description: "Ambiente di inchiesta computazionale sulla comunicazione politica italiana",
};

// Applies the stored theme and density before first paint to avoid a flash.
const PREFERENCES = `try{var t=localStorage.getItem("obs.theme");if(!t||t==="system")t=matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";document.documentElement.dataset.theme=t;document.documentElement.dataset.density=localStorage.getItem("obs.density")||"standard"}catch(e){}`;

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="it" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: PREFERENCES }} />
      </head>
      <body>
        <Providers>
          <AppShell>{children}</AppShell>
        </Providers>
      </body>
    </html>
  );
}
