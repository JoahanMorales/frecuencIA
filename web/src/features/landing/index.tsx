// Landing (PU-033): la dirección R4 v2 que eligió el humano (.uak/design/rounds/R4/picks.json), reconstruida en la app.
// motivo: un palito de paleta, repetido hasta ser la torre de tres pisos; una sola cámara la recorre de un nudo de
// palitos a la mesa y de la mesa a la ciudad, y el desplazamiento es esa cámara.
// Honestidad (.uak/design/reglas-ronda.md): es tamizaje; la escena y las gráficas son ilustración del método, sin
// valores medidos; la única cifra de contexto es una frase de docs/HECHOS.md §4 con su fuente; el único edificio con
// nombre es la maqueta y los demás puntos son simulados.
// Con movimiento reducido o sin WebGL las secciones se apilan y la portada muestra el dibujo vectorial con el estado final.
import { useEffect, useMemo, useRef, useState } from "react";

import { proyectar, RUTA_CONTORNO, SIMULADOS, TORRE_A, trazo, type Contorno } from "./contorno";
import type { Escena } from "./escena";
import "./landing.css";

export const ruta = "/";
export const order = 0;

// three.js 0.170.0 vendorizado (MIT, web/public/landing/vendor/): no es dependencia del proyecto ni entra al paquete
// de la app; se pide solo aquí, cuando el landing arma la escena.
// La dirección va completa (con origen) para que el empaquetador no la toque: es un archivo de public/, no del paquete.
const RUTA_THREE = "/landing/vendor/three.module.min.js";
const cargarThree = () => import(/* @vite-ignore */ new URL(RUTA_THREE, window.location.origin).href);
const FUENTE_ISC = "https://ern.com.mx/web/sites/default/files/convencion2018/pdf/04.pdf";
const FUENTE_CAICEDO = "https://www.redalyc.org/journal/496/49671325025/html/";
const TAMIZAJE = "Tamizaje para priorizar inspecciones. No certifica que un edificio sea seguro ni sustituye a un ingeniero estructural.";
const ILUSTRACION = "Ilustración del método, no una medición";

type FormaEstado = "gris" | "verde" | "amarillo" | "rojo";

function hayWebGL(): boolean {
  if (typeof window === "undefined" || typeof window.WebGLRenderingContext === "undefined") return false;
  try {
    const c = document.createElement("canvas");
    return !!(c.getContext("webgl2") || c.getContext("webgl"));
  } catch {
    return false;
  }
}
const pideMenosMovimiento = () =>
  typeof window !== "undefined" && !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

function FormasEstado() {
  return (
    <>
      <circle className="f-gris" cx="18" cy="18" r="11.5" />
      <circle className="f-verde" cx="18" cy="18" r="14" />
      <path className="f-amarillo" d="M18 4 34 32H2Z" />
      <path className="f-rojo" d="M18 3 33 18 18 33 3 18Z" />
    </>
  );
}

/** La forma de un estado del semáforo: siempre acompaña a su texto. */
function Forma({ estado }: { estado: FormaEstado }) {
  return (
    <svg className="landing-ico" viewBox="0 0 36 36" aria-hidden="true" data-pie-forma={estado}>
      <FormasEstado />
    </svg>
  );
}

// Curvas de dibujo, sin valores: dos picos, el de «después» más bajo y corrido a la izquierda.
function pico(centro: number, ancho: number, alto: number): string {
  let d = "";
  for (let x = 0; x <= 240; x += 3) d += `${x ? "L" : "M"}${x} ${(104 - alto / (1 + ((x - centro) / ancho) ** 2)).toFixed(1)}`;
  return d;
}
const PICO_ANTES = pico(168, 6, 96);
const PICO_DESPUES = pico(104, 9, 73);

function Espectro() {
  return (
    <div className="landing-graf">
      <b>Espectro</b>
      <div className="landing-espectro">
        <svg viewBox="0 0 240 112" preserveAspectRatio="none" aria-hidden="true">
          <path className="c-antes" d={PICO_ANTES} />
          <path className="c-despues" d={PICO_DESPUES} />
          <path className="c-eje" d="M0 106H240" />
        </svg>
        <span className="e e-antes">antes</span>
        <span className="e e-despues">después</span>
      </div>
      <span className="landing-eje">frecuencia</span>
      <p className="landing-nota">{ILUSTRACION}</p>
    </div>
  );
}

