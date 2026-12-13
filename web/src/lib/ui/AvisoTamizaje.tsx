// Aviso fijo de tamizaje (IDEA.md §1). El armazón lo muestra en todas las pantallas; ninguna lo quita.
export const TEXTO_TAMIZAJE =
  "Tamizaje para priorizar inspecciones. No certifica que un edificio sea seguro ni sustituye a un ingeniero estructural.";

export function AvisoTamizaje({ compacto = false }: { compacto?: boolean }) {
  return (
    <p role="note" aria-label="Aviso de tamizaje" className={`aviso-tamizaje${compacto ? " aviso-compacto" : ""}`}>
      <span aria-hidden="true" className="aviso-marca" />
      <span>
        <strong>Tamizaje para priorizar inspecciones.</strong> No certifica que un edificio sea seguro ni sustituye a un
        ingeniero estructural.
      </span>
    </p>
  );
}
