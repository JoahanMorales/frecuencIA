// Chip de estado y leyenda del semáforo. Color + forma + texto: se lee en proyector y con daltonismo.
export type ColorEstado = "gris" | "verde" | "amarillo" | "rojo";

export const TEXTO_ESTADO: Record<ColorEstado, string> = {
  gris: "Sin línea base",
  verde: "Sin cambio medible",
  amarillo: "Revisar pronto",
  rojo: "Revisar primero",
};

/** Forma por estado: círculo (verde), triángulo (amarillo), rombo (rojo), anillo (gris). En un viewBox de 14. */
export function FormaEstadoG({ color }: { color: ColorEstado }) {
  const fill = `var(--estado-${color})`;
  return (
    <g>
      {color === "verde" && <circle cx="7" cy="7" r="6" fill={fill} />}
      {color === "amarillo" && <path d="M7 1 L13 12.5 H1 Z" fill={fill} stroke="var(--text)" strokeWidth="0.8" />}
      {color === "rojo" && <path d="M7 0.5 L13.5 7 L7 13.5 L0.5 7 Z" fill={fill} />}
      {color === "gris" && <circle cx="7" cy="7" r="5" fill="none" stroke={fill} strokeWidth="2.5" />}
    </g>
  );
}

export function FormaEstado({ color, tam = 14 }: { color: ColorEstado; tam?: number }) {
  return (
    <svg width={tam} height={tam} viewBox="0 0 14 14" aria-hidden="true" style={{ flex: "none" }}>
      <FormaEstadoG color={color} />
    </svg>
  );
}

export function ChipEstado({
  color,
  texto,
  tam = "md",
  relleno = false,
}: {
  color: ColorEstado;
  /** Por defecto el texto del semáforo; un gris puede decir «Pendiente de medir tras el sismo» o «Medición no concluyente». */
  texto?: string;
  tam?: "sm" | "md";
  relleno?: boolean;
}) {
  const t = texto ?? TEXTO_ESTADO[color];
  return (
    <span
      className={`chip-estado chip-${color}`}
      data-estado={color}
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: 6,
        fontSize: tam === "sm" ? 14 : 16,
        fontWeight: 600,
        lineHeight: 1.2,
        padding: tam === "sm" ? "3px 8px" : "5px 10px",
        borderRadius: 999,
        whiteSpace: "nowrap",
        background: relleno ? `var(--estado-${color})` : "var(--surface)",
        color: relleno ? `var(--estado-${color}-ink)` : "var(--text)",
        border: `1.5px solid var(--estado-${color})`,
      }}
    >
      {!relleno && <FormaEstado color={color} tam={tam === "sm" ? 12 : 14} />}
      {t}
    </span>
  );
}

export function Leyenda({
  conteos,
  textos,
  tam = "md",
}: {
  conteos?: Partial<Record<ColorEstado, number>>;
  /** Para que la leyenda diga lo mismo que la lista (p. ej. gris = «Sin medir tras el sismo»). */
  textos?: Partial<Record<ColorEstado, string>>;
  tam?: "sm" | "md";
}) {
  const orden: ColorEstado[] = ["rojo", "amarillo", "verde", "gris"];
  return (
    <ul className="leyenda m-0 flex list-none flex-wrap gap-x-4 gap-y-1 p-0" aria-label="Leyenda del semáforo">
      {orden.map((c) => (
        <li key={c} className="flex items-center gap-2" style={{ fontSize: 16 }}>
          <FormaEstado color={c} tam={tam === "sm" ? 12 : 14} />
          <span>{textos?.[c] ?? TEXTO_ESTADO[c]}</span>
          {conteos?.[c] !== undefined && (
            <span className="num" style={{ fontWeight: 600 }}>
              {conteos[c]}
            </span>
          )}
        </li>
      ))}
    </ul>
  );
}
