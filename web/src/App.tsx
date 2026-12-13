import type { ComponentType, ReactNode } from "react";

import { AppShell, Boton, NavBar, PageHeader, Superficie, coincide, ir, useHash, type EntradaNav } from "./lib/ui";
import MuestraFicha from "./lib/ui/muestras/MuestraFicha";
import MuestraMapa from "./lib/ui/muestras/MuestraMapa";
import MuestraMedicion from "./lib/ui/muestras/MuestraMedicion";

// Cada feature es web/src/features/<nombre>/index.tsx con `export default` y `export const ruta = "/mapa"`.
// Agregar una feature = crear su carpeta; App.tsx no se toca. Todas se dibujan dentro de AppShell.
// Rutas: #/ landing · #/mapa · #/edificio/:id · #/medicion · #/informe/:id
type FeatureModule = { default: ComponentType<{ params: Record<string, string> }>; ruta?: string; order?: number };

const features = Object.entries(import.meta.glob<FeatureModule>("./features/*/index.tsx", { eager: true }))
  .map(([path, module]) => ({ path, ...module }))
  .filter((f) => typeof f.ruta === "string")
  .sort((a, b) => (a.order ?? 100) - (b.order ?? 100));

// Mientras una feature no exista, su ruta muestra la pantalla bloqueada del design lock (rotulada como muestra).
const MUESTRAS: { ruta: string; Comp: ComponentType }[] = [
  { ruta: "/mapa", Comp: MuestraMapa },
  { ruta: "/medicion", Comp: MuestraMedicion },
  { ruta: "/edificio/:id", Comp: MuestraFicha },
  // Las pantallas bloqueadas siguen visibles aunque la feature ya exista: de aquí salen las capturas del design lock.
  { ruta: "/muestra/mapa", Comp: MuestraMapa },
  { ruta: "/muestra/medicion", Comp: MuestraMedicion },
  { ruta: "/muestra/ficha", Comp: MuestraFicha },
];

const NAV: { href: string; texto: string; prefijo: string }[] = [
  { href: "#/mapa", texto: "Centro de mando", prefijo: "/mapa" },
  { href: "#/medicion", texto: "Tomar pulso", prefijo: "/medicion" },
  { href: "#/informe/abierto", texto: "Informe", prefijo: "/informe" },
];

function EnConstruccion({ titulo }: { titulo: string }) {
  return (
    <>
      <PageHeader titulo={titulo} subtitulo="Esta pantalla todavía no está lista." />
      <div style={{ padding: "0 var(--margen)" }}>
        <Superficie>
          <Boton variante="primario" onClick={() => ir("/mapa")}>
            Abrir el centro de mando
          </Boton>
        </Superficie>
      </div>
    </>
  );
}

export default function App() {
  const hash = useHash();
  let vista: ReactNode = null;
  for (const f of features) {
    const params = coincide(f.ruta!, hash);
    if (params) {
      const Feature = f.default;
      vista = <Feature params={params} />;
      break;
    }
  }
  if (!vista) {
    const m = MUESTRAS.find((x) => coincide(x.ruta, hash));
    if (m) vista = <m.Comp />;
  }
  if (!vista) vista = <EnConstruccion titulo={hash === "/" ? "Pulso Urbano" : "Pantalla no encontrada"} />;

  const entradas: EntradaNav[] = NAV.map((n) => ({ href: n.href, texto: n.texto, activo: hash.startsWith(n.prefijo) }));
  return <AppShell nav={<NavBar entradas={entradas} />}>{vista}</AppShell>;
}
