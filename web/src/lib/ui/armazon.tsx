import type { CSSProperties, ReactNode } from "react";

import { AvisoTamizaje } from "./AvisoTamizaje";

// ---------- Marca ----------
export function Marca({ tam = "md" }: { tam?: "sm" | "md" }) {
  const alto = tam === "sm" ? 20 : 24;
  return (
    <a href="#/" className={`marca marca-${tam}`} aria-label="Pulso Urbano, inicio">
      <svg width={alto * 1.4} height={alto} viewBox="0 0 40 28" aria-hidden="true">
        <rect x="3" y="3" width="11" height="22" fill="none" stroke="var(--accent)" strokeWidth="2.5" />
        <path d="M6.5 9h4M6.5 14h4M6.5 19h4" stroke="var(--accent)" strokeWidth="2" />
        <path d="M17 14h4l2.5-7 4 14 2.5-7h7" fill="none" stroke="var(--coral)" strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" />
      </svg>
      <span className="marca-nombre">Pulso Urbano</span>
    </a>
  );
}

// ---------- NavBar: las vistas como pestañas de texto; la activa lleva la raya del acento ----------
export type EntradaNav = { href: string; texto: string; activo?: boolean };

export function NavBar({ entradas, extremo }: { entradas: EntradaNav[]; extremo?: ReactNode }) {
  return (
    <header className="navbar no-print">
      <Marca />
      <nav aria-label="Vistas" className="nav-vistas">
        <ul>
          {entradas.map((e) => (
            <li key={e.href}>
              <a href={e.href} aria-current={e.activo ? "page" : undefined} className="nav-enlace">
                {e.texto}
              </a>
            </li>
          ))}
        </ul>
      </nav>
      {extremo && <div className="ml-auto flex items-center gap-3">{extremo}</div>}
    </header>
  );
}

// ---------- AppShell: barra, aviso de tamizaje y contenido. Ninguna vista arma su propio encabezado. ----------
export function AppShell({ nav, children, conAviso = true }: { nav: ReactNode; children: ReactNode; conAviso?: boolean }) {
  return (
    <div className="app-shell flex min-h-[100dvh] flex-col lg:h-[100dvh]" style={{ background: "var(--bg)" }}>
      {nav}
      {conAviso && (
        <div className="aviso-franja">
          <AvisoTamizaje compacto />
        </div>
      )}
      <main id="contenido" className="flex min-h-0 flex-1 flex-col lg:overflow-auto">
        {children}
      </main>
    </div>
  );
}

// ---------- PageHeader ----------
export function PageHeader({
  titulo,
  subtitulo,
  acciones,
  insignia,
}: {
  titulo: string;
  subtitulo?: ReactNode;
  acciones?: ReactNode;
  insignia?: ReactNode;
}) {
  return (
    <div className="page-header">
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="page-titulo">{titulo}</h1>
          {insignia}
        </div>
        {subtitulo && <div className="page-subtitulo">{subtitulo}</div>}
      </div>
      {acciones && <div className="flex flex-wrap items-center gap-2">{acciones}</div>}
    </div>
  );
}

// ---------- PageLayout: una receta por pantalla ----------
export type Receta = "mapa-panel" | "detalle" | "flujo";

export function PageLayout({
  receta,
  heroe,
  panel,
  children,
  style,
}: {
  receta: Receta;
  /** El elemento más grande de la pantalla. */
  heroe: ReactNode;
  /** Columna lateral (mapa-panel y detalle). */
  panel?: ReactNode;
  /** Contenido debajo del héroe (detalle y flujo). */
  children?: ReactNode;
  style?: CSSProperties;
}) {
  if (receta === "mapa-panel") {
    return (
      <div
        className="layout-mapa-panel grid min-h-0 flex-1 gap-4 lg:grid-cols-[minmax(0,1fr)_400px]"
        style={style}
      >
        <div className="relative min-h-[420px] lg:min-h-0">{heroe}</div>
        <aside className="flex min-h-0 flex-col gap-3 lg:overflow-auto" aria-label="Panel lateral">
          {panel}
        </aside>
      </div>
    );
  }
  if (receta === "detalle") {
    return (
      <div className="layout-detalle grid gap-4 lg:grid-cols-[minmax(0,1fr)_360px]" style={style}>
        <div className="min-w-0 lg:col-start-1">{heroe}</div>
        {panel && <aside className="flex min-w-0 flex-col gap-3 lg:col-start-2 lg:row-span-2 lg:row-start-1">{panel}</aside>}
        {children && <div className="flex min-w-0 flex-col gap-4 lg:col-start-1">{children}</div>}
      </div>
    );
  }
  return (
    <div className="layout-flujo flex w-full flex-col gap-4" style={style}>
      {children}
      {heroe}
    </div>
  );
}

// ---------- Pasos de un flujo ----------
export function Pasos({ pasos, actual }: { pasos: string[]; actual: number }) {
  return (
    <ol className="pasos" aria-label="Pasos">
      {pasos.map((p, i) => {
        const estado = i < actual ? "hecho" : i === actual ? "actual" : "pendiente";
        return (
          <li key={p} aria-current={estado === "actual" ? "step" : undefined} className={`paso paso-${estado}`}>
            <span className="num paso-n">{i + 1}</span> {p}
          </li>
        );
      })}
    </ol>
  );
}
