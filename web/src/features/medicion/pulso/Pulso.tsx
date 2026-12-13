import { useEffect, useState } from "react";

import { Boton, Superficie } from "../../../lib/ui";
import { Comparacion, type Caida, type Lado } from "./Comparacion";
import { Conmutador } from "./Conmutador";
import { useFormas, usePulso, type EntradaSerie, type MedicionConCamara, type Ventana } from "./datos";
import { Escenario } from "./Escenario";
import { diaYHora } from "./formato";
import { LineaDelDia } from "./LineaDelDia";
import { VeredictoCamara } from "./VeredictoCamara";
import "./pulso.css";

type Contra = "base" | "primera";
const ID_HEROE = "pulso-comparacion";

function ladoDe(medicion: MedicionConCamara | undefined, id: string, rotulo: string, entrada: EntradaSerie | undefined): Lado {
  const anulada = medicion?.camara?.decision === "anulada";
  const aceptada = entrada?.aceptada ?? medicion?.aceptada ?? false;
  const f0 = aceptada ? (entrada?.f0_hz ?? medicion?.f0_hz ?? null) : null;
  const tomada = entrada?.tomada_en ?? medicion?.tomada_en;
  return {
    medicionId: id,
    rotulo,
    cuando: tomada ? diaYHora(tomada) : "sin fecha registrada",
    f0_hz: f0,
    incertidumbre_hz: aceptada ? (entrada?.incertidumbre_hz ?? medicion?.incertidumbre_hz ?? null) : null,
    sinFrecuencia: anulada ? "Medición anulada" : aceptada ? null : "Medición rechazada",
    // De una prueba rechazada o anulada no se dibuja curva como si fuera de la torre.
    espectro: aceptada ? (medicion?.espectro ?? null) : null,
    sintetico: entrada?.demo_data ?? medicion?.demo_data ?? false,
  };
}

