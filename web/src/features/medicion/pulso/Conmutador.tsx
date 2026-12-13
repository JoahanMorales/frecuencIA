// Conmutador de opciones excluyentes: un grupo de botones con `aria-pressed`. La opción elegida cambia de
// relleno y de peso, no solo de color.
export function Conmutador<T extends string | number>({
  etiqueta,
  opciones,
  valor,
  alCambiar,
  disabled = false,
}: {
  etiqueta: string;
  opciones: { valor: T; texto: string }[];
  valor: T;
  alCambiar: (valor: T) => void;
  disabled?: boolean;
}) {
  return (
    <div role="group" aria-label={etiqueta} className="conmutador">
      {opciones.map((o) => (
        <button
          key={String(o.valor)}
          type="button"
          className="conmutador-opcion"
          aria-pressed={o.valor === valor}
          disabled={disabled}
          onClick={() => alCambiar(o.valor)}
        >
          {o.texto}
        </button>
      ))}
    </div>
  );
}