// Traza de oscilación: cinco golpecitos, cada uno se amortigua (dibujo, sin valores).
const TRAZA = (() => {
  const golpes = [0.25, 0.85, 1.45, 2.05, 2.65];
  let d = "";
  for (let i = 0; i <= 320; i++) {
    const t = (3.3 * i) / 320;
    let s = 0;
    for (const g of golpes) if (t > g) s += Math.exp(-6.5 * (t - g)) * Math.sin(2 * Math.PI * 7.4 * (t - g));
    d += `${i ? "L" : "M"}${i} ${(30 - s * 26).toFixed(1)}`;
  }
  return d;
})();

/** Dibujo vectorial de la torre con el estado final: perdió una diagonal y la cámara marcó una zona por piso. */
function TorreDibujo() {
  return (
    <svg className="torre" viewBox="0 0 460 930" aria-hidden="true" fill="none" strokeLinecap="round">
      <path className="t-suelo" d="M40 901H440" />
      <path className="t-borde" d="M350 635 110 383M110 383 350 130" />
      <path className="t-palo" d="M350 635 110 383M110 383 350 130" />
      <path className="t-borde" d="M110 888V130M350 888V130" />
      <path className="t-palo" d="M110 888V130M350 888V130" />
      <path className="t-borde" d="M79 888H381M79 635H381M79 383H381M79 130H381" />
      <path className="t-palo" d="M79 888H381M79 635H381M79 383H381M79 130H381" />
      <path className="t-borde" d="M52 888 396 866" />
      <path className="t-caido" d="M52 888 396 866" />
      <g className="t-zona">
        <path d="M320 115V100H335M365 100H380V115M380 145V160H365M335 160H320V145" />
        <path d="M320 368V353H335M365 353H380V368M380 398V413H365M335 413H320V398" />
        <path d="M320 620V605H335M365 605H380V620M380 650V665H365M335 665H320V650" />
      </g>
    </svg>
  );
}

function MapaDibujo({ contorno }: { contorno: Contorno | null }) {
  const [x, y] = TORRE_A;
  return (
    <div className="landing-mapa">
      {contorno && (
        <svg viewBox={`-4 -4 ${contorno.ancho + 8} ${(contorno.alto + 8).toFixed(1)}`} aria-hidden="true" data-testid="mapa-cdmx">
          <path className="m-ciudad" d={trazo(contorno.ciudad)} />
          <path className="m-alcaldia" d={contorno.alcaldias.map(trazo).join("")} />
          <circle className="m-disco" cx={x} cy={y} r="15" />
          <path className="f-rojo" d={`M${x} ${y - 10.5} ${x + 10.5} ${y} ${x} ${y + 10.5} ${x - 10.5} ${y}Z`} />
        </svg>
      )}
      <p>
        <b>Torre A&nbsp;· maqueta</b>
        <Forma estado="rojo" /> Revisar primero
      </p>
      <p className="landing-nota">{ILUSTRACION}</p>
    </div>
  );
}

