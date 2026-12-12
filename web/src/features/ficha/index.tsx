import { useEffect, useState } from "react";

import {
  listarReferencias,
  useEdificio,
  type EdificioDetalle,
  type Medicion,
  type ReferenciaComparada,
} from "../../lib/datos";
import { Boton, ChipEstado, EncabezadoSeccion, Grafica, InsigniaDato, PageHeader, PageLayout, Stat, Superficie, ir } from "../../lib/ui";
import { EspectroSvg } from "../../lib/ui/muestras/Espectro";
import { curvaCompensada, elegirComparacion, fechaLegible, frecuenciaConIncertidumbre, hz, origenConFecha, textoOrigen } from "./calculos";

// Receta detalle · héroe: antes y después (espectro de la línea base contra el de la última medición aceptada).
export const ruta = "/edificio/:id";

const USO: Record<string, string> = { hospital: "Hospital", escuela: "Escuela", vivienda: "Vivienda", otro: "Estructura a escala" };

type Validacion = { estado: "cargando" } | { estado: "listo"; referencia: ReferenciaComparada | null };

/** La referencia más reciente (instrumento externo) comparada con la cámara. Se vuelve a pedir si llega otra medición. */
function useValidacion(edificioId: string, cuantas: number): Validacion {
  const [validacion, setValidacion] = useState<Validacion>({ estado: "cargando" });
  useEffect(() => {
    let vigente = true;
    listarReferencias(edificioId)
      .then((lista) => vigente && setValidacion({ estado: "listo", referencia: lista[0] ?? null }))
      .catch(() => vigente && setValidacion({ estado: "listo", referencia: null }));
    return () => {
      vigente = false;
    };
  }, [edificioId, cuantas]);
  return validacion;
}

function Mensaje({ titulo, texto, acciones }: { titulo: string; texto: string; acciones?: React.ReactNode }) {
  return (
    <>
      <PageHeader titulo={titulo} />
      <div style={{ padding: "0 24px" }}>
        <Superficie>
          <p style={{ margin: "0 0 12px", fontSize: 18 }} role="status">
            {texto}
          </p>
          {acciones}
        </Superficie>
      </div>
    </>
  );
}

export default function Ficha({ params }: { params: Record<string, string> }) {
  const recurso = useEdificio(params.id ?? null);
  if (recurso.estado === "cargando") return <Mensaje titulo="Ficha del edificio" texto="Cargando la ficha…" />;
  if (recurso.estado === "error" || recurso.estado === "vacio" || !recurso.datos) {
    return (
      <Mensaje
        titulo="Ficha del edificio"
        texto={recurso.error ?? "No hay datos de este edificio."}
        acciones={
          <div className="flex flex-wrap gap-2">
            <Boton variante="primario" onClick={recurso.recargar}>
              Reintentar
            </Boton>
            <Boton variante="secundario" onClick={() => ir("/mapa")}>
              Volver al centro de mando
            </Boton>
          </div>
        }
      />
    );
  }
  return <FichaCompleta edificio={recurso.datos} />;
}

