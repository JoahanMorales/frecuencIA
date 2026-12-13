import { usePulso } from "./datos";

// Esqueleto para ver las pruebas en rojo: todavía no compara nada.
export function Pulso({ edificioId }: { edificioId: string; medicionId?: string | null }) {
  const datos = usePulso(edificioId, "todo", null);
  if (datos.estado !== "datos") return null;
  return (
    <section aria-label="Pulso del edificio">
      <input type="range" aria-label="Antes y ahora" aria-valuetext="sin implementar" defaultValue={50} />
      <p>No se pudo separar el movimiento de la cámara: medición anulada</p>
      <div role="group" aria-label="Pruebas del edificio" />
      <div role="group" aria-label="Ahora" />
      <p>Movimiento ampliado ×5</p>
    </section>
  );
}
