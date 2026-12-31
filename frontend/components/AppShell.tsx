"use client";

import { Bookmark, BookOpenText, ChartColumn, Columns3, Compass, FlaskConical, LayoutDashboard, MessageSquare, Network, PanelLeftClose, PanelLeftOpen, Settings2 } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";

import { useCorpusStatus, usePreferences, type Density, type ThemeChoice } from "@/app/providers";
import { fmt } from "@/lib/format";
import CorpusGate from "./CorpusGate";
import SearchPalette from "./SearchPalette";

const NAV = [
  { href: "/workspace", label: "Canvas investigativo", icon: Network },
  { href: "/", label: "Mappa semantica", icon: LayoutDashboard },
  { href: "/concepts", label: "Concept Explorer", icon: Network },
  { href: "/explore", label: "Esplora", icon: Compass },
  { href: "/compare", label: "Confronta", icon: Columns3 },
  { href: "/analyst", label: "Chiedi", icon: MessageSquare },
  { href: "/statistics", label: "Statistiche", icon: LayoutDashboard },
  { href: "/analyze", label: "Analizza", icon: ChartColumn },
  { href: "/lab", label: "Laboratorio", icon: FlaskConical },
  { href: "/analyses", label: "Analisi salvate", icon: Bookmark },
  { href: "/methodology", label: "Metodologia", icon: BookOpenText },
];
const PLANNED = ["Approfondimenti"];

function Preferences() {
  const { themeChoice, setThemeChoice, density, setDensity } = usePreferences();
  return (
    <details className="relative">
      <summary className="btn btn-ghost list-none" aria-label="Tema e densità"><Settings2 size={16} aria-hidden /></summary>
      <div className="panel stack absolute right-0 z-30 mt-1 w-56 bg-raised shadow-lg">
        <label className="stack">
          <span className="meta">Tema</span>
          <select className="control" value={themeChoice} onChange={(e) => setThemeChoice(e.target.value as ThemeChoice)}>
            <option value="system">Come il sistema</option>
            <option value="light">Chiaro</option>
            <option value="dark">Scuro</option>
          </select>
        </label>
        <label className="stack">
          <span className="meta">Densità</span>
          <select className="control" value={density} onChange={(e) => setDensity(e.target.value as Density)}>
            <option value="comfortable">Confortevole</option>
            <option value="standard">Standard</option>
            <option value="compact">Compatta</option>
          </select>
        </label>
      </div>
    </details>
  );
}

export default function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(false);
  const [workspaceNav,setWorkspaceNav] = useState(false);
  const immersive = pathname === "/workspace";
  const { data: status } = useCorpusStatus();
  const comments = status?.stages.find((s) => s.id === "comments");

  useEffect(() => setCollapsed(localStorage.getItem("obs.nav") === "collapsed"), []);
  const toggle = () => {
    localStorage.setItem("obs.nav", collapsed ? "open" : "collapsed");
    setCollapsed(!collapsed);
  };

  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-20 flex items-center gap-3 border-b border-line bg-surface px-3 py-2">
        <Link href="/" className="shrink-0 font-serif text-base font-bold no-underline">
          <span className="text-accent">▍</span>Osservatorio <span className="hidden sm:inline">NLP-POL</span>
        </Link>
        <div className="flex min-w-0 flex-1 justify-center"><SearchPalette /></div>
        {status && (
          <Link href="/methodology" className="meta hidden shrink-0 no-underline lg:block" title="Revisione della sorgente">
            Snapshot {status.snapshot.core.revision.slice(0, 7)}
            {comments?.state === "loading" && " · reazioni in lettura…"}
          </Link>
        )}
        {immersive && <button className="btn btn-ghost" onClick={()=>setWorkspaceNav(v=>!v)} aria-label={workspaceNav?"Nascondi navigazione":"Mostra navigazione"}>{workspaceNav?<PanelLeftClose size={16}/>:<PanelLeftOpen size={16}/>}</button>}
        <Preferences />
      </header>
      <div className="flex min-h-0 flex-1 flex-col md:flex-row">
        {(!immersive||workspaceNav)&&<nav aria-label="Navigazione principale" className={`flex shrink-0 gap-1 overflow-x-auto [scrollbar-width:none] border-b border-line px-2 py-2 md:sticky md:top-[50px] md:h-[calc(100vh-50px)] md:self-start md:overflow-y-auto md:flex-col md:border-r md:border-b-0 ${collapsed ? "md:w-14" : "md:w-52"}`}>
          {NAV.map(({ href, label, icon: Icon }) => {
            const current = href === "/" ? pathname === "/" : pathname.startsWith(href) || (href === "/explore" && pathname.startsWith("/entities"));
            return (
              <Link key={href} href={href} title={label} aria-current={current ? "page" : undefined} className={`flex shrink-0 items-center gap-2 rounded px-3 py-2 no-underline ${current ? "bg-selection font-semibold" : "hover:bg-subtle"}`}>
                <Icon size={16} aria-hidden />
                <span className={collapsed ? "md:sr-only" : ""}>{label}</span>
              </Link>
            );
          })}
          {!collapsed && (
            <ul className="mt-3 hidden border-t border-line pt-2 md:block" aria-label="Aree non ancora disponibili">
              {PLANNED.map((label) => (
                <li key={label} className="px-3 py-1 text-muted opacity-60" title="Non ancora disponibile">{label} <span className="text-xs">· in sviluppo</span></li>
              ))}
            </ul>
          )}
          <button className="btn btn-ghost mt-auto hidden self-start md:inline-flex" onClick={toggle} aria-label={collapsed ? "Espandi navigazione" : "Comprimi navigazione"}>
            {collapsed ? <PanelLeftOpen size={16} aria-hidden /> : <PanelLeftClose size={16} aria-hidden />}
          </button>
        </nav>}
        <main className={immersive?"min-w-0 flex-1 overflow-hidden":"min-w-0 flex-1 px-4 py-5 lg:px-8"}>
          {pathname === "/methodology" ? children : <CorpusGate>{children}</CorpusGate>}
          {!immersive&&<footer className="meta mt-10 border-t border-line pt-3">
            Fonte: NLP-POL, post Instagram di figure politiche italiane e reazioni raccolte (CC BY 4.0). Non è un campione
            dell&apos;elettorato né un censimento della comunicazione politica.
            {comments?.rows != null && ` Commenti aggregati: ${fmt.int(comments.rows)}.`}
          </footer>}
        </main>
      </div>
    </div>
  );
}
