import { Boton, PageHeader, PageLayout, ir } from "../../lib/ui";
import { PanelMesa } from "./PanelMesa";

export { PanelMesa } from "./PanelMesa";
export const ruta = "/mesa";

/** Pantalla propia de la mesa (`#/mesa`). El mismo panel se puede montar junto a «Registrar sismo». */
export default function PantallaMesa(_: { params: Record<string, string> }) {
  return (
    <>
      <PageHeader
        titulo="Mesa sísmica"
        subtitulo="Sacude la maqueta de la demo. La mesa no mide: después del sismo se registra y se vuelve a tomar el pulso."
        acciones={<Boton variante="secundario" onClick={() => ir("/mapa")}>Ir al centro de mando</Boton>}
      />
      <PageLayout receta="flujo" heroe={<div style={{ maxWidth: 640 }}><PanelMesa /></div>} />
    </>
  );
}