// La pantalla de comparación de «Tomar pulso»: escenario con las formas, antes y después, veredicto de cámara
// y la línea con todas las pruebas. `medicionId` es la prueba que se acaba de tomar, si la hay.
export function Pulso({ edificioId, medicionId = null }: { edificioId: string; medicionId?: string | null }) {
  const [ventana, setVentana] = useState<Ventana>("hoy");
  const [ventanaFija, setVentanaFija] = useState(false);
  const [elegidaPor, setElegidaPor] = useState<{ edificio: string; medicion: string | null; id: string } | null>(null);
  const [contra, setContra] = useState<Contra>("base");
  const [mezcla, setMezcla] = useState(50);
  const datos = usePulso(edificioId, ventana, medicionId);

  const serie = datos.historial?.serie ?? [];
  // Si hoy no hay pruebas (o la recién tomada es de otro día), se muestra todo el historial.
  const faltaEnHoy = datos.estado === "datos" && ventana === "hoy" && !ventanaFija && (serie.length === 0 || (medicionId !== null && !serie.some((e) => e.medicion_id === medicionId)));
  useEffect(() => {
    if (faltaEnHoy) setVentana("todo");
  }, [faltaEnHoy]);

  const historial = datos.historial;
  const resumen = historial?.resumen ?? null;
  const elegidaUsuario = elegidaPor && elegidaPor.edificio === edificioId && elegidaPor.medicion === medicionId ? elegidaPor.id : null;
  const enSerie = (id: string | null | undefined) => (id && serie.some((e) => e.medicion_id === id) ? id : null);
  const ahoraId = enSerie(elegidaUsuario) ?? enSerie(medicionId) ?? resumen?.ultima?.medicion_id ?? serie.at(-1)?.medicion_id ?? null;

  const baseId = historial?.linea_base_id ?? null;
  const primeraId = resumen?.primera?.medicion_id ?? null;
  const usaBase = baseId !== null && (contra === "base" || primeraId === null);
  const antesId = usaBase ? baseId : primeraId;

  const formasAntes = useFormas(datos.estado === "datos" ? antesId : null);
  const formasAhora = useFormas(datos.estado === "datos" ? ahoraId : null);

  if (datos.estado === "cargando" || faltaEnHoy) {
    return (
      <Superficie aria-label="Cargando el historial" className="pulso-cargando">
        <p className="m-0">Leyendo las pruebas del edificio…</p>
      </Superficie>
    );
  }
  if (datos.estado === "error") {
    return (
      <Superficie aria-label="Historial no disponible">
        <h2 className="pulso-titulo">No se pudo leer el historial del edificio</h2>
        <p style={{ margin: "8px 0 16px" }}>{datos.error}</p>
        <Boton variante="secundario" onClick={datos.recargar}>
          Volver a intentar
        </Boton>
      </Superficie>
    );
  }

  const mediciones = datos.mediciones;
  const cambiarVentana = (v: Ventana) => {
    setVentanaFija(true);
    setVentana(v);
  };
  const linea = (
    <LineaDelDia
      historial={datos.historial}
      elegida={ahoraId}
      ventana={ventana}
      alCambiarVentana={cambiarVentana}
      alElegir={(id) => {
        setElegidaPor({ edificio: edificioId, medicion: medicionId, id });
        // Al tocar un punto, la comparación pasa a ser «primera prueba contra esta».
        setContra("primera");
      }}
      alVerComparacion={() => {
        const reducido = typeof window.matchMedia === "function" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        document.getElementById(ID_HEROE)?.scrollIntoView({ block: "start", behavior: reducido ? "auto" : "smooth" });
      }}
    />
  );
  if (ahoraId === null) return <section className="pulso">{linea}</section>;

  const entradaAhora = serie.find((e) => e.medicion_id === ahoraId);
  const medicionAhora = mediciones.get(ahoraId);
  const esLaReciente = medicionId !== null && ahoraId === medicionId;
  const ahora = ladoDe(medicionAhora, ahoraId, esLaReciente ? "La prueba recién tomada" : ahoraId === resumen?.ultima?.medicion_id ? "La última prueba aceptada" : "La prueba elegida", entradaAhora);

  const baseEsPrimera = baseId !== null && baseId === primeraId;
  const rotuloAntes = usaBase ? (baseEsPrimera ? "Primera prueba · línea base" : "Línea base") : baseEsPrimera ? "Primera prueba · línea base" : ventana === "hoy" ? "Primera prueba de hoy" : "Primera prueba";
  const antes = antesId === null ? null : ladoDe(mediciones.get(antesId), antesId, rotuloAntes, serie.find((e) => e.medicion_id === antesId));

  let caida: Caida;
  if (usaBase) {
    const propia = entradaAhora !== undefined && entradaAhora.aceptada && entradaAhora.estado.calculado_con.medicion_id === ahoraId && entradaAhora.estado.calculado_con.linea_base_id === baseId;
    caida = {
      rotulo: "Caída contra la línea base",
      pct: propia ? entradaAhora.estado.caida_pct : null,
      u_pct: propia ? entradaAhora.estado.u_pct : null,
      sinCaida: entradaAhora?.aceptada ? "El semáforo no comparó esta prueba con la línea base." : "Una prueba rechazada no entra en ninguna caída.",
    };
  } else {
    caida = {
      rotulo: "Caída desde la primera prueba",
      pct: entradaAhora?.caida_desde_inicio_pct ?? null,
      u_pct: entradaAhora?.u_desde_inicio_pct ?? null,
      sinCaida: antesId === null ? "Todavía no hay ninguna prueba aceptada." : entradaAhora?.aceptada ? null : "Una prueba rechazada no entra en ninguna caída.",
    };
  }

  if (antesId !== null && antesId === ahoraId) {
    // La prueba elegida es su propia referencia: no hay caída que leer todavía.
    caida = { ...caida, pct: null, u_pct: null, sinCaida: "Falta una segunda prueba para medir una caída." };
  }

  const selector =
    baseId !== null && primeraId !== null && !baseEsPrimera ? (
      <Conmutador
        etiqueta="Comparar contra"
        valor={usaBase ? "base" : "primera"}
        alCambiar={setContra}
        opciones={[
          { valor: "base", texto: "Contra la línea base" },
          { valor: "primera", texto: "Contra la primera prueba" },
        ]}
      />
    ) : undefined;

  return (
    <section className="pulso" aria-label="Pulso del edificio">
      <div id={ID_HEROE} className="pulso-ancla">
      <Superficie tam="sm" className="pulso-heroe">
        <Escenario antes={formasAntes} ahora={formasAhora} mezcla={mezcla} mismaPrueba={antesId === null || antesId === ahoraId} rotuloAntes={rotuloAntes} rotuloAhora={ahora.rotulo} />
        <Comparacion antes={antes} ahora={ahora} caida={caida} estado={entradaAhora?.estado ?? null} mezcla={mezcla} alMezclar={setMezcla} selector={selector} />
      </Superficie>
      </div>
      <div className="pulso-abajo">
        <VeredictoCamara medicion={medicionAhora ?? null} />
        {linea}
      </div>
    </section>
  );
}
