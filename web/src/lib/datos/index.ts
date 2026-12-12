// Entrada pública de web/src/lib/datos. Los dobles (./dobles) no se exportan aquí: son solo para pruebas.
export * from "./tipos";
export * from "./cliente";
export {
  useEdificio,
  useEdificios,
  useEventoAbierto,
  useInforme,
  useNodo,
  usePrioridad,
  useStream,
  reiniciarDatosParaPruebas,
  type Recurso,
} from "./ganchos";
export { alRecibir, type EstadoConexion } from "./stream";
