import { useRef, useState, type KeyboardEvent, type PointerEvent, type ReactNode } from "react";

import { guardarZonas, urlCuadroNodo, type NodoEstado, type Rectangulo, type Zonas } from "../../lib/datos";
import { Boton, COLOR_SERIE, PageLayout, Superficie } from "../../lib/ui";
import { loQueFalta, MIN_REFERENCIAS, numerarPisos } from "./zonas";

type Tipo = "piso" | "referencia";
type Seleccion = { tipo: Tipo; i: number } | null;

const MINIMO_PX = 12;

function normalizar(a: { x: number; y: number }, b: { x: number; y: number }): Rectangulo {
  return {
    x: Math.round(Math.min(a.x, b.x)),
    y: Math.round(Math.min(a.y, b.y)),
    ancho: Math.round(Math.abs(a.x - b.x)),
    alto: Math.round(Math.abs(a.y - b.y)),
  };
}

// Paso 1: sobre un cuadro de la cámara, un rectángulo por piso y al menos tres de referencia.
export function PasoZonas({
  nodo,
  fila,
  avisos,
  alContinuar,
}: {
  nodo: NodoEstado;
  /** Dibuja la fila de pasos con las acciones de este paso. */
  fila: (acciones: ReactNode) => ReactNode;
  avisos: ReactNode;
  alContinuar: () => void;
}) {
  const ancho = nodo.ancho_px ?? 1280;
  const alto = nodo.alto_px ?? 720;
  const [pisos, setPisos] = useState<Rectangulo[]>(nodo.zonas?.pisos ?? []);
  const [referencias, setReferencias] = useState<Rectangulo[]>(nodo.zonas?.referencias ?? []);
  const [tipo, setTipo] = useState<Tipo>("piso");
  const [seleccion, setSeleccion] = useState<Seleccion>(null);
  const [borrador, setBorrador] = useState<Rectangulo | null>(null);
  const [marca, setMarca] = useState(() => Date.now());
  const [guardando, setGuardando] = useState(false);
  const [errorGuardar, setErrorGuardar] = useState<string | null>(null);
  const inicio = useRef<{ x: number; y: number } | null>(null);
  const lienzo = useRef<SVGSVGElement>(null);

  const zonas: Zonas = { pisos: numerarPisos(pisos), referencias };
  const falta = loQueFalta(zonas);

  const enCuadro = (e: PointerEvent<SVGSVGElement>) => {
    const caja = e.currentTarget.getBoundingClientRect();
    return {
      x: Math.min(ancho, Math.max(0, ((e.clientX - caja.left) / Math.max(1, caja.width)) * ancho)),
      y: Math.min(alto, Math.max(0, ((e.clientY - caja.top) / Math.max(1, caja.height)) * alto)),
    };
  };

  const agregar = (rect: Rectangulo, t: Tipo) => {
    if (t === "piso") {
      setPisos((p) => [...p, rect]);
      setSeleccion({ tipo: "piso", i: pisos.length });
    } else {
      setReferencias((r) => [...r, rect]);
      setSeleccion({ tipo: "referencia", i: referencias.length });
    }
  };

  const cambiar = (sel: NonNullable<Seleccion>, f: (r: Rectangulo) => Rectangulo | null) => {
    const aplicar = (lista: Rectangulo[]) =>
      lista.flatMap((r, i) => {
        if (i !== sel.i) return [r];
        const nuevo = f(r);
        return nuevo ? [nuevo] : [];
      });
    if (sel.tipo === "piso") setPisos(aplicar);
    else setReferencias(aplicar);
  };

  const quitar = (sel: NonNullable<Seleccion>) => {
    cambiar(sel, () => null);
    setSeleccion(null);
  };

  const alTeclear = (e: KeyboardEvent<SVGSVGElement>) => {
    if (!seleccion) return;
    const paso = e.shiftKey ? 40 : 10;
    const mover: Record<string, [number, number]> = {
      ArrowLeft: [-paso, 0],
      ArrowRight: [paso, 0],
      ArrowUp: [0, -paso],
      ArrowDown: [0, paso],
    };
    if (e.key in mover) {
      e.preventDefault();
      const [dx, dy] = mover[e.key];
      cambiar(seleccion, (r) => ({
        ...r,
        x: Math.min(ancho - r.ancho, Math.max(0, r.x + dx)),
        y: Math.min(alto - r.alto, Math.max(0, r.y + dy)),
      }));
    } else if (e.key === "Delete" || e.key === "Backspace") {
      e.preventDefault();
      quitar(seleccion);
    }
  };

  const continuar = async () => {
    if (falta) return;
    setGuardando(true);
    setErrorGuardar(null);
    try {
      await guardarZonas(zonas);
      alContinuar();
    } catch (error) {
      setErrorGuardar(error instanceof Error ? error.message : "No se pudieron guardar las zonas.");
    } finally {
      setGuardando(false);
    }
  };

  const dibujar = (r: Rectangulo, t: Tipo, etiqueta: string, sel: boolean) => (
    <g>
      <rect
        x={r.x}
        y={r.y}
        width={r.ancho}
        height={r.alto}
        fill="none"
        stroke={t === "piso" ? COLOR_SERIE.accent : "var(--text)"}
        strokeWidth={sel ? 5 : 3}
        strokeDasharray={t === "referencia" ? "10 6" : undefined}
        vectorEffect="non-scaling-stroke"
      />
      <text x={r.x + 6} y={Math.max(18, r.y - 8)} fontSize={Math.round(alto / 28)} fontWeight="600" fill="var(--surface)" stroke="var(--text)" strokeWidth="4" paintOrder="stroke">
        {etiqueta}
      </text>
    </g>
  );

  const acciones = (
    <>
      <p role="status" style={{ margin: 0, color: falta ? "var(--text)" : "var(--text-2)", fontWeight: falta ? 600 : 400 }}>
        {falta ?? `${zonas.pisos.length} pisos y ${referencias.length} referencias listos`}
      </p>
      <Boton variante="primario" disabled={falta !== null || guardando} onClick={continuar}>
        Continuar a medir
      </Boton>
    </>
  );

  return (
    <PageLayout receta="flujo" heroe={<Superficie>{lienzoYControles()}</Superficie>}>
      {fila(acciones)}
      {avisos}
      {errorGuardar && (
        <p role="alert" style={{ margin: 0, fontWeight: 600 }}>
          {errorGuardar}
        </p>
      )}
    </PageLayout>
  );

  function lienzoYControles() {
    return (
    <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1fr)_360px]">
      <div
        className="relative"
        style={{
          width: `min(100%, ${Math.round((380 * ancho) / alto)}px)`,
          aspectRatio: `${ancho} / ${alto}`,
          background: "var(--tint)",
          borderRadius: "var(--radius-md)",
          overflow: "hidden",
        }}
      >
        <img
          src={urlCuadroNodo(marca)}
          alt="Cuadro actual de la cámara del nodo"
          style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "fill" }}
        />
        <svg
          ref={lienzo}
          viewBox={`0 0 ${ancho} ${alto}`}
          preserveAspectRatio="none"
          tabIndex={0}
          role="application"
          aria-label="Zonas sobre el cuadro de la cámara. Arrastra para dibujar; con una zona elegida, las flechas la mueven y Suprimir la quita."
          onKeyDown={alTeclear}
          onPointerDown={(e) => {
            e.currentTarget.setPointerCapture?.(e.pointerId);
            inicio.current = enCuadro(e);
            setBorrador(null);
          }}
          onPointerMove={(e) => {
            if (inicio.current) setBorrador(normalizar(inicio.current, enCuadro(e)));
          }}
          onPointerUp={(e) => {
            const desde = inicio.current;
            inicio.current = null;
            setBorrador(null);
            if (!desde) return;
            const rect = normalizar(desde, enCuadro(e));
            if (rect.ancho >= MINIMO_PX && rect.alto >= MINIMO_PX) agregar(rect, tipo);
          }}
          style={{ position: "absolute", inset: 0, width: "100%", height: "100%", cursor: "crosshair", touchAction: "none" }}
        >
          {zonas.pisos.map((p, i) => (
            <g key={`p${i}`}>{dibujar(p, "piso", `Piso ${p.n}`, seleccion?.tipo === "piso" && seleccion.i === i)}</g>
          ))}
          {referencias.map((r, i) => (
            <g key={`r${i}`}>{dibujar(r, "referencia", `Ref. ${i + 1}`, seleccion?.tipo === "referencia" && seleccion.i === i)}</g>
          ))}
          {borrador && dibujar(borrador, tipo, tipo === "piso" ? "Piso" : "Ref.", true)}
        </svg>
      </div>

      <div className="flex min-w-0 flex-col gap-3">
        <p style={{ margin: 0, fontSize: 16 }}>
          Arrastra sobre el cuadro: un rectángulo por piso y al menos {MIN_REFERENCIAS} de referencia a ambos lados de la torre,
          a su misma distancia y fuera de la plataforma que se mueve.
        </p>
        <div className="flex flex-wrap gap-2" role="group" aria-label="Qué vas a marcar">
          <Boton tam="sm" variante={tipo === "piso" ? "secundario" : "fantasma"} aria-pressed={tipo === "piso"} onClick={() => setTipo("piso")}>
            Marcar pisos
          </Boton>
          <Boton tam="sm" variante={tipo === "referencia" ? "secundario" : "fantasma"} aria-pressed={tipo === "referencia"} onClick={() => setTipo("referencia")}>
            Marcar referencias
          </Boton>
        </div>
        <ul className="m-0 grid list-none grid-cols-2 gap-x-3 p-0" aria-label="Zonas marcadas">
          {[
            ...pisos.map((_, i) => ({ tipo: "piso" as const, i })),
            ...referencias.map((_, i) => ({ tipo: "referencia" as const, i })),
          ].map((sel) => {
            const nombre = sel.tipo === "piso" ? `Piso ${zonas.pisos[sel.i].n}` : `Referencia ${sel.i + 1}`;
            const elegida = seleccion?.tipo === sel.tipo && seleccion.i === sel.i;
            return (
              <li key={`${sel.tipo}${sel.i}`} className="flex items-center justify-between gap-2 whitespace-nowrap" style={{ fontSize: 16 }}>
                <button
                  type="button"
                  className="boton-fantasma"
                  aria-pressed={elegida}
                  onClick={() => {
                    setSeleccion(sel);
                    lienzo.current?.focus();
                  }}
                  style={{ background: "transparent", border: 0, padding: "6px 0", font: "inherit", fontWeight: elegida ? 600 : 400, color: "var(--text)", cursor: "pointer" }}
                >
                  {nombre}
                </button>
                <Boton tam="sm" variante="fantasma" onClick={() => quitar(sel)} aria-label={`Quitar ${nombre}`}>
                  Quitar
                </Boton>
              </li>
            );
          })}
        </ul>
        <div className="flex flex-wrap gap-2">
          <Boton tam="sm" variante="fantasma" onClick={() => agregar({ x: Math.round(ancho / 2 - 60), y: Math.round(alto / 2 - 30), ancho: 120, alto: 60 }, tipo)}>
            Agregar al centro
          </Boton>
          <Boton tam="sm" variante="fantasma" onClick={() => setMarca(Date.now())}>
            Tomar otro cuadro
          </Boton>
        </div>
      </div>
    </div>
    );
  }
}
