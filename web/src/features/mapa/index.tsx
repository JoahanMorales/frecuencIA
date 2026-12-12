// Centro de mando (PU-020). App.tsx la encuentra sola por `ruta`.
import PantallaMapa from "./PantallaMapa";

export const ruta = "/mapa";
export const order = 1;

export default function Mapa() {
  return <PantallaMapa />;
}