export default function Landing() {
  const raiz = useRef<HTMLDivElement>(null);
  const escenario = useRef<HTMLDivElement>(null);
  const lienzo = useRef<HTMLCanvasElement>(null);
  // El viaje solo se arma si hay WebGL y la persona no pidió menos movimiento; si no, queda la página apilada.
  const [viaje, setViaje] = useState(() => hayWebGL() && !pideMenosMovimiento());
  const [lista, setLista] = useState(false);
  const [geo, setGeo] = useState<unknown>(undefined);
  const contorno = useMemo(() => (geo ? proyectar(geo) : null), [geo]);

  useEffect(() => {
    let vigente = true;
    fetch(RUTA_CONTORNO)
      .then((r) => (r.ok ? r.json() : null))
      .then((j) => vigente && setGeo(j))
      .catch(() => vigente && setGeo(null));
    const mq = window.matchMedia?.("(prefers-reduced-motion: reduce)");
    const alCambiar = () => setViaje(hayWebGL() && !mq.matches);
    mq?.addEventListener?.("change", alCambiar);
    return () => {
      vigente = false;
      mq?.removeEventListener?.("change", alCambiar);
    };
  }, []);

  useEffect(() => {
    if (!viaje || geo === undefined) return;
    if (!contorno) {
      setViaje(false); // sin contorno no hay ciudad que mostrar: queda la versión apilada
      return;
    }
    let vigente = true;
    let escena: Escena | null = null;
    (async () => {
      try {
        const [THREE, modulo] = await Promise.all([cargarThree(), import("./escena")]);
        if (!vigente || !raiz.current || !escenario.current || !lienzo.current) return;
        escena = modulo.montar(THREE, {
          raiz: raiz.current,
          escenario: escenario.current,
          lienzo: lienzo.current,
          contorno,
          alPerder: () => setViaje(false),
        });
        if (!escena) throw new Error("sin WebGL");
        setLista(true);
      } catch {
        if (vigente) setViaje(false);
      }
    })();
    return () => {
      vigente = false;
      escena?.destruir();
      setLista(false);
    };
  }, [viaje, geo, contorno]);

  return (
    <div ref={raiz} className={`landing${viaje ? " landing-viaje" : ""}${lista ? " landing-lista" : ""}`}>
      {viaje && (
        <div className="landing-escenario" ref={escenario}>
          <canvas
            ref={lienzo}
            role="img"
            aria-label={`${ILUSTRACION}: la cámara parte de un nudo de una torre de palitos de paleta de tres pisos, se aleja hasta mostrarla sobre su mesa frente a una cámara en tripié, gira mientras la torre recibe cinco golpecitos y oscila, la mesa se sacude y un tirante cae, y sube hasta ver el contorno de la Ciudad de México con sus 16 alcaldías, donde el punto Torre A, maqueta, cambia de estado.`}
          />
          <span className="landing-rot" aria-hidden="true">
            Torre A&nbsp;· maqueta
          </span>
          {SIMULADOS.map((s) => (
            <span key={s.nombre} className="landing-rot sim" aria-hidden="true">
              {s.nombre}
            </span>
          ))}
          <p className="landing-pie-escena">
            <b>Torre A&nbsp;· maqueta</b>
            <span>
              <Forma estado="gris" /> <span data-pie-estado>Sin línea base</span>
            </span>
            <span className="landing-nota">{ILUSTRACION}</span>
          </p>
        </div>
      )}

      <div className="landing-principal">
        <section className="landing-est landing-heroe landing-izq" aria-labelledby="titular">
          <div className="landing-col">
            <div>
              <h1 id="titular">
                Después del sismo,
                <br />
                qué edificio
                <br />
                revisar primero
              </h1>
              <p className="landing-bajada">Una cámara mide cuánto bajó su frecuencia natural.</p>
              <div className="landing-acciones">
                <a className="landing-btn" href="#/mapa">
                  Abrir el centro de mando
                </a>
                <a className="landing-enlace" href="#/medicion">
                  Tomar pulso
                </a>
              </div>
            </div>
          </div>
          <figure
            className="landing-respaldo"
            aria-label={`${ILUSTRACION}: la torre de palitos perdió una diagonal y el punto Torre A, maqueta, cambió de estado en el contorno de la Ciudad de México.`}
          >
            <TorreDibujo />
            <div className="landing-lateral">
              <MapaDibujo contorno={contorno} />
            </div>
          </figure>
        </section>

        <section className="landing-est landing-izq landing-contexto" aria-labelledby="t-contexto">
          <div className="landing-col">
            <header>
              <h2 id="t-contexto">Con pocos ingenieros, el orden de la revisión importa</h2>
            </header>
            <div className="landing-cuerpo">
              <p className="landing-cifra" aria-hidden="true">
                11,780
              </p>
              <p className="landing-frase">
                Tras el sismo se generaron 11,780 cédulas de inspección rápida, y el propio Instituto para la Seguridad de
                las Construcciones reportó falta de coordinación, revisiones duplicadas y brigadas sin técnicos
                especializados.
              </p>
              <p className="landing-nota">
                Fuente: Instituto para la Seguridad de las Construcciones,{" "}
                <a href={FUENTE_ISC} rel="noreferrer">
                  «Sismo del 19 de septiembre de 2017: estadísticas, análisis y acciones resilientes»
                </a>
                , 16 de octubre de 2018. Son cédulas, no edificios: incluyen revisiones duplicadas.
              </p>
            </div>
          </div>
        </section>

        <section className="landing-est landing-der landing-paso landing-paso-1" id="pasos" aria-labelledby="t-pasos">
          <div className="landing-col">
            <header>
              <h2 id="t-pasos">Cómo se toma el pulso</h2>
              <p className="landing-entra">En la demostración el edificio es una torre de palitos de paleta de 3 pisos.</p>
            </header>
            <div className="landing-cuerpo">
              <div className="landing-fila">
                <span className="landing-n" aria-hidden="true">
                  1
                </span>
                <h3>Apunta la cámara y marca las zonas</h3>
                <p>
                  Una zona por piso sobre la imagen y tres o más de referencia. El nodo dice si la cámara, la luz y los
                  cuadros por segundo alcanzan.
                </p>
                <p className="landing-regla">
                  <b>25</b> cuadros por segundo como mínimo
                </p>
              </div>
            </div>
          </div>
        </section>

        <section className="landing-est landing-der landing-paso" aria-label="Paso 2">
          <div className="landing-col">
            <header />
            <div className="landing-cuerpo">
              <div className="landing-fila">
                <span className="landing-n" aria-hidden="true">
                  2
                </span>
                <h3>Toma el pulso</h3>
                <p>
                  Cinco golpecitos; la torre oscila sola entre uno y otro. La medición sana se guarda como línea base y el
                  edificio pasa a verde.
                </p>
                <div className="landing-graf">
                  <b>Oscilación</b>
                  <svg className="landing-traza" viewBox="0 0 320 60" preserveAspectRatio="none" aria-hidden="true">
                    <path d={TRAZA} />
                  </svg>
                </div>
                <p className="landing-regla">
                  <b>5</b> golpecitos en una ventana de 20 s
                </p>
              </div>
            </div>
          </div>
        </section>

        <section className="landing-est landing-der landing-paso" aria-label="Paso 3">
          <div className="landing-col">
            <header />
            <div className="landing-cuerpo">
              <div className="landing-fila">
                <span className="landing-n" aria-hidden="true">
                  3
                </span>
                <h3>Registra el sismo y mide de nuevo</h3>
                <p>
                  Todos pasan a gris. Con la nueva medición la frecuencia cae en la gráfica y el edificio cambia de color
                  en el mapa, sin recargar.
                </p>
                <Espectro />
                <p className="landing-regla">
                  <b>3</b> golpes válidos o la medición se rechaza
                </p>
              </div>
            </div>
          </div>
        </section>

        <section className="landing-est landing-izq landing-paso landing-paso-4" aria-label="Paso 4">
          <div className="landing-col">
            <header />
            <div className="landing-cuerpo">
              <div className="landing-fila">
                <span className="landing-n" aria-hidden="true">
                  4
                </span>
                <h3>Abre el informe para Protección Civil</h3>
                <p>El orden de inspección con el porqué de cada edificio en lenguaje llano, listo para imprimir.</p>
                <ol className="landing-orden" aria-label="Orden de inspección, ilustración">
                  <li>
                    <span className="k">1</span>
                    <Forma estado="rojo" />
                    <span>
                      <b>Torre A&nbsp;· maqueta</b>
                      <span>Revisar primero</span>
                    </span>
                  </li>
                  {SIMULADOS.map((s, i) => (
                    <li key={s.nombre}>
                      <span className="k">{i + 2}</span>
                      <Forma estado="gris" />
                      <span>
                        <b>{s.nombre}</b>
                        <span>Pendiente de medir tras el sismo</span>
                      </span>
                    </li>
                  ))}
                </ol>
                <p className="landing-nota">{ILUSTRACION}. Los tres edificios numerados son simulados.</p>
                <p className="landing-regla">
                  <b>0</b> video guardado: del nodo solo salen números
                </p>
              </div>
            </div>
          </div>
        </section>

        <section className="landing-est landing-izq landing-semaforo" aria-labelledby="t-semaforo">
          <div className="landing-col">
            <header>
              <h2 id="t-semaforo">Cuatro estados, cada uno con su forma</h2>
              <p className="landing-entra">El estado sale de la caída de frecuencia medida respecto a la línea base.</p>
            </header>
            <div className="landing-cuerpo">
              <ul className="landing-estados">
                <li>
                  <Forma estado="rojo" />
                  <p className="rotulo">Revisar primero</p>
                  <p className="cuando">Rojo. La caída, menos su incertidumbre, pasa de 15&nbsp;%.</p>
                </li>
                <li>
                  <Forma estado="amarillo" />
                  <p className="rotulo">Revisar pronto</p>
                  <p className="cuando">Amarillo. La caída es de 5&nbsp;% o más y supera su incertidumbre.</p>
                </li>
                <li>
                  <Forma estado="verde" />
                  <p className="rotulo">Sin cambio medible</p>
                  <p className="cuando">Verde. Medición aceptada que no cumple ninguna de las dos reglas.</p>
                </li>
                <li>
                  <Forma estado="gris" />
                  <p className="rotulo">
                    <span>Sin línea base</span>
                    <span>Pendiente de medir tras el sismo</span>
                    <span>Medición no concluyente</span>
                  </p>
                  <p className="cuando">Gris. Sin dato no hay color: un edificio sin línea base nunca aparece en verde.</p>
                </li>
              </ul>
              <p className="landing-nota">5&nbsp;% y 15&nbsp;% son umbrales de demostración, sin calibrar.</p>
            </div>
          </div>
        </section>

        <section className="landing-est landing-der landing-limites" aria-labelledby="t-limites">
          <div className="landing-col">
            <header>
              <h2 id="t-limites">Qué es y qué no es</h2>
            </header>
            <div className="landing-cuerpo">
              <div className="landing-dos">
                <h3>Es</h3>
                <ul>
                  <li>Tamizaje: una lista que dice a dónde mandar primero a los ingenieros.</li>
                  <li>Un prototipo que demuestra el principio en una estructura a escala.</li>
                  <li>Una medición con su incertidumbre, que se rechaza cuando no alcanza.</li>
                </ul>
                <h3>No es</h3>
                <ul>
                  <li>No certifica que un edificio sea seguro ni sustituye a un ingeniero estructural.</li>
                  <li>No está probado en edificios reales con cámaras existentes: eso lo validaría el piloto.</li>
                  <li>No guarda ni sube video.</li>
                </ul>
              </div>
              <p className="landing-nota landing-dup">
                La frecuencia también cambia con la masa y la temperatura, y un daño importante puede mover poco la
                frecuencia en estructuras grandes; por eso esto es tamizaje y hace falta un piloto. Fuente:{" "}
                <a href={FUENTE_CAICEDO} rel="noreferrer">
                  Caicedo, Lara-Valencia y Brito (2021), <i>DYNA</i> 88(218)
                </a>
                .
              </p>
            </div>
          </div>
        </section>

        <section className="landing-est landing-der" aria-labelledby="t-gente">
          <div className="landing-col">
            <header>
              <h2 id="t-gente">Para quién</h2>
            </header>
            <dl className="landing-gente landing-cuerpo">
              <div>
                <dt>Coordinadora de Protección Civil</dt>
                <dd>Sabe a dónde mandar primero a los pocos ingenieros que tiene.</dd>
              </div>
              <div>
                <dt>Operador del nodo</dt>
                <dd>Toma el pulso de un edificio sin instalar nada y sabe si la medición fue buena.</dd>
              </div>
              <div>
                <dt>Ingeniero estructural</dt>
                <dd>Ve qué cambió, cuánto y con qué confianza, sin que el sistema finja un dictamen.</dd>
              </div>
              <div>
                <dt>Jefa de Gobierno y su equipo</dt>
                <dd>Entienden la idea sin tecnicismos y la ven funcionar.</dd>
              </div>
            </dl>
          </div>
        </section>

        <section className="landing-est landing-cierre" aria-labelledby="t-cierre">
          <div className="landing-col">
            <h2 id="t-cierre">Le tomamos el pulso a los edificios.</h2>
            <a className="landing-btn" href="#/mapa">
              Abrir el centro de mando
            </a>
          </div>
        </section>
      </div>

      <footer className="landing-pie">
        <div className="dentro">
          <p className="landing-marca">
            <svg width="34" height="14" viewBox="0 0 34 14" aria-hidden="true">
              <rect x="1" y="1" width="32" height="12" rx="6" />
            </svg>
            FrecuencIA
          </p>
          <div>
            <p>{TAMIZAJE}</p>
            <p className="landing-dup">
              Propuesta del equipo: prototipo de demostración con una estructura a escala. La escena es una ilustración
              del método, no una medición.
            </p>
            <p>
              Límites de alcaldías: INEGI, Marco Geoestadístico 2020, vía Datos Abiertos CDMX (CC BY 4.0), simplificados.
              Tipografías Young Serif y Be Vietnam Pro (SIL OFL 1.1). three.js (MIT).
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}
