import { useCallback, useEffect, useId, useState } from "react";

import { Boton, EncabezadoSeccion, Superficie } from "../../lib/ui";
import { iniciarSismo, leerEstado, pararMesa, type MesaEstado } from "./cliente";

/** Qué significa cada nivel, como referencia para quien presenta. No es una escala sísmica. */
const REFERENCIA = ["muy suave", "muy suave", "suave", "suave", "medio", "medio", "fuerte", "fuerte", "el más fuerte", "el más fuerte"];

type Lectura = { estado: MesaEstado | null; fallo: string | null };

function Deslizador({ rotulo, nombre, valor, unidad, min, max, onChange }: {
  rotulo: string; nombre: string; valor: number; unidad: string; min: number; max: number; onChange: (v: number) => void;
}) {
  const id = useId();
  return (
    <div className="flex flex-col gap-1">
      <div className="flex items-baseline justify-between gap-3">
        <label htmlFor={id} style={{ fontSize: 16, fontWeight: 600, color: "var(--text)" }}>{rotulo}</label>
        <span className="num" style={{ fontSize: 24, fontWeight: 600, color: "var(--text)" }}>
          {valor}
          <span style={{ fontSize: 16, fontWeight: 400, marginLeft: 4, color: "var(--text-2)" }}>{unidad}</span>
        </span>
      </div>
      <input
        id={id}
        type="range"
        aria-label={nombre}
        min={min}
        max={max}
        step={1}
        value={valor}
        onChange={(e) => onChange(Number(e.target.value))}
        style={{ width: "100%", height: 32, accentColor: "var(--accent)" }}
      />
    </div>
  );
}

