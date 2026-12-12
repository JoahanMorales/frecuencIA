import type { ButtonHTMLAttributes, CSSProperties, ReactNode } from "react";

type Tam = "sm" | "md";

// ---------- Botón: un solo primario visible por vista ----------
type BotonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variante?: "primario" | "secundario" | "fantasma";
  tam?: Tam;
};
export function Boton({ variante = "secundario", tam = "md", disabled, style, className = "", ...rest }: BotonProps) {
  const base: CSSProperties = {
    fontFamily: "var(--body)",
    fontWeight: 600,
    fontSize: tam === "sm" ? 15 : 17,
    height: tam === "sm" ? 36 : 48,
    padding: tam === "sm" ? "0 14px" : "0 22px",
    borderRadius: "var(--radius-sm)",
    border: "1px solid transparent",
    cursor: disabled ? "not-allowed" : "pointer",
    display: "inline-flex",
    alignItems: "center",
    gap: 8,
    whiteSpace: "nowrap",
    transition: "background-color 150ms ease, border-color 150ms ease",
  };
  const porVariante: Record<string, CSSProperties> = {
    primario: disabled
      ? { background: "var(--disabled)", color: "var(--disabled-ink)" }
      : { background: "var(--accent)", color: "var(--accent-ink)" },
    secundario: {
      background: "var(--surface)",
      color: disabled ? "var(--disabled-ink)" : "var(--accent)",
      borderColor: disabled ? "var(--disabled)" : "var(--accent)",
    },
    fantasma: { background: "transparent", color: disabled ? "var(--disabled-ink)" : "var(--text)" },
  };
  return (
    <button
      {...rest}
      disabled={disabled}
      className={`boton boton-${variante} ${className}`}
      style={{ ...base, ...porVariante[variante], ...style }}
    />
  );
}

// ---------- Superficie: el único nivel de contenedor ----------
export function Superficie({
  children,
  tam = "md",
  className = "",
  style,
  as: Tag = "section",
  ...rest
}: {
  children: ReactNode;
  tam?: Tam;
  className?: string;
  style?: CSSProperties;
  as?: "section" | "div" | "aside" | "article";
  "aria-label"?: string;
}) {
  return (
    <Tag
      {...rest}
      className={`superficie ${className}`}
      style={{
        background: "var(--surface)",
        border: "1px solid var(--line)",
        borderRadius: "var(--radius-md)",
        padding: tam === "sm" ? 12 : 20,
        ...style,
      }}
    >
      {children}
    </Tag>
  );
}

// ---------- Encabezado de sección ----------
export function EncabezadoSeccion({ titulo, accion, tam = "md" }: { titulo: string; accion?: ReactNode; tam?: Tam }) {
  return (
    <div className="flex items-baseline justify-between gap-3" style={{ marginBottom: tam === "sm" ? 8 : 12 }}>
      <h2 style={{ margin: 0, fontSize: tam === "sm" ? 17 : 20, fontWeight: 600, color: "var(--text)" }}>{titulo}</h2>
      {accion}
    </div>
  );
}

// ---------- Stat: cada número dice de dónde sale ----------
export function Stat({
  etiqueta,
  valor,
  unidad,
  origen,
  tam = "md",
}: {
  etiqueta: string;
  /** null = no medido: se muestra «no medido», nunca 0. */
  valor: string | null;
  unidad?: string;
  origen: string;
  tam?: Tam;
}) {
  return (
    <div className="stat" title={origen}>
      <div style={{ fontSize: tam === "sm" ? 14 : 16, color: "var(--text-2)" }}>{etiqueta}</div>
      <div className="num" style={{ fontSize: tam === "sm" ? 24 : 32, fontWeight: 600, lineHeight: 1.15, color: "var(--text)" }}>
        {valor === null ? (
          <span style={{ fontSize: tam === "sm" ? 17 : 20, color: "var(--text-2)", fontWeight: 400 }}>no medido</span>
        ) : (
          <>
            {valor}
            {unidad ? <span style={{ fontSize: "0.55em", fontWeight: 400, marginLeft: 4, color: "var(--text-2)" }}>{unidad}</span> : null}
          </>
        )}
      </div>
      <div style={{ fontSize: 14, color: "var(--text-2)" }}>{origen}</div>
    </div>
  );
}

// ---------- Insignia de datos: dice si un dato es grabado, sintético o de muestra ----------
export function InsigniaDato({ texto, tam = "sm" }: { texto: string; tam?: Tam }) {
  return (
    <span
      className="insignia-dato"
      style={{
        display: "inline-flex",
        alignItems: "center",
        fontSize: tam === "sm" ? 14 : 16,
        fontWeight: 600,
        padding: tam === "sm" ? "2px 8px" : "4px 10px",
        borderRadius: 999,
        border: "1px dashed var(--accent)",
        color: "var(--accent)",
        background: "var(--surface)",
        whiteSpace: "nowrap",
      }}
    >
      {texto}
    </span>
  );
}
