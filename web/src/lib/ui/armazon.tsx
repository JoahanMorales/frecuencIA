import type { CSSProperties, ReactNode } from "react";

import { AvisoTamizaje } from "./AvisoTamizaje";

// ---------- Marca ----------
export function Marca({ tam = "md" }: { tam?: "sm" | "md" }) {
  const alto = tam === "sm" ? 22 : 28;
  return (
    <a href="#/" className="marca flex items-center gap-2 no-underline" aria-label="Pulso Urbano, inicio" style={{ color: "var(--accent)" }}>
      <svg width={alto * 1.4} height={alto} viewBox="0 0 40 28" aria-hidden="true">
        <rect x="11" y="3" width="10" height="22" rx="1.5" fill="none" stroke="var(--accent)" strokeWidth="2.5" />
        <path d="M14 9h4M14 14h4M14 19h4" stroke="var(--accent)" strokeWidth="2" />
        <path d="M24 14h3l2-6 3 12 2-6h4" fill="none" stroke="var(--coral)" strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" />
      </svg>
      <span style={{ fontFamily: "var(--display)", fontSize: tam === "sm" ? 24 : 30, letterSpacing: "0.02em", lineHeight: 1 }}>
        Pulso Urbano
      </span>
    </a>
  );
}

// ---------- NavBar: vistas en control segmentado ----------
export type EntradaNav = { href: string; texto: string; activo?: boolean };

export function NavBar({ entradas, extremo }: { entradas: EntradaNav[]; extremo?: ReactNode }) {
  return (
    <header
      className="navbar no-print flex flex-wrap items-center gap-x-6 gap-y-2"
      style={{ padding: "10px 24px", background: "var(--surface)", borderBottom: "1px solid var(--line)" }}
    >
      <Marca />
      <nav aria-label="Vistas" className="order-3 w-full min-w-0 sm:order-none sm:w-auto">
        <ul
          className="m-0 flex list-none gap-1 p-1"
          style={{ background: "var(--tint)", borderRadius: "var(--radius-sm)", overflowX: "auto" }}
        >
          {entradas.map((e) => (
            <li key={e.href} className="flex-1 sm:flex-none">
              <a
                href={e.href}
                aria-current={e.activo ? "page" : undefined}
                className="block text-center no-underline"
                style={{
                  padding: "6px 10px",
                  borderRadius: 4,
                  fontSize: 16,
                  fontWeight: 600,
                  whiteSpace: "nowrap",
                  color: e.activo ? "var(--accent-ink)" : "var(--accent)",
                  background: e.activo ? "var(--accent)" : "transparent",
                }}
              >
                {e.texto}
              </a>
            </li>
          ))}
        </ul>
      </nav>
      <div className="ml-auto flex items-center gap-3">{extremo}</div>
    </header>
  );
}

// ---------- AppShell: barra, aviso de tamizaje y contenido. Ninguna vista arma su propio encabezado. ----------
export function AppShell({ nav, children, conAviso = true }: { nav: ReactNode; children: ReactNode; conAviso?: boolean }) {
  return (
    <div className="app-shell flex min-h-[100dvh] flex-col lg:h-[100dvh]" style={{ background: "var(--bg)" }}>
      {nav}
      {conAviso && (
        <div style={{ padding: "8px 24px 0" }}>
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
    <div className="page-header flex flex-wrap items-end justify-between gap-3" style={{ padding: "10px 24px 10px" }}>
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-3">
          <h1 style={{ margin: 0, fontFamily: "var(--display)", fontWeight: 400, fontSize: 40, lineHeight: 1, letterSpacing: "0.01em", color: "var(--text)" }}>
            {titulo}
          </h1>
          {insignia}
        </div>
        {subtitulo && <div style={{ marginTop: 2, fontSize: 17, color: "var(--text-2)" }}>{subtitulo}</div>}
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
        style={{ padding: "0 24px 16px", ...style }}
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
      <div className="layout-detalle grid gap-4 lg:grid-cols-[minmax(0,1fr)_360px]" style={{ padding: "0 24px 16px", ...style }}>
        <div className="min-w-0 lg:col-start-1">{heroe}</div>
        {panel && <aside className="flex min-w-0 flex-col gap-3 lg:col-start-2 lg:row-span-2 lg:row-start-1">{panel}</aside>}
        {children && <div className="flex min-w-0 flex-col gap-4 lg:col-start-1">{children}</div>}
      </div>
    );
  }
  return (
    <div className="layout-flujo flex w-full flex-col gap-4" style={{ padding: "0 24px 16px", ...style }}>
      {children}
      {heroe}
    </div>
  );
}

// ---------- Pasos de un flujo ----------
export function Pasos({ pasos, actual }: { pasos: string[]; actual: number }) {
  return (
    <ol className="pasos m-0 flex list-none flex-wrap gap-2 p-0" aria-label="Pasos">
      {pasos.map((p, i) => {
        const estado = i < actual ? "hecho" : i === actual ? "actual" : "pendiente";
        return (
          <li
            key={p}
            aria-current={estado === "actual" ? "step" : undefined}
            className="flex items-center gap-2"
            style={{
              fontSize: 16,
              fontWeight: 600,
              padding: "6px 12px",
              borderRadius: 999,
              background: estado === "actual" ? "var(--accent)" : "var(--surface)",
              color: estado === "actual" ? "var(--accent-ink)" : estado === "hecho" ? "var(--accent)" : "var(--text-2)",
              border: `1px solid ${estado === "pendiente" ? "var(--line)" : "var(--accent)"}`,
            }}
          >
            <span className="num">{i + 1}</span> {p}
          </li>
        );
      })}
    </ol>
  );
}