/** Panel «Mesa sísmica»: lanza y detiene el sismo de la maqueta. Se monta junto a «Registrar sismo». */
export function PanelMesa({ intervaloMs = 1000, primario = true, titulo = "Mesa sísmica" }: { intervaloMs?: number; primario?: boolean; titulo?: string }) {
  const [{ estado, fallo }, setLectura] = useState<Lectura>({ estado: null, fallo: null });
  const [nivel, setNivel] = useState(5);
  const [segundos, setSegundos] = useState(20);
  const [ocupado, setOcupado] = useState(false);
  const [aviso, setAviso] = useState<string | null>(null);

  const leer = useCallback(async () => {
    try {
      setLectura({ estado: await leerEstado(), fallo: null });
    } catch (e) {
      setLectura({ estado: null, fallo: e instanceof Error ? e.message : "El servidor no responde." });
    }
  }, []);

  useEffect(() => {
    let vivo = true;
    let reloj: ReturnType<typeof setTimeout>;
    const ciclo = async () => {
      await leer();
      if (vivo) reloj = setTimeout(ciclo, intervaloMs);
    };
    void ciclo();
    return () => {
      vivo = false;
      clearTimeout(reloj);
    };
  }, [leer, intervaloMs]);

  const ordenar = async (orden: () => Promise<unknown>) => {
    setOcupado(true);
    setAviso(null);
    try {
      await orden();
      await leer();
    } catch (e) {
      setAviso(e instanceof Error ? e.message : "No se pudo mandar la orden a la mesa.");
    } finally {
      setOcupado(false);
    }
  };

  const disponible = estado?.disponible === true;
  const lista = disponible && estado.arduino_conectado;
  const temblando = lista && estado.temblando;
  const situacion = estado === null && fallo === null ? "Buscando la mesa" : !disponible ? "Mesa no disponible" : !lista ? "Sin Arduino" : temblando ? "Temblando" : "Lista";

  const buscando = estado === null && fallo === null;
  const avance = temblando ? Math.min(100, (100 * (estado.transcurrido_s ?? 0)) / (estado.segundos || 1)) : 0;

  return (
    <Superficie aria-label="Mesa sísmica">
      <EncabezadoSeccion titulo={titulo} />
      <div className="flex flex-wrap" style={{ gap: 32 }}>
        <div aria-live="polite" className="flex flex-col gap-3" style={{ flex: "1 1 300px", minWidth: 0 }}>
          <div style={{ fontSize: 16, color: "var(--text-2)" }}>Estado de la mesa</div>
          <div style={{ fontFamily: "var(--display)", fontSize: 40, lineHeight: 1.1, color: temblando ? "var(--accent)" : "var(--text)" }}>{situacion}</div>
          {temblando && (
            <>
              <p className="num m-0" style={{ fontSize: 24, fontWeight: 600, color: "var(--text)" }}>
                Nivel {estado.intensidad ?? "sin dato"} de 10
                <span style={{ fontWeight: 400, color: "var(--text-2)" }}>
                  {" · "}
                  {estado.transcurrido_s === null || estado.segundos === null ? "tiempo no reportado" : `${estado.transcurrido_s.toFixed(1)} de ${estado.segundos} s`}
                </span>
              </p>
              <div
                role="progressbar"
                aria-label="Avance del sismo"
                aria-valuemin={0}
                aria-valuemax={estado.segundos ?? 0}
                aria-valuenow={estado.transcurrido_s ?? 0}
                style={{ height: 12, borderRadius: 999, background: "var(--tint)", overflow: "hidden" }}
              >
                <div style={{ height: "100%", width: `${avance}%`, background: "var(--accent)" }} />
              </div>
              {estado.fases !== null && estado.fase !== null && (
                <p className="m-0" style={{ fontSize: 16, color: "var(--text-2)" }}>Secuencia en curso: parte {estado.fase} de {estado.fases}.</p>
              )}
              <p className="m-0" style={{ fontSize: 14, color: "var(--text-2)" }}>Datos reportados por la mesa.</p>
            </>
          )}
          {lista && !temblando && (
            <p className="m-0" style={{ fontSize: 18, color: "var(--text)" }}>Arduino conectado, sin sismo en curso.</p>
          )}
          {disponible && !lista && (
            <p className="m-0" style={{ fontSize: 18, color: "var(--text)" }}>
              La mesa responde, pero su Arduino no está conectado: revise el cable USB de la mesa.
            </p>
          )}
          {!disponible && !buscando && (
            <>
              <p className="m-0" style={{ fontSize: 18, color: "var(--text)" }}>
                No se puede lanzar el sismo desde aquí. Avise a quien arma la demo; la mesa también se controla desde su propia página.
              </p>
              <p className="m-0" style={{ fontSize: 16, color: "var(--text-2)" }}>
                Detalle: <span>{estado?.motivo ?? fallo}</span>
              </p>
            </>
          )}
        </div>
        {lista && (
          <div className="flex flex-col gap-4" style={{ flex: "1 1 300px", minWidth: 0 }}>
            {temblando ? (
              <div>
                <Boton variante="primario" disabled={ocupado} onClick={() => ordenar(pararMesa)}>Parar</Boton>
              </div>
            ) : (
              <>
                <Deslizador rotulo="Nivel de la mesa" nombre="Nivel de la mesa, de 1 a 10" valor={nivel} unidad="de 10" min={1} max={10} onChange={setNivel} />
                <Deslizador rotulo="Duración" nombre="Duración en segundos" valor={segundos} unidad="s" min={3} max={60} onChange={setSegundos} />
                <div>
                  <Boton variante={primario ? "primario" : "secundario"} disabled={ocupado} onClick={() => ordenar(() => iniciarSismo(nivel, segundos))}>
                    Iniciar sismo
                  </Boton>
                </div>
                <p className="m-0" style={{ fontSize: 14, color: "var(--text-2)" }}>
                  Nivel {nivel}: {REFERENCIA[nivel - 1]}. El nivel dice cuánto empuja el motor de esta mesa. No es magnitud ni escala de Richter.
                </p>
              </>
            )}
          </div>
        )}
      </div>
      {aviso && (
        <p role="alert" className="m-0" style={{ marginTop: 12, fontSize: 16, color: "var(--text)" }}>{aviso}</p>
      )}
    </Superficie>
  );
}