function FichaCompleta({ edificio }: { edificio: EdificioDetalle }) {
  const { estado, mediciones } = edificio;
  const { base, actual } = elegirComparacion(mediciones, edificio.linea_base_id, estado.calculado_con.medicion_id);
  const validacion = useValidacion(edificio.id, mediciones.length);

  const fMax = (base?.f0_hz ?? 0) > 7 || (actual?.f0_hz ?? 0) > 7 ? 12 : 8;
  const curvaBase = curvaCompensada(base, fMax);
  const curvaActual = curvaCompensada(actual, fMax);
  const mismaMedicion = base !== null && actual !== null && base.id === actual.id;

  const heroe = (
    <Superficie>
      {curvaBase && curvaActual && base && actual ? (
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
            fMax={fMax}
            curvas={[
              { puntos: curvaBase, estilo: "punteada" },
              { puntos: curvaActual, estilo: "accent" },
            ]}
            picos={
              mismaMedicion
                ? [{ f: actual.f0_hz ?? 0, rotulo: `${hz(actual.f0_hz ?? 0)} Hz`, estilo: "accent" }]
                : [
                    { f: base.f0_hz ?? 0, rotulo: `${hz(base.f0_hz ?? 0)} Hz antes`, estilo: "texto", ancla: (base.f0_hz ?? 0) > (actual.f0_hz ?? 0) ? "start" : "end" },
                    { f: actual.f0_hz ?? 0, rotulo: `${hz(actual.f0_hz ?? 0)} Hz después`, estilo: "accent", ancla: (actual.f0_hz ?? 0) < (base.f0_hz ?? 0) ? "end" : "start" },
                  ]
            }
          />
        </Grafica>
      ) : (
        <div style={{ minHeight: 200, display: "flex", alignItems: "center" }}>
          <p style={{ margin: 0, fontSize: 18, color: "var(--text-2)" }}>
            {!base
              ? "Todavía no hay línea base: tome el pulso del edificio en calma para fijarla."
              : "Falta una medición aceptada con espectro para comparar contra la línea base."}
          </p>
        </div>
      )}
    </Superficie>
  );

  const panel = (
    <>
      <Superficie tam="sm">
        <Stat
          etiqueta="Caída de frecuencia"
          valor={estado.caida_pct === null ? null : estado.caida_pct.toFixed(1)}
          unidad="%"
          origen={`(base − actual) / base${estado.u_pct === null ? "" : ` · incertidumbre ${estado.u_pct.toFixed(1)} %`} · umbrales de demostración, sin calibrar`}
        />
        {estado.nota && <p style={{ margin: "8px 0 0", fontSize: 16 }}>{estado.nota}</p>}
        <div className="mt-3 grid grid-cols-2 gap-3">
          <Stat
            etiqueta="Línea base"
            valor={frecuenciaConIncertidumbre(base)}
            unidad="Hz"
            origen={base ? origenConFecha(base) : "sin línea base"}
            tam="sm"
          />
          <Stat
            etiqueta="Actual"
            valor={frecuenciaConIncertidumbre(actual)}
            unidad="Hz"
            origen={actual ? origenConFecha(actual) : "sin medición aceptada"}
            tam="sm"
          />
        </div>
      </Superficie>
      <Superficie tam="sm" aria-label="Historial de mediciones">
        <EncabezadoSeccion titulo="Historial" tam="sm" />
        {mediciones.length === 0 ? (
          <p style={{ margin: 0, fontSize: 16, color: "var(--text-2)" }}>Todavía no hay mediciones de este edificio.</p>
        ) : (
          <ol className="m-0 flex list-none flex-col p-0">
            {mediciones.map((m) => (
              <Renglon key={m.id} m={m} esBase={m.id === edificio.linea_base_id} />
            ))}
          </ol>
        )}
      </Superficie>
    </>
  );

  return (
    <>
      <PageHeader
        titulo={edificio.nombre}
        subtitulo={`${USO[edificio.tipo_uso] ?? "Estructura"} · ${edificio.pisos} ${edificio.pisos === 1 ? "piso" : "pisos"}${edificio.es_maqueta ? " · maqueta" : ""}`}
        insignia={
          <>
            <ChipEstado color={estado.color} texto={estado.texto} relleno />
            {edificio.demo_data && <InsigniaDato texto="Datos de demostración" />}
          </>
        }
      />
      <PageLayout receta="detalle" heroe={heroe} panel={panel}>
        <BloqueValidacion validacion={validacion} />
      </PageLayout>
    </>
  );
}

function Renglon({ m, esBase }: { m: Medicion; esBase: boolean }) {
  const origen = textoOrigen(m.origen, m.tomada_en);
  const nota = m.aceptada ? `${esBase ? "Línea base" : "Medición aceptada"} · ${origen}` : `Rechazada: ${m.motivo_rechazo ?? "sin motivo registrado"} · ${origen}`;
  return (
    <li style={{ padding: "6px 0", borderTop: "1px solid var(--tint)", fontSize: 16 }}>
      <div className="flex justify-between gap-3">
        <span style={{ color: "var(--text-2)" }}>{fechaLegible(m.tomada_en)}</span>
        <span className="num" style={{ fontWeight: 600 }} title="Mediana entre golpes ± 1 desviación estándar entre golpes">
          {frecuenciaConIncertidumbre(m) ? <><span>{frecuenciaConIncertidumbre(m)}</span> Hz</> : "—"}
        </span>
      </div>
      <div style={{ color: m.aceptada ? "var(--text)" : "var(--text-2)", overflowWrap: "anywhere" }}>{nota}</div>
    </li>
  );
}

function BloqueValidacion({ validacion }: { validacion: Validacion }) {
  const ref = validacion.estado === "listo" ? validacion.referencia : null;
  let cuerpo: React.ReactNode;
  if (validacion.estado === "cargando") {
    cuerpo = <span style={{ fontSize: 17, color: "var(--text-2)" }}>Cargando la validación…</span>;
  } else if (!ref) {
    cuerpo = <span style={{ fontSize: 17, color: "var(--text-2)" }}>no medido · sin referencia registrada</span>;
  } else if (ref.f0_camara_hz === null || ref.diferencia_hz === null || ref.diferencia_pct === null) {
    cuerpo = (
      <span style={{ fontSize: 17, color: "var(--text-2)" }}>
        no medido · no hay medición por cámara a menos de 10 minutos de la referencia ({ref.instrumento}, {hz(ref.f0_hz)} Hz)
      </span>
    );
  } else {
    cuerpo = (
      <span className="num flex flex-wrap gap-x-4" style={{ fontSize: 17 }}>
        <span>cámara {hz(ref.f0_camara_hz)} Hz</span>
        <span>
          referencia {hz(ref.f0_hz)} Hz ({ref.instrumento})
        </span>
        <span style={{ fontWeight: 600 }}>diferencia {hz(ref.diferencia_hz)} Hz</span>
        <span style={{ fontWeight: 600 }}>({ref.diferencia_pct.toFixed(1)} %)</span>
      </span>
    );
  }
  return (
    <Superficie tam="sm" aria-label="Validación">
      <div className="flex flex-wrap items-baseline justify-between gap-3">
        <span style={{ fontSize: 17, fontWeight: 600 }} title="La referencia la captura una persona con un instrumento aparte; el programa solo calcula la diferencia">
          Validación · cámara contra referencia
        </span>
        {cuerpo}
      </div>
    </Superficie>
  );
}
