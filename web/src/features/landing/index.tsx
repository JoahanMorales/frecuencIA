// Landing (PU-024, skill landing-story): la idea en cinco segundos con pantallas reales del producto.
// Textos: IDEA.md §1; la única cifra sale de docs/HECHOS.md §4 («Se puede decir en el pitch») con su fuente.
// Las imágenes de web/public/landing/ son capturas de la app corriendo con datos sintéticos y simulados (rotulados).
import type { ReactNode } from "react";

import { Boton, ir } from "../../lib/ui";
import "./landing.css";

export const ruta = "/";
export const order = 0;

const FUENTE_ISC = "https://ern.com.mx/web/sites/default/files/convencion2018/pdf/04.pdf";
const FUENTE_CAICEDO = "https://www.redalyc.org/journal/496/49671325025/html/";

// `movil`: recorte de la parte legible para pantallas de 640 px o menos (la etiqueta más chica queda en 12 px o más).
type Movil = { img: string; ancho: number; alto: number };
type Paso = { verbo: string; texto: string; img: string; ancho: number; alto: number; movil: Movil; alt: string; pie: string };

const PASOS: Paso[] = [
  {
    verbo: "Tomar el pulso",
    texto:
      "La cámara sigue la oscilación de cada piso de la estructura y saca su frecuencia natural. La medición sana queda como línea base del edificio.",
    img: "/landing/medicion-espectro.webp",
    ancho: 2464,
    alto: 650,
    movil: { img: "/landing/medicion-espectro-movil.webp", ancho: 950, alto: 420 },
    alt: "Pantalla Tomar pulso: espectro de vibración con el pico del edificio en 4.14 Hz, separado del movimiento de la cámara en 1.3 Hz",
    pie: "Tomar pulso · medición del motor sobre un video sintético de la maqueta",
  },
  {
    verbo: "Comparar tras el sismo",
    texto:
      "Después del sismo se mide otra vez. La ficha pone las dos curvas juntas y dice cuánto bajó la frecuencia y con qué incertidumbre.",
    img: "/landing/ficha-antes-despues.webp",
    ancho: 1714,
    alto: 882,
    movil: { img: "/landing/ficha-antes-despues-movil.webp", ancho: 680, alto: 992 },
    alt: "Ficha de la Torre A: espectro de la línea base en 4.20 Hz contra la medición posterior en 3.40 Hz, caída de 19 %",
    pie: "Ficha del edificio · mediciones sintéticas",
  },
  {
    verbo: "Priorizar",
    texto:
      "El centro de mando y el informe ordenan los edificios por caída de frecuencia, con el porqué de cada uno en lenguaje llano.",
    img: "/landing/informe-orden.webp",
    ancho: 1714,
    alto: 1060,
    movil: { img: "/landing/informe-orden-movil.webp", ancho: 680, alto: 815 },
    alt: "Informe para Protección Civil: orden de inspección numerado con la caída de frecuencia de cada edificio",
    pie: "Informe · edificios del simulacro, rotulados como datos de demostración",
  },
];

const PEDIDOS: { que: string; para: string }[] = [
  { que: "Un piloto en edificios públicos", para: "Tomar la línea base de un grupo de edificios antes del próximo sismo." },
  { que: "Acceso controlado a cámaras", para: "Probar la medición con cámaras que ya existen, con permisos definidos y registro de cada uso." },
  { que: "Validación con especialistas", para: "Que ingenieros estructurales comparen el orden propuesto con sus propias inspecciones." },
];

function Seccion({ id, titulo, children, fondo }: { id: string; titulo: string; children: ReactNode; fondo?: string }) {
  return (
    <section aria-labelledby={id} className="landing-seccion" style={{ background: fondo }}>
      <div className="landing-contenedor">
        <h2 id={id} className="landing-h2">
          {titulo}
        </h2>
        {children}
      </div>
    </section>
  );
}

function Captura({ img, ancho, alto, movil, alt, pie }: Omit<Paso, "verbo" | "texto">) {
  return (
    <figure className="landing-captura">
      <picture>
        <source media="(max-width: 640px)" srcSet={movil.img} width={movil.ancho} height={movil.alto} />
        <img src={img} width={ancho} height={alto} alt={alt} loading="lazy" decoding="async" />
      </picture>
      <figcaption>{pie}</figcaption>
    </figure>
  );
}

