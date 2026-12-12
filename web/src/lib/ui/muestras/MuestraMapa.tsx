import { PageHeader, PageLayout } from "../armazon";
import { ChipEstado, Leyenda } from "../estado";
import { Boton, EncabezadoSeccion, InsigniaDato, Superficie } from "../primitivas";
import { ir } from "../ruta";
import { EDIFICIOS_MUESTRA, ROTULO_MUESTRA } from "./datos";
import { MapaCdmx } from "./MapaCdmx";

// Se dibujan primero los grises y al final los rojos, para que un rojo nunca quede tapado.
const ORDEN_DIBUJO = { gris: 0, verde: 1, amarillo: 2, rojo: 3 } as const;

// Pantalla bloqueada · receta mapa + panel · héroe: el mapa de la CDMX con los edificios por estado.
export default function MuestraMapa() {
  const enLista = EDIFICIOS_MUESTRA.filter((e) => e.color === "rojo" || e.color === "amarillo").sort(
    (a, b) => (a.color === b.color ? (b.caida_pct ?? 0) - (a.caida_pct ?? 0) : a.color === "rojo" ? -1 : 1),
  );
  const sinMedir = EDIFICIOS_MUESTRA.filter((e) => e.color === "gris");
  const conteos = { rojo: 1, amarillo: 2, verde: 3, gris: 2 };
  return (
    <>
      <PageHeader
        titulo="Centro de mando"
        subtitulo="Sismo registrado hoy 06:12 · se reordena con cada medición"
        insignia={<InsigniaDato texto={ROTULO_MUESTRA} />}
        acciones={
          <>
            <label className="flex items-center gap-2" style={{ fontSize: 16 }}>
              <input type="checkbox" defaultChecked style={{ width: 18, height: 18, accentColor: "var(--accent)" }} /> Simulacro de ciudad
            </label>
            <Boton variante="primario" onClick={() => ir("/medicion")}>
              Tomar pulso
            </Boton>
          </>
        }
      />
      <PageLayout
        receta="mapa-panel"
        heroe={
          <>
            <MapaCdmx
              puntos={[...EDIFICIOS_MUESTRA]
                .sort((a, b) => ORDEN_DIBUJO[a.color] - ORDEN_DIBUJO[b.color])
                .map((e) => ({ ...e, destacado: !e.simulado }))}
              alAbrir={(id) => ir(`/edificio/${id}`)}
            />
            <div className="absolute left-3 top-3" style={{ background: "var(--surface)", padding: "8px 12px", borderRadius: "var(--radius-sm)", border: "1px solid var(--line)" }}>
              <Leyenda conteos={conteos} textos={{ gris: "Sin medir tras el sismo" }} tam="sm" />
            </div>
          </>
        }
        panel={
          <>
            <Superficie tam="sm" aria-label="Orden de inspección">
              <EncabezadoSeccion titulo="Revisar en este orden" tam="sm" />
              <ol className="m-0 flex list-none flex-col gap-1 p-0">
                {enLista.map((e, i) => (
                  <li key={e.id}>
                    <a
                      href={`#/edificio/${e.id}`}
                      className="grid items-center gap-3 no-underline"
                      style={{ gridTemplateColumns: "28px 1fr auto", padding: "8px 6px", borderRadius: 6, color: "var(--text)" }}
                    >
                      <span className="num" style={{ fontFamily: "var(--display)", fontSize: 30, lineHeight: 1, color: "var(--accent)" }}>
                        {i + 1}
                      </span>
                      <span className="min-w-0">
                        <span className="block" style={{ fontWeight: 600, fontSize: 17, overflowWrap: "anywhere" }}>
                          {e.nombre}
                          {e.simulado && <span style={{ fontWeight: 400, color: "var(--text-2)" }}> · simulado</span>}
                        </span>
                        <ChipEstado color={e.color} tam="sm" />
                      </span>
                      <span className="num text-right" style={{ fontSize: 22, fontWeight: 600 }}>
                        −{e.caida_pct?.toFixed(1)}
                        <span style={{ fontSize: 14, fontWeight: 400, color: "var(--text-2)" }}> %</span>
                      </span>
                    </a>
                  </li>
                ))}
              </ol>
              <p className="m-0" style={{ fontSize: 14, color: "var(--text-2)", marginTop: 6 }}>
                Caída de la frecuencia natural respecto a la línea base. Umbrales de demostración, sin calibrar.
              </p>
            </Superficie>
            <Superficie tam="sm" aria-label="Sin medir después del sismo">
              <EncabezadoSeccion titulo="Sin medir después del sismo" tam="sm" />
              <ul className="m-0 flex list-none flex-col gap-1 p-0" style={{ fontSize: 16 }}>
                {sinMedir.map((e) => (
                  <li key={e.id} className="flex items-center justify-between gap-2">
                    <span>
                      {e.nombre}
                      {e.simulado && <span style={{ color: "var(--text-2)" }}> · simulado</span>}
                    </span>
                    <ChipEstado color="gris" texto="Sin medir" tam="sm" />
                  </li>
                ))}
              </ul>
            </Superficie>
          </>
        }
      />
    </>
  );
}
