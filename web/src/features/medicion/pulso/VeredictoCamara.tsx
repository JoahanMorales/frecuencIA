import { Superficie } from "../../../lib/ui";
import { CurvasEspectro } from "../CurvasEspectro";
import type { DecisionCamara, MedicionConCamara } from "./datos";
import { hora } from "./formato";

const FRASE: Record<DecisionCamara, string> = {
  quieta: "La cámara no se movió",
  compensada: "La cámara se movió y se corrigió",
  anulada: "No se pudo separar el movimiento de la cámara: medición anulada",
};

const ESCALA: { decision: DecisionCamara; texto: string }[] = [
  { decision: "quieta", texto: "Quieta" },
  { decision: "compensada", texto: "Compensada" },
  { decision: "anulada", texto: "Anulada" },
];

/** Una cámara dibujada con trazos: quieta, con flechas de corrección o tachada. La forma cambia, no solo el color. */
function Icono({ decision }: { decision: DecisionCamara | null }) {
  return (
    <svg width="56" height="44" viewBox="0 0 56 44" aria-hidden="true" style={{ flex: "none" }}>
      <rect x="12" y="12" width="32" height="22" rx="3" fill="none" stroke="var(--text)" strokeWidth="2.5" />
      <rect x="21" y="6" width="14" height="6" fill="none" stroke="var(--text)" strokeWidth="2.5" />
      <circle cx="28" cy="23" r="6" fill="none" stroke="var(--text)" strokeWidth="2.5" />
      {decision === "compensada" && (
        <g stroke="var(--text)" strokeWidth="2.5" fill="none" strokeLinecap="round">
          <path d="M8 16 L3 23 L8 30" />
          <path d="M48 16 L53 23 L48 30" />
        </g>
      )}
      {decision === "anulada" && <path d="M6 40 L50 4" stroke="var(--text)" strokeWidth="3.5" strokeLinecap="round" />}
      {decision === null && <path d="M2 40 H54" stroke="var(--text-2)" strokeWidth="2" strokeDasharray="4 4" />}
    </svg>
  );
}

function Medida({ etiqueta, valor, origen }: { etiqueta: string; valor: string; origen: string }) {
  return (
    <div className="pulso-medida" title={origen}>
      <dt>{etiqueta}</dt>
      <dd className="num">{valor}</dd>
    </div>
  );
}

// Veredicto de la cámara de una medición: qué decidió el motor, por qué, y las curvas cruda y compensada.
// En una medición anulada no se rotula ninguna frecuencia de la torre: ni la compensada ni la cruda.
export function VeredictoCamara({ medicion }: { medicion: MedicionConCamara | null }) {
  const camara = medicion?.camara ?? null;
  const decision = camara?.decision ?? null;
  const espectro = medicion?.espectro ?? null;
  const picos: Parameters<typeof CurvasEspectro>[0]["picos"] = [];
  if (medicion && decision !== "anulada" && medicion.aceptada && medicion.f0_hz !== null) {
    picos.push({ f: medicion.f0_hz, rotulo: `${medicion.f0_hz.toFixed(2)} Hz`, estilo: "accent", fila: 0 });
  }
  if (camara && camara.f_camara_hz !== null && decision !== "quieta") {
    picos.push({ f: camara.f_camara_hz, rotulo: `${camara.f_camara_hz.toFixed(1)} Hz · cámara`, estilo: "texto", fila: picos.length === 0 ? 0 : 1 });
  }
  return (
    <Superficie tam="sm" className="pulso-veredicto" aria-label="Veredicto de la cámara">
      <div className="pulso-veredicto-cabeza">
        <Icono decision={decision} />
        <div className="min-w-0">
          <p className="pulso-rotulo">¿Se movió la cámara?{medicion ? ` · prueba de las ${hora(medicion.tomada_en)}` : ""}</p>
          <h2 className="pulso-veredicto-frase">{decision ? FRASE[decision] : "Movimiento de la cámara: no medido"}</h2>
        </div>
      </div>

      <ol className="pulso-escala" aria-label="Decisión del motor">
        {ESCALA.map((e) => (
          <li key={e.decision} aria-current={e.decision === decision ? "true" : undefined}>
            <span className="pulso-escala-marca" aria-hidden="true" />
            {e.texto}
          </li>
        ))}
      </ol>

      <p className="m-0">
        {camara
          ? camara.explicacion
          : "Esta medición no trae veredicto de cámara: es anterior a ese cálculo o se rechazó antes de poder compensar. No se asume que la cámara estuvo quieta."}
      </p>

      {camara && (
        <dl className="pulso-medidas">
          <Medida etiqueta="Movimiento" valor={`${camara.movimiento_px.toFixed(2)} px`} origen="RMS del movimiento horizontal de las referencias en toda la ventana" />
          <Medida etiqueta="Giro" valor={`${camara.rotacion_grados.toFixed(2)}°`} origen="Pico del giro de la cámara respecto al primer cuadro" />
          <Medida etiqueta="Residuo" valor={`${camara.residuo_px.toFixed(2)} px`} origen="Lo que queda en las referencias tras compensar" />
        </dl>
      )}

      {espectro ? (
        <figure className="pulso-figura">
          <div style={{ height: 170, position: "relative" }}>
            <CurvasEspectro espectro={espectro} picos={picos} />
          </div>
          <figcaption>
            <span className="pulso-clave">
              <svg width="26" height="8" aria-hidden="true">
                <line x1="0" y1="4" x2="26" y2="4" stroke="var(--accent)" strokeWidth="3" />
              </svg>
              Compensada
            </span>
            <span className="pulso-clave">
              <svg width="26" height="8" aria-hidden="true">
                <line x1="0" y1="4" x2="26" y2="4" stroke="var(--text-2)" strokeWidth="2" strokeDasharray="6 5" />
              </svg>
              Cruda, con el movimiento de la cámara
            </span>
          </figcaption>
        </figure>
      ) : (
        medicion && <p className="pulso-nota">Esta medición no trae espectro: no hubo señal suficiente para calcularlo.</p>
      )}
      <p className="pulso-nota">Umbrales de demostración, sin calibrar con video real.</p>
    </Superficie>
  );
}