export default function Landing() {
  const verComo = () => document.getElementById("como-funciona")?.scrollIntoView({ behavior: "smooth", block: "start" });
  return (
    <div className="landing">
      <section className="landing-heroe" aria-labelledby="titulo-landing">
        <div className="landing-heroe-texto">
          <h1 id="titulo-landing" className="landing-h1">
            Después del sismo, qué edificio revisar primero
          </h1>
          <div className="landing-heroe-fila">
            <p className="landing-bajada">
              Una cámara mide cuánto bajó la frecuencia natural de cada edificio respecto a su estado sano y ordena las
              inspecciones.
            </p>
            <div className="flex flex-wrap gap-3">
              <Boton variante="primario" onClick={() => ir("/mapa")}>
                Abrir el centro de mando
              </Boton>
              <Boton variante="secundario" onClick={verComo}>
                Ver cómo funciona
              </Boton>
            </div>
          </div>
        </div>
        <figure className="landing-heroe-captura">
          <picture>
            <source media="(max-width: 640px)" srcSet="/landing/mapa-orden-movil.webp" width={800} height={620} />
            <img
              src="/landing/mapa-orden.webp"
              width={2464}
              height={840}
              alt="Centro de mando: mapa de la Ciudad de México con edificios marcados por estado y, al lado, la lista numerada de qué revisar primero"
              fetchPriority="high"
            />
          </picture>
          <figcaption>Centro de mando con el simulacro de ciudad encendido: edificios simulados, umbrales sin calibrar</figcaption>
        </figure>
      </section>

      <section aria-labelledby="titulo-dolor" className="landing-seccion landing-dolor">
        <div className="landing-contenedor landing-dolor-rejilla">
          <p className="landing-cifra num">
            11,780
          </p>
          <div>
            <h2 id="titulo-dolor" className="landing-h2">
              cédulas de inspección rápida tras el sismo del 19 de septiembre de 2017
            </h2>
            <p className="landing-parrafo">
              El propio Instituto para la Seguridad de las Construcciones reportó falta de coordinación, revisiones
              duplicadas y brigadas sin técnicos especializados. Con pocos ingenieros, el orden de la revisión importa.
            </p>
            <p className="landing-fuente">
              Fuente:{" "}
              <a href={FUENTE_ISC} target="_blank" rel="noreferrer">
                ISC, «Sismo del 19 de septiembre de 2017: estadísticas, análisis y acciones resilientes», 16 oct 2018
              </a>
              . Son cédulas, no edificios: incluyen revisiones duplicadas.
            </p>
          </div>
        </div>
      </section>

      <Seccion id="como-funciona" titulo="Cómo funciona">
        <ol className="landing-pasos">
          {PASOS.map((p, i) => (
            <li key={p.verbo} className={`landing-paso${i % 2 ? " landing-paso-invertido" : ""}`}>
              <div className="landing-paso-texto">
                <span className="landing-paso-n num" aria-hidden="true">
                  {i + 1}
                </span>
                <h3 className="landing-h3">{p.verbo}</h3>
                <p className="landing-parrafo">{p.texto}</p>
              </div>
              <Captura img={p.img} ancho={p.ancho} alto={p.alto} movil={p.movil} alt={p.alt} pie={p.pie} />
            </li>
          ))}
        </ol>
      </Seccion>

      <Seccion id="limites" titulo="Qué es y qué no es" fondo="var(--tint)">
        <div className="landing-dos">
          <div>
            <h3 className="landing-h3">Es</h3>
            <ul className="landing-lista">
              <li>Tamizaje: una lista que dice a dónde mandar primero a los pocos ingenieros.</li>
              <li>Un prototipo que demuestra el principio en una estructura a escala, excitada a mano.</li>
              <li>Un semáforo con reglas fijas: sin línea base previa al sismo, el edificio queda en gris.</li>
            </ul>
          </div>
          <div>
            <h3 className="landing-h3">No es</h3>
            <ul className="landing-lista">
              <li>No certifica que un edificio sea seguro ni sustituye a un ingeniero estructural.</li>
              <li>No está demostrado medir edificios reales con las cámaras que ya existen: eso lo validaría el piloto.</li>
              <li>
                No es infalible: la frecuencia también cambia con la masa y la temperatura, y en estructuras grandes un
                daño importante puede moverla poco (
                <a href={FUENTE_CAICEDO} target="_blank" rel="noreferrer">
                  Caicedo, Lara-Valencia y Brito, 2021
                </a>
                ).
              </li>
            </ul>
          </div>
        </div>
      </Seccion>

      <Seccion id="pedido" titulo="Lo que pedimos al gobierno">
        <ol className="landing-pedidos">
          {PEDIDOS.map((p, i) => (
            <li key={p.que}>
              <span className="landing-paso-n num" aria-hidden="true">
                {i + 1}
              </span>
              <div>
                <h3 className="landing-h3">{p.que}</h3>
                <p className="landing-parrafo">{p.para}</p>
              </div>
            </li>
          ))}
        </ol>
      </Seccion>

      <section className="landing-cierre" aria-labelledby="titulo-cierre">
        <div className="landing-contenedor">
          <h2 id="titulo-cierre" className="landing-h2">
            Mira cómo cambia el orden de inspección
          </h2>
          <Boton variante="primario" onClick={() => ir("/mapa")}>
            Abrir el centro de mando
          </Boton>
        </div>
      </section>

      <footer className="landing-pie">
        <div className="landing-contenedor">
          <p>Pulso Urbano · prototipo de demostración con una estructura a escala.</p>
          <p>
            Mapa: © colaboradores de OpenStreetMap. Límites de alcaldías: INEGI, Marco Geoestadístico 2020, vía Datos
            Abiertos CDMX (CC BY 4.0). Tipografías Bebas Neue y Fira Sans (SIL OFL 1.1).
          </p>
        </div>
      </footer>
    </div>
  );
}
