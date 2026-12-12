import { PageHeader, PageLayout } from "../armazon";
import { ChipEstado } from "../estado";
import { Grafica } from "../Grafica";
import { EncabezadoSeccion, InsigniaDato, Stat, Superficie } from "../primitivas";
import { ROTULO_MUESTRA, espectroEjemplo } from "./datos";
import { EspectroSvg } from "./Espectro";

// Pantalla bloqueada · receta detalle · héroe: antes y después (espectro de la línea base contra la última medición).
const HISTORIAL = [
  { cuando: "Hoy 05:40", f: "4.20 ± 0.05 Hz", nota: "Línea base · cámara en vivo", rechazada: false },
  { cuando: "Hoy 06:20", f: "—", nota: "Rechazada: menos de 3 golpes válidos. Dale cinco golpecitos.", rechazada: true },
  { cuando: "Hoy 06:24", f: "3.40 ± 0.06 Hz", nota: "Tras el sismo · cámara en vivo", rechazada: false },
];

export default function MuestraFicha() {
  const antes = espectroEjemplo([{ f: 4.2, a: 0.85, ancho: 0.14 }], 200, 8);
  const despues = espectroEjemplo([{ f: 3.4, a: 0.8, ancho: 0.16 }], 200, 8);
  return (
    <>
      <PageHeader
        titulo="Torre A · maqueta"
        subtitulo="Plaza pública · 3 pisos · estructura a escala"
        insignia={
          <>
            <ChipEstado color="rojo" relleno />
            <InsigniaDato texto={ROTULO_MUESTRA} />
          </>
        }
      />
      <PageLayout
        receta="detalle"
        heroe={
          <Superficie>
            <Grafica
              titulo="Antes y después del sismo"
              ejes="Frecuencia (Hz) · potencia normalizada"
              origen="Espectros compensados de la línea base y de la última medición aceptada"
              series={[
                { nombre: "Línea base", estilo: "punteada" },
                { nombre: "Última medición", estilo: "accent" },
              ]}
              alto={300}
            >
              <EspectroSvg
                fMax={8}
                curvas={[
                  { puntos: antes, estilo: "punteada" },
                  { puntos: despues, estilo: "accent" },
                ]}
                picos={[
                  { f: 4.2, rotulo: "4.20 Hz antes", estilo: "texto" },
                  { f: 3.4, rotulo: "3.40 Hz después", estilo: "accent", ancla: "end" },
                ]}
              />
            </Grafica>
          </Superficie>
        }
        panel={
          <>
            <Superficie tam="sm">
              <Stat etiqueta="Caída de frecuencia" valor="19.0" unidad="%" origen="(base − actual) / base · umbrales de demostración, sin calibrar" />
              <div className="mt-3 grid grid-cols-2 gap-3">
                <Stat etiqueta="Línea base" valor="4.20 ± 0.05" unidad="Hz" origen="Cámara, hoy 05:40" tam="sm" />
                <Stat etiqueta="Actual" valor="3.40 ± 0.06" unidad="Hz" origen="Cámara, hoy 06:24" tam="sm" />
              </div>
            </Superficie>
            <Superficie tam="sm" aria-label="Historial de mediciones">
              <EncabezadoSeccion titulo="Historial" tam="sm" />
              <ol className="m-0 flex list-none flex-col p-0">
                {HISTORIAL.map((h) => (
                  <li key={h.cuando} style={{ padding: "6px 0", borderTop: "1px solid var(--tint)", fontSize: 16 }}>
                    <div className="flex justify-between gap-3">
                      <span style={{ color: "var(--text-2)" }}>{h.cuando}</span>
                      <span className="num" style={{ fontWeight: 600 }}>{h.f}</span>
                    </div>
                    <div style={{ color: h.rechazada ? "var(--text-2)" : "var(--text)", overflowWrap: "anywhere" }}>{h.nota}</div>
                  </li>
                ))}
              </ol>
            </Superficie>
          </>
        }
      >
        <Superficie tam="sm" aria-label="Validación">
          <div className="flex flex-wrap items-baseline justify-between gap-3">
            <span style={{ fontSize: 17, fontWeight: 600 }}>Validación · cámara contra acelerómetro</span>
            <span style={{ fontSize: 17, color: "var(--text-2)" }}>no medido · sin referencia registrada</span>
          </div>
        </Superficie>
      </PageLayout>
    </>
  );
}
