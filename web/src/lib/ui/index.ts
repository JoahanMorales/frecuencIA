// Kit de interfaz de Pulso Urbano (dueño: el design lock, PU-009). Toda pantalla se arma con esto.
export { AppShell, Marca, NavBar, PageHeader, PageLayout, Pasos } from "./armazon";
export type { EntradaNav, Receta } from "./armazon";
export { AvisoTamizaje, TEXTO_TAMIZAJE } from "./AvisoTamizaje";
export { ChipEstado, FormaEstado, FormaEstadoG, Leyenda, TEXTO_ESTADO } from "./estado";
export type { ColorEstado } from "./estado";
export { COLOR_SERIE, Grafica } from "./Grafica";
export type { Serie } from "./Grafica";
export { Boton, EncabezadoSeccion, InsigniaDato, Stat, Superficie } from "./primitivas";
export { coincide, ir, leerHash, useHash, useRuta } from "./ruta";
export type { Ruta } from "./ruta";
