// Aviso fijo de tamizaje (IDEA.md §1). El armazón lo muestra en todas las pantallas; ninguna lo quita.
export const TEXTO_TAMIZAJE =
  "Tamizaje para priorizar inspecciones. No certifica que un edificio sea seguro ni sustituye a un ingeniero estructural.";

export function AvisoTamizaje({ compacto = false }: { compacto?: boolean }) {
  return (
    <p
      role="note"
      aria-label="Aviso de tamizaje"
      className="aviso-tamizaje m-0 flex items-start gap-2"
      style={{
        fontSize: compacto ? 14 : 16,
        lineHeight: 1.35,
        color: "var(--text)",
        background: "var(--tint)",
        borderRadius: "var(--radius-sm)",
        padding: compacto ? "6px 10px" : "8px 12px",
      }}
    >
      <span aria-hidden="true" style={{ width: 8, height: 8, marginTop: 7, borderRadius: 2, background: "var(--coral)", flex: "none" }} />
      <span>
        <strong style={{ fontWeight: 600 }}>Tamizaje para priorizar inspecciones.</strong> No certifica que un edificio sea
        seguro ni sustituye a un ingeniero estructural.
      </span>
    </p>
  );
}
