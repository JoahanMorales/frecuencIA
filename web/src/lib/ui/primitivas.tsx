import type { ButtonHTMLAttributes, CSSProperties, ReactNode } from "react";

type Tam = "sm" | "md";

// ---------- Botón: un solo primario visible por vista ----------
type BotonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variante?: "primario" | "secundario" | "fantasma";
  tam?: Tam;
};
export function Boton({ variante = "secundario", tam = "md", className = "", type = "button", ...rest }: BotonProps) {
  return <button {...rest} type={type} className={`boton boton-${variante} boton-${tam} ${className}`} />;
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
      className={`superficie superficie-${tam} ${className}`}
      style={style}
    >
      {children}
    </Tag>
  );
}

// ---------- Encabezado de sección ----------
export function EncabezadoSeccion({ titulo, accion, tam = "md" }: { titulo: string; accion?: ReactNode; tam?: Tam }) {
  return (
    <div className={`encabezado-seccion encabezado-seccion-${tam}`}>
      <h2>{titulo}</h2>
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
    <div className={`stat stat-${tam}`} title={origen}>
      <div className="stat-etiqueta">{etiqueta}</div>
      <div className="num stat-valor">
        {valor === null ? (
          <span className="stat-vacio">no medido</span>
        ) : (
          <>
            {valor}
            {unidad ? <span className="stat-unidad">{unidad}</span> : null}
          </>
        )}
      </div>
      <div className="stat-origen">{origen}</div>
    </div>
  );
}

// ---------- Insignia de datos: dice si un dato es grabado, sintético o de muestra ----------
export function InsigniaDato({ texto, tam = "sm" }: { texto: string; tam?: Tam }) {
  return <span className={`insignia-dato insignia-dato-${tam}`}>{texto}</span>;
}
