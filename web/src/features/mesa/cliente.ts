// Cliente de la mesa sísmica (docs/mesa.md). Vive aquí: esta pantalla no edita web/src/lib/datos/.
export type MesaEstado = {
  disponible: boolean;
  motivo: string | null;
  arduino_conectado: boolean;
  temblando: boolean;
  intensidad: number | null;
  segundos: number | null;
  transcurrido_s: number | null;
  fuerza_pct: number | null;
  motor_pct: number | null;
  escenario: string | null;
  fase: number | null;
  fases: number | null;
};

async function pedir<T>(ruta: string, cuerpo?: unknown): Promise<T> {
  let respuesta: Response;
  try {
    respuesta = await fetch(`/api/mesa${ruta}`, {
      method: cuerpo === undefined ? "GET" : "POST",
      headers: { "Content-Type": "application/json" },
      body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
    });
  } catch {
    throw new Error("El servidor no responde: revise que la app siga abierta.");
  }
  const datos: unknown = await respuesta.json().catch(() => null);
  if (!respuesta.ok) {
    const detalle = (datos as { detail?: unknown } | null)?.detail;
    throw new Error(typeof detalle === "string" ? detalle : `El servidor respondió ${respuesta.status}.`);
  }
  return datos as T;
}

export const leerEstado = () => pedir<MesaEstado>("/estado");
export const iniciarSismo = (intensidad: number, segundos: number) => pedir<{ ok: boolean }>("/sismo", { intensidad, segundos });
export const pararMesa = () => pedir<{ ok: boolean }>("/parar", {});
