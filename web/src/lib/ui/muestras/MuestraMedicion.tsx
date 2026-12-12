import { Pasos, PageHeader, PageLayout } from "../armazon";
import { Grafica } from "../Grafica";
import { Boton, InsigniaDato, Stat, Superficie } from "../primitivas";
import { ROTULO_MUESTRA, espectroEjemplo } from "./datos";
import { EspectroSvg } from "./Espectro";

// Pantalla bloqueada · receta flujo · héroe: el espectro con las curvas cruda y compensada.
export default function MuestraMedicion() {
  const cruda = espectroEjemplo([
    { f: 1.3, a: 1.0, ancho: 0.18 },
    { f: 4.2, a: 0.22, ancho: 0.15 },
  ]);
  const compensada = espectroEjemplo([{ f: 4.2, a: 0.85, ancho: 0.14 }]);
  return (
    <>
      <PageHeader
        titulo="Tomar pulso"
        subtitulo="Torre A · maqueta · medición asociada al sismo de hoy 06:12"
        insignia={<InsigniaDato texto={ROTULO_MUESTRA} />}
      />
      <PageLayout
        receta="flujo"
        heroe={
          <Superficie>
            <Grafica
              titulo="Espectro de vibración"
              ejes="Frecuencia (Hz) · potencia normalizada"
              origen="Seguimiento de puntos por cámara, 5 golpes, ventana de 20 s"
              series={[
                { nombre: "Compensada (movimiento del edificio)", estilo: "accent" },
                { nombre: "Cruda (incluye el movimiento de la cámara)", estilo: "punteada" },
              ]}
              alto={220}
            >
              <EspectroSvg
                curvas={[
                  { puntos: cruda, estilo: "punteada" },
                  { puntos: compensada, estilo: "accent" },
                ]}
                picos={[
                  { f: 4.2, rotulo: "4.20 Hz", estilo: "accent" },
                  { f: 1.3, rotulo: "1.3 Hz · cámara", estilo: "texto", fila: 1 },
                ]}
              />
            </Grafica>
          </Superficie>
        }
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Pasos pasos={["Zonas", "Medir", "Resultado"]} actual={2} />
          <div className="flex flex-wrap gap-2">
            <Boton variante="secundario">Ver en el mapa</Boton>
            <Boton variante="primario">Guardar como línea base</Boton>
          </div>
        </div>
        <Superficie tam="sm">
          <div className="grid gap-4 sm:grid-cols-4">
            <Stat etiqueta="Frecuencia natural" valor="4.20 ± 0.05" unidad="Hz" origen="Mediana entre golpes; ± 1 sigma" />
            <Stat etiqueta="Calidad" valor="0.86" origen="Prominencia del pico y puntos seguidos" />
            <Stat etiqueta="Golpes válidos" valor="5 de 5" origen="Detectados por umbral de amplitud" />
            <Stat etiqueta="Cuadros por segundo" valor="29.8" origen="Medidos, no nominales" />
          </div>
        </Superficie>
      </PageLayout>
    </>
  );
}
