// La escena del landing: una torre de palitos de paleta sobre su mesa, la cámara en su tripié y la ciudad en relieve.
// El desplazamiento decide en qué capítulo está la cámara; el reloj anima dentro de cada capítulo (golpecitos,
// oscilación amortiguada, sismo). Es una ilustración del método, no una medición: ninguna cifra sale de aquí.
// three.js no es dependencia del proyecto: llega como parámetro, cargado solo en el landing desde
// web/public/landing/vendor/ (ver index.tsx). Los colores se leen de los tokens de web/src/index.css.
import { dentro, SIMULADOS, TORRE_A, type Contorno } from "./contorno";

/* eslint-disable @typescript-eslint/no-explicit-any */
type Tres = any;

export type Escena = { destruir: () => void };
export type Opciones = {
  raiz: HTMLElement;
  escenario: HTMLElement;
  lienzo: HTMLCanvasElement;
  contorno: Contorno;
  /** Se llama si el contexto WebGL se pierde: la página vuelve a la versión apilada. */
  alPerder: () => void;
};

type Estado = "base" | "verde" | "pend" | "rojo";
const TEXTO: Record<Estado, [forma: string, texto: string]> = {
  base: ["gris", "Sin línea base"],
  verde: ["verde", "Sin cambio medible"],
  pend: ["gris", "Pendiente de medir tras el sismo"],
  rojo: ["rojo", "Revisar primero"],
};
const estadoDe = (q: number): Estado => (q < 3.12 ? "base" : q < 3.5 ? "verde" : q < 4.76 ? "pend" : "rojo");

// Calidad: si el equipo no sostiene los cuadros, baja la resolución y luego la sombra. Nunca sube sola.
const NIVELES: { escala: number; sombra: number }[] = [
  { escala: 1, sombra: 2048 },
  { escala: 0.8, sombra: 2048 },
  { escala: 0.8, sombra: 1024 },
  { escala: 0.64, sombra: 1024 },
  { escala: 0.5, sombra: 512 },
  { escala: 0.5, sombra: 0 }, // último recurso: sin sombras
];
const PRESUPUESTO_PX = 5.2e6; // pixeles dibujados como máximo (1920×1080 a densidad 1.58)
const CUADROS_MINIMOS = 40; // por segundo; debajo de esto se baja un nivel

export function montar(THREE: Tres, o: Opciones): Escena | null {
  const { raiz, escenario, lienzo, contorno } = o;
  let renderer: Tres;
  try {
    renderer = new THREE.WebGLRenderer({ canvas: lienzo, antialias: true, alpha: true, powerPreference: "high-performance" });
  } catch {
    return null;
  }
  const estilo = getComputedStyle(raiz);
  const tok = (nombre: string) => new THREE.Color(estilo.getPropertyValue(nombre).trim() || "gray");
  const mezcla = (a: string, b: string, t: number) => tok(a).lerp(tok(b), t);
  /** Un token corrido en matiz, saturación y luz (en sRGB, como se ve en pantalla). */
  const matiz = (nombre: string, dh: number, ds: number, dl: number) => {
    const c = tok(nombre);
    const hsl = c.getHSL({ h: 0, s: 0, l: 0 }, THREE.SRGBColorSpace);
    return c.setHSL(hsl.h + dh, Math.min(1, Math.max(0, hsl.s + ds)), Math.min(1, Math.max(0, hsl.l + dl)), THREE.SRGBColorSpace);
  };
  const C = {
    papel: tok("--bg"),
    tinta: tok("--text"),
    gris: tok("--text-2"),
    guinda: tok("--accent"),
    dorado: tok("--coral"),
    tinte: tok("--tint"),
    blanco: tok("--surface"),
  };

  let nivel = 0;
  let DPR = 1;
  renderer.setClearColor(C.papel, 0);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  const V3 = THREE.Vector3;
  const D2R = Math.PI / 180;
  const FOV = 22;
  const scene = new THREE.Scene();
  const camara = new THREE.PerspectiveCamera(FOV, 1, 1, 1000);
  const camAux = new THREE.PerspectiveCamera(FOV, 1, 1, 1e6);
  const suave = (x: number) => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));
  const entre = (x: number, a: number, b: number) => Math.min(b, Math.max(a, x));

  /* ---- luz: un sol duro desde el poniente y un ambiente cálido; nada más ---- */
  const ambiente = new THREE.AmbientLight(C.blanco, 0.48 * Math.PI);
  ambiente.color.setRGB(1, 0.92, 0.82);
  const sol = new THREE.DirectionalLight(C.blanco, 0.81 * Math.PI);
  sol.color.setRGB(1, 1.07, 1.17);
  const SOL = new V3(Math.sin(250 * D2R) * Math.cos(40 * D2R), Math.sin(40 * D2R), Math.cos(250 * D2R) * Math.cos(40 * D2R));
  sol.castShadow = true;
  let tamSombra = Math.min(NIVELES[0].sombra, renderer.capabilities.maxTextureSize);
  sol.shadow.mapSize.set(tamSombra, tamSombra);
  sol.shadow.bias = -0.00015;
  scene.add(ambiente, sol, sol.target);

  /* ---- contorno dibujado: casco invertido con grosor constante en pantalla ---- */
  const tintaPantalla = C.tinta.getRGB({ r: 0, g: 0, b: 0 }, THREE.SRGBColorSpace);
  const matCasco = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    uniforms: {
      uRes: { value: new THREE.Vector2(1, 1) },
      uPx: { value: 2 },
      uTinta: { value: new V3(tintaPantalla.r, tintaPantalla.g, tintaPantalla.b) },
    },
    vertexShader: `uniform vec2 uRes; uniform float uPx;
      void main(){
        mat4 mm = modelMatrix;
        #ifdef USE_INSTANCING
          mm = modelMatrix * instanceMatrix;
        #endif
        vec4 wp = mm * vec4(position, 1.0);
        vec4 cp = projectionMatrix * viewMatrix * wp;
        vec3 wn = normalize(mat3(mm) * normal);
        vec4 cn = projectionMatrix * viewMatrix * vec4(wp.xyz + wn * 0.05, 1.0);
        vec2 d = (cn.xy / cn.w - cp.xy / cp.w) * uRes;
        float l = length(d);
        if (l > 1e-5) cp.xy += (d / l) * (uPx * 2.0 / uRes) * cp.w;
        gl_Position = cp;
      }`,
    fragmentShader: `uniform vec3 uTinta; void main(){ gl_FragColor = vec4(uTinta, 1.0); }`,
  });
  const cascos: Tres[] = [];
  function casco(geo: Tres, fn: (v: Tres) => void) {
    const g = geo.clone();
    const p = g.attributes.position;
    const n = g.attributes.normal;
    const v = new V3();
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i);
      fn(v);
      v.normalize();
      n.setXYZ(i, v.x, v.y, v.z);
    }
    return g;
  }
  const radialY = (v: Tres) => {
    const l = Math.hypot(v.x, v.z) || 1;
    v.set(v.x / l, Math.sign(v.y) * 0.75, v.z / l);
  };
  const desdeCentro = () => undefined;
  /** Añade a `padre` una pieza con su contorno dibujado. */
  function pieza(padre: Tres, geo: Tres, mat: Tres, normal: (v: Tres) => void, coloca: (m: Tres) => void) {
    const m = new THREE.Mesh(geo, mat);
    const c = new THREE.Mesh(casco(geo, normal), matCasco);
    coloca(m);
    c.position.copy(m.position);
    c.quaternion.copy(m.quaternion);
    cascos.push(c);
    padre.add(m, c);
    return m;
  }

  /* ---- palitos de paleta: extremos redondos, 1 cm de ancho, 2 mm de grueso ---- */
  const ANCHO = 1;
  const GRUESO = 0.2;
  function geoPalito(L: number) {
    const r = ANCHO / 2;
    const h = L / 2 - r;
    const s = new THREE.Shape();
    s.moveTo(r, -h);
    s.lineTo(r, h);
    s.absarc(0, h, r, 0, Math.PI, false);
    s.lineTo(-r, -h);
    s.absarc(0, -h, r, Math.PI, 2 * Math.PI, false);
    const g = new THREE.ExtrudeGeometry(s, { depth: GRUESO, bevelEnabled: false, curveSegments: 10 });
    g.translate(0, 0, -GRUESO / 2);
    return g;
  }
  const normalPalito = (L: number) => (v: Tres) => {
    const h = L / 2 - ANCHO / 2;
    const y = v.y > h ? v.y - h : v.y < -h ? v.y + h : 0;
    const l = Math.hypot(v.x, y) || 1;
    v.set(v.x / l, y / l, Math.sign(v.z) * 0.75);
  };

  const mesa = new THREE.Group(); // la mesa, la torre y el tripié se sacuden juntos
  scene.add(mesa);
  const H = 11;
  const M = 5;
  const PISOS = 3;
  const ALTO = H * PISOS; // centímetros
  const X = new V3(1, 0, 0);
  const Y = new V3(0, 1, 0);
  const Z = new V3(0, 0, 1);
  type Palito = { a: Tres; b: Tres; n: Tres; cae?: boolean };
  type Clase = { L: number; lista: Palito[]; malla?: Tres };
  const clases: Record<string, Clase> = {
    col: { L: H + 1, lista: [] },
    viga: { L: 2 * M + 2.4, lista: [] },
    piso: { L: 2 * M + 1.6, lista: [] },
    diag: { L: Math.hypot(2 * M, H - 1.1) + 1, lista: [] },
  };
  const pon = (c: string, a: number[], b: number[], n: Tres, cae = false) =>
    clases[c].lista.push({ a: new V3(a[0], a[1], a[2]), b: new V3(b[0], b[1], b[2]), n, cae });
  const nivelDe = (k: number) => (k === 0 ? 0.5 : k * H);
  for (let k = 0; k < PISOS; k++) {
    const y0 = k * H;
    const y1 = y0 + H;
    const s = k % 2 ? -1 : 1;
    for (const x of [-M, M]) for (const z of [-M, M]) pon("col", [x, y0 - 0.5, z], [x, y1 + 0.5, z], Z);
    for (const z of [-1, 1]) pon("diag", [-M * s * z, y0 + 0.55, z * (M + 0.4)], [M * s * z, y1 - 0.55, z * (M + 0.4)], Z);
    for (const x of [-1, 1])
      pon("diag", [x * (M + 0.6), y0 + 0.55, -M * s * x], [x * (M + 0.6), y1 - 0.55, M * s * x], X, x < 0 && k === 0);
  }
  for (let k = 0; k <= PISOS; k++) {
    const y = nivelDe(k);
    for (const z of [-1, 1]) pon("viga", [-M - 1.2, y, z * (M + 0.2)], [M + 1.2, y, z * (M + 0.2)], Z);
    for (const x of [-M + 0.3, 0, M - 0.3]) pon("piso", [x, y + 0.6, -M - 0.8], [x, y + 0.6, M + 0.8], Y);
  }
  const CAIDO = { a: new V3(-M - 2.6, 0.1, -8.6), b: new V3(-M - 4.8, 0.1, 5.4) };

  // La madera sale del dorado de la marca, aclarado: si cambia la paleta, cambia la torre.
  const madera = new THREE.MeshLambertMaterial({ color: C.blanco });
  const claro = matiz("--coral", -0.0033, 0.264, 0.2155);
  const oscuro = matiz("--coral", -0.0122, 0.162, 0.1255);
  const tono = new THREE.Color();
  let semilla = 7;
  const azar = () => (semilla = (semilla * 16807) % 2147483647) / 2147483647;
  for (const c of Object.values(clases)) {
    const g = geoPalito(c.L);
    c.malla = new THREE.InstancedMesh(g, madera, c.lista.length);
    c.malla.castShadow = c.malla.receiveShadow = true;
    c.malla.frustumCulled = false;
    c.lista.forEach((_, i) => c.malla.setColorAt(i, tono.copy(claro).lerp(oscuro, azar())));
    const hueco = new THREE.InstancedMesh(casco(g, normalPalito(c.L)), matCasco, c.lista.length);
    hueco.instanceMatrix = c.malla.instanceMatrix;
    hueco.frustumCulled = false;
    cascos.push(hueco);
    mesa.add(c.malla, hueco);
  }
  /* uniones: una gota de pegamento en cada cruce de viga y columna */
  const gotas: Tres[] = [];
  for (let k = 0; k <= PISOS; k++) for (const x of [-M, M]) for (const z of [-1, 1]) gotas.push(new V3(x, nivelDe(k), z * (M + 0.3)));
  const mallaGotas = new THREE.InstancedMesh(
    new THREE.SphereGeometry(0.2, 12, 8),
    new THREE.MeshLambertMaterial({ color: matiz("--coral", -0.0075, 0.019, -0.09) }),
    gotas.length,
  );
  mallaGotas.frustumCulled = false;
  mesa.add(mallaGotas);

  /* la mesa: un disco claro con canto dorado */
  const R_MESA = 34;
  const G_MESA = 2.4;
  const geoMesa = new THREE.CylinderGeometry(R_MESA, R_MESA, G_MESA, 96);
  const matCanto = new THREE.MeshLambertMaterial({ color: C.dorado });
  const tabla = new THREE.Mesh(geoMesa, [matCanto, new THREE.MeshLambertMaterial({ color: mezcla("--tint", "--coral", 0.06) }), matCanto]);
  tabla.position.y = -G_MESA / 2;
  tabla.receiveShadow = true;
  tabla.castShadow = true;
  const cascoMesa = new THREE.Mesh(casco(geoMesa, radialY), matCasco);
  cascoMesa.position.copy(tabla.position);
  cascos.push(cascoMesa);
  mesa.add(tabla, cascoMesa);

  /* ---- la cámara en su tripié, al poniente, mirando la torre (+x) ---- */
  const tripie = new THREE.Group();
  const matCuerpo = new THREE.MeshLambertMaterial({ color: mezcla("--text", "--accent-hover", 0.22) });
  const matGoma = new THREE.MeshLambertMaterial({ color: C.tinta });
  const matMetal = new THREE.MeshLambertMaterial({ color: C.gris });
  const matAnillo = new THREE.MeshLambertMaterial({ color: C.dorado });
  const matCristal = new THREE.MeshLambertMaterial({ color: mezcla("--text", "--text-2", 0.35) });
  const matPantalla = new THREE.MeshLambertMaterial({ color: mezcla("--text-2", "--tint", 0.25) });
  const tubo = (r0: number, r1: number, largo: number, seg = 20) => new THREE.CylinderGeometry(r0, r1, largo, seg);
  // patas en dos tramos, con abrazadera y regatón de goma
  const APICE = new V3(0, 12.2, 0);
  for (let i = 0; i < 3; i++) {
    const a = (i * 120 + 60) * D2R;
    const pie = new V3(Math.cos(a) * 6.6, 0.25, Math.sin(a) * 6.6);
    const dir = new V3().subVectors(APICE, pie);
    const largo = dir.length();
    const u = dir.clone().normalize();
    const giro = new THREE.Quaternion().setFromUnitVectors(Y, u);
    const tramo = (geo: Tres, mat: Tres, desde: number, hasta: number) => {
      const m = new THREE.Mesh(geo, mat);
      m.position.copy(pie).addScaledVector(u, (largo * (desde + hasta)) / 2);
      m.quaternion.copy(giro);
      tripie.add(m);
    };
    tramo(tubo(0.2, 0.2, largo * 0.5, 10), matMetal, 0.02, 0.52);
    tramo(tubo(0.32, 0.32, largo * 0.5, 12), matCuerpo, 0.5, 1);
    tramo(tubo(0.42, 0.42, 0.9, 12), matGoma, 0.46, 0.54);
    const regaton = new THREE.Mesh(new THREE.SphereGeometry(0.36, 12, 8), matGoma);
    regaton.position.copy(pie);
    tripie.add(regaton);
  }
  const en = (x: number, y: number, z: number) => (m: Tres) => m.position.set(x, y, z);
  const tumbado = (x: number, y: number, z: number) => (m: Tres) => {
    m.rotation.z = -Math.PI / 2; // el eje del cilindro apunta a +x, hacia la torre
    m.position.set(x, y, z);
  };
  const add = (geo: Tres, mat: Tres, coloca: (m: Tres) => void) => {
    const m = new THREE.Mesh(geo, mat);
    coloca(m);
    tripie.add(m);
    return m;
  };
  add(tubo(1.0, 0.8, 1.0), matCuerpo, en(0, 12.1, 0)); // cruceta
  add(tubo(0.34, 0.34, 2.6, 12), matMetal, en(0, 13.2, 0)); // columna central
  add(new THREE.SphereGeometry(0.72, 16, 12), matGoma, en(0, 14.4, 0)); // rótula
  add(new THREE.BoxGeometry(2.6, 0.36, 2.2), matCuerpo, en(0.1, 15.05, 0)); // zapata
  add(tubo(0.14, 0.14, 4.2, 8), matMetal, (m) => {
    m.rotation.z = 1.05; // manivela hacia atrás
    m.position.set(-2.0, 13.7, 0.9);
  });
  const YC = 17.2; // altura del eje óptico
  pieza(tripie, new THREE.BoxGeometry(2.3, 3.5, 5.6), matCuerpo, desdeCentro, en(0, YC, 0)); // cuerpo
  pieza(tripie, new THREE.BoxGeometry(1.5, 3.5, 1.5), matCuerpo, desdeCentro, en(0.75, YC, -2.35)); // empuñadura
  pieza(tripie, new THREE.BoxGeometry(1.7, 0.9, 2.1), matCuerpo, desdeCentro, en(-0.1, YC + 2.15, 0.35)); // visor
  add(tubo(0.34, 0.34, 0.3, 14), matMetal, en(0.95, YC + 1.9, -2.35)); // disparador
  add(tubo(0.62, 0.62, 0.42, 18), matMetal, en(-0.1, YC + 1.95, 2.0)); // dial
  add(new THREE.BoxGeometry(0.12, 2.3, 3.5), matPantalla, en(-1.2, YC - 0.1, 0.3)); // pantalla trasera
  add(tubo(1.72, 1.72, 0.4, 32), matMetal, tumbado(1.3, YC, 0.35)); // montura
  pieza(tripie, tubo(1.5, 1.6, 2.0, 32), matCuerpo, radialY, tumbado(2.4, YC, 0.35)); // barril
  add(tubo(1.68, 1.68, 0.8, 32), matGoma, tumbado(2.5, YC, 0.35)); // anillo de enfoque
  pieza(tripie, tubo(1.72, 1.6, 0.6, 32), matAnillo, radialY, tumbado(3.7, YC, 0.35)); // aro dorado del frente
  add(tubo(1.3, 1.3, 0.1, 32), matCristal, tumbado(3.98, YC, 0.35)); // cristal
  add(tubo(0.55, 0.55, 0.1, 24), matGoma, tumbado(4.0, YC, 0.35)); // pupila
  add(new THREE.BoxGeometry(0.14, 0.5, 0.5), new THREE.MeshBasicMaterial({ color: C.guinda }), en(1.18, YC + 1.2, -1.2)); // piloto
  tripie.traverse((m: Tres) => {
    if (m.isMesh && m.material !== matCasco) m.castShadow = true;
  });
  tripie.position.set(-26, 0, 0);
  mesa.add(tripie);

  /* zonas que marca la cámara: una por piso, sobre la cara que mira al tripié */
  const matZona = new THREE.MeshBasicMaterial({ color: C.guinda, transparent: true, opacity: 0 });
  const zonas = new THREE.InstancedMesh(new THREE.BoxGeometry(0.1, 1, 0.24), matZona, 24);
  zonas.frustumCulled = false;
  mesa.add(zonas);

  /* golpecito: tres rayas doradas sobre el nudo */
  const golpe = new THREE.Group();
  const matGolpe = new THREE.MeshBasicMaterial({ color: C.dorado, transparent: true, opacity: 0, depthTest: false });
  for (const a of [-0.6, 0, 0.6]) {
    const r = new THREE.Mesh(new THREE.PlaneGeometry(0.2, 1.3), matGolpe);
    r.rotation.z = -a;
    r.position.set(Math.sin(a) * 1.9, Math.cos(a) * 1.9, 0);
    r.renderOrder = 5;
    golpe.add(r);
  }
  scene.add(golpe);

  /* ---- la ciudad: las 16 alcaldías como relieve bajo de papel ---- */
  const S = 10; // 1 unidad del plano = 10 cm; la mesa queda sobre el punto de la Torre A
  const ALTURAS = [2.2, 3.0, 3.7, 1.7, 2.6, 1.9, 3.3, 2.3, 4.0, 1.6, 2.9, 2.1, 3.6, 4.4, 3.1, 2.4];
  const alturaDe = (i: number) => ALTURAS[i % ALTURAS.length] * S;
  const aMundo = (px: number, py: number): [number, number] => [(px - TORRE_A[0]) * S, (py - TORRE_A[1]) * S];
  const alcaldiaDe = (px: number, py: number) => contorno.alcaldias.findIndex((a) => dentro(a, px, py));
  const anfitriona = Math.max(0, alcaldiaDe(TORRE_A[0], TORRE_A[1]));
  const mapa = new THREE.Group();
  scene.add(mapa);
  const posiciones: number[] = [];
  const normales: number[] = [];
  const colores: number[] = [];
  const matBorde = new THREE.LineBasicMaterial({ color: C.dorado, transparent: true, opacity: 0 });
  const puntosBorde: number[] = [];
  contorno.alcaldias.forEach((pts, i) => {
    const h = i === anfitriona ? ALTURAS[13] * S : alturaDe(i === 13 ? anfitriona : i);
    const forma = new THREE.Shape(pts.map((q) => new THREE.Vector2(...aMundo(q[0], q[1]))));
    const g = new THREE.ExtrudeGeometry(forma, { depth: h, bevelEnabled: false });
    g.rotateX(Math.PI / 2);
    g.translate(0, h, 0);
    const color = C.blanco.clone().lerp(C.tinte, entre(1 - (h / S - 1.6) / 2.8, 0, 1));
    const p = g.attributes.position.array;
    const n = g.attributes.normal.array;
    for (let k = 0; k < p.length; k += 3) {
      posiciones.push(p[k], p[k + 1], p[k + 2]);
      normales.push(n[k], n[k + 1], n[k + 2]);
      colores.push(color.r, color.g, color.b);
    }
    g.dispose();
    pts.forEach((q, k) => {
      const r = pts[(k + 1) % pts.length];
      const [x0, z0] = aMundo(q[0], q[1]);
      const [x1, z1] = aMundo(r[0], r[1]);
      puntosBorde.push(x0, h + 0.4, z0, x1, h + 0.4, z1);
    });
  });
  const geoMapa = new THREE.BufferGeometry();
  geoMapa.setAttribute("position", new THREE.Float32BufferAttribute(posiciones, 3));
  geoMapa.setAttribute("normal", new THREE.Float32BufferAttribute(normales, 3));
  geoMapa.setAttribute("color", new THREE.Float32BufferAttribute(colores, 3));
  // Transición limpia: una pasada que solo escribe profundidad y otra que pinta lo que quedó al frente.
  // Así, a media subida, el relieve se funde entero y nunca se ven sus caras de atrás a través de las de adelante.
  const mapaFondo = new THREE.Mesh(geoMapa, new THREE.MeshBasicMaterial({ colorWrite: false }));
  mapaFondo.renderOrder = -2;
  const matPapel = new THREE.MeshLambertMaterial({ vertexColors: true, transparent: true, opacity: 0, depthFunc: THREE.LessEqualDepth });
  const mapaPapel = new THREE.Mesh(geoMapa, matPapel);
  mapaPapel.renderOrder = -1;
  mapaPapel.castShadow = mapaPapel.receiveShadow = true;
  const geoBorde = new THREE.BufferGeometry();
  geoBorde.setAttribute("position", new THREE.Float32BufferAttribute(puntosBorde, 3));
  mapa.add(mapaFondo, mapaPapel, new THREE.LineSegments(geoBorde, matBorde));
  const BASE_MAPA = -G_MESA - ALTURAS[13] * S;
  mapa.position.y = BASE_MAPA;
  const matSuelo = new THREE.ShadowMaterial({ color: C.tinta, opacity: 0 });
  const suelo = new THREE.Mesh(new THREE.PlaneGeometry(9000, 9000), matSuelo);
  suelo.rotation.x = -Math.PI / 2;
  suelo.position.set(0, BASE_MAPA, 400);
  suelo.receiveShadow = true;
  scene.add(suelo);

  /* puntos sobre el mapa: forma además de color; miran siempre a la cámara */
  const mb = (color: Tres) => new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0, depthTest: false, depthWrite: false });
  const rombo = new THREE.Shape([[0, 0.7], [0.7, 0], [0, -0.7], [-0.7, 0]].map((q) => new THREE.Vector2(q[0], q[1])));
  const triang = new THREE.Shape([[0, 0.72], [0.72, -0.5], [-0.72, -0.5]].map((q) => new THREE.Vector2(q[0], q[1])));
  const GEO: Record<string, Tres> = {
    disco: new THREE.CircleGeometry(1, 48),
    aro: new THREE.RingGeometry(1, 1.12, 48),
    gris: new THREE.RingGeometry(0.38, 0.68, 40),
    verde: new THREE.CircleGeometry(0.64, 40),
    amarillo: new THREE.ShapeGeometry(triang),
    rojo: new THREE.ShapeGeometry(rombo),
    onda: new THREE.RingGeometry(1.12, 1.24, 48),
  };
  const COLOR: Record<string, Tres> = {
    gris: tok("--estado-gris"),
    verde: tok("--estado-verde"),
    amarillo: tok("--estado-amarillo"),
    rojo: tok("--estado-rojo"),
  };
  type PuntoMapa = { g: Tres; mats: Tres[]; formas: Record<string, Tres>; onda: Tres; base: Tres; escala: number; tOnda: number };
  function punto(x: number, y: number, z: number, escala: number): PuntoMapa {
    const g = new THREE.Group();
    const mats: Tres[] = [];
    const formas: Record<string, Tres> = {};
    const capa = (geo: Tres, color: Tres, orden: number) => {
      const mt = mb(color);
      const m = new THREE.Mesh(geo, mt);
      m.renderOrder = orden;
      mats.push(mt);
      g.add(m);
      return m;
    };
    capa(GEO.disco, C.papel, 20);
    capa(GEO.aro, C.tinta, 21);
    for (const e of Object.keys(COLOR)) formas[e] = capa(GEO[e], COLOR[e], 22);
    const onda = new THREE.Mesh(GEO.onda, mb(C.tinta));
    onda.renderOrder = 19;
    g.add(onda);
    scene.add(g);
    return { g, mats, formas, onda, base: new V3(x, y, z), escala, tOnda: -9 };
  }
  const puntos = [punto(0, ALTO + 4, 0, 1)];
  for (const s of SIMULADOS) {
    const [x, z] = aMundo(s.en[0], s.en[1]);
    const i = alcaldiaDe(s.en[0], s.en[1]);
    puntos.push(punto(x, BASE_MAPA + (i < 0 ? ALTURAS[0] * S : i === anfitriona ? ALTURAS[13] * S : alturaDe(i === 13 ? anfitriona : i)), z, 0.8));
  }
  const rotulos = [...escenario.querySelectorAll<HTMLElement>(".landing-rot")];
  const pie = escenario.querySelector<HTMLElement>(".landing-pie-escena")!;
  const pieIco = pie.querySelector<HTMLElement>("[data-pie-forma]")!;
  const pieEstado = pie.querySelector<HTMLElement>("[data-pie-estado]")!;

  /* ---- lo que debe caber entero en el hueco que dejan las cartelas ---- */
  const sujetoMesa: Tres[] = [];
  for (let i = 0; i < 24; i++) {
    const a = (i / 24) * 2 * Math.PI;
    sujetoMesa.push(new V3(Math.cos(a) * R_MESA, 0, Math.sin(a) * R_MESA), new V3(Math.cos(a) * R_MESA, -G_MESA, Math.sin(a) * R_MESA));
  }
  for (const x of [-M - 1.5, M + 1.5]) for (const z of [-M - 1.5, M + 1.5]) sujetoMesa.push(new V3(x, ALTO + 4.5, z));
  sujetoMesa.push(new V3(-26, YC + 3, 3), new V3(-26, YC + 3, -3));
  const sujetoCiudad: Tres[] = [];
  for (const q of contorno.ciudad) {
    const [x, z] = aMundo(q[0], q[1]);
    sujetoCiudad.push(new V3(x, BASE_MAPA, z), new V3(x, BASE_MAPA + 44, z));
  }

  /* ---- la trayectoria: diez estaciones, una por sección; cada componente va por una curva cúbica monótona ---- */
  //            az   el    dist   mira x, y, z
  const K: number[][] = [
    [222, 10, 38, -4.6, 30.6, -4.6], // 0 el nudo
    [240, 13, 188, -8, 15, 0], // 1 la torre entera, su mesa y el tripié
    [295, 12, 150, -9, 15, 0], // 2 junto al tripié: las zonas
    [306, 22, 140, 0, 17, 0], // 3 los golpecitos
    [322, 8, 150, -4, 14, 0], // 4 el sismo, a ras de mesa
    [360, 89.3, 9300, -30, 0, 440], // 5 la ciudad desde arriba
    [360, 89.3, 8900, -30, 0, 440], // 6
    [366, 64, 8000, -30, 0, 440], // 7
    [374, 48, 7400, -30, 0, 400], // 8
    [384, 33, 2900, 0, 0, 40], // 9 de vuelta hacia la torre, que ya es un punto
  ];
  const N = K.length;
  function curva(ys: number[]) {
    const d: number[] = [];
    const m: number[] = [];
    for (let i = 0; i < N - 1; i++) d[i] = ys[i + 1] - ys[i];
    m[0] = d[0];
    m[N - 1] = d[N - 2];
    for (let i = 1; i < N - 1; i++) m[i] = d[i - 1] * d[i] <= 0 ? 0 : (2 * d[i - 1] * d[i]) / (d[i - 1] + d[i]);
    return (x: number) => {
      const i = Math.min(N - 2, Math.max(0, Math.floor(x)));
      const t = entre(x - i, 0, 1);
      const t2 = t * t;
      const t3 = t2 * t;
      return (2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * m[i] + (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * m[i + 1];
    };
  }
  // az, el, ln(dist), mira x y z, foco x, foco y, lado de la cartela de la escena (0 izquierda, 1 derecha)
  let CUR: ((x: number) => number)[] = [];

  const posar = (cam: Tres, az: number, el: number, dist: number, mx: number, my: number, mz: number) => {
    cam.position.set(Math.sin(az * D2R) * Math.cos(el * D2R), Math.sin(el * D2R), Math.cos(az * D2R) * Math.cos(el * D2R)).multiplyScalar(dist);
    cam.position.x += mx;
    cam.position.y += my;
    cam.position.z += mz;
    cam.lookAt(mx, my, mz);
  };

  /* ---- medidas y desplazamiento ---- */
  const estaciones = [...raiz.querySelectorAll<HTMLElement>(".landing-est")];
  let W = 1;
  let Hp = 1;
  let movil = false;
  let anclas: number[] = [];
  let pObj = 0;
  let p = 0;
  let anchoPie = 300;
  let MARGEN = 40;
  let anchosRot: number[] = [];
  let rodillo: HTMLElement | null = null; // quien desplaza: el <main> del armazón en escritorio, la ventana en teléfono
  const tmp = new V3();

  function buscarRodillo(): HTMLElement | null {
    for (let e = raiz.parentElement; e && e !== document.body; e = e.parentElement) {
      const oy = getComputedStyle(e).overflowY;
      if (oy === "auto" || oy === "scroll") return e;
    }
    return null;
  }
  const arriba = () => (rodillo ? rodillo.scrollTop : window.scrollY);

  function encuadrar(i: number, libre: { x0: number; x1: number; y0: number; y1: number }): number[] {
    // En teléfono la escena es una banda apaisada y la ciudad es más alta que ancha: vista desde arriba quedaba chica.
    // Ahí la cámara mira inclinada, y el relieve llena el ancho.
    const k = movil && (i === 5 || i === 6) ? [K[i][0] + (i - 5) * 3, 54, ...K[i].slice(2)] : K[i];
    const cx = (libre.x0 + libre.x1) / 2;
    const cy = (libre.y0 + libre.y1) / 2;
    const lado = cx > W * 0.55 ? 1 : 0;
    if (i === 0) return [k[0], k[1], Math.log(k[2]), k[3], k[4], k[5], cx / W, cy / Hp, lado];
    if (i === N - 1) return [k[0], k[1], Math.log(k[2]), k[3], k[4], k[5], 0.5, entre(cy / Hp, 0.2, 0.5), lado];
    const enMesa = i <= 4;
    const sujeto = enMesa ? sujetoMesa : sujetoCiudad;
    const holgura = enMesa ? 0.9 : movil ? 0.97 : 0.94;
    let dist = k[2];
    let bx = 0;
    let by = 0;
    camAux.aspect = W / Hp;
    for (let vuelta = 0; vuelta < 4; vuelta++) {
      posar(camAux, k[0], k[1], dist, k[3], k[4], k[5]);
      camAux.near = dist * 0.01;
      camAux.far = dist * 10 + 5000;
      camAux.updateProjectionMatrix();
      camAux.updateMatrixWorld(true);
      let x0 = Infinity;
      let x1 = -Infinity;
      let y0 = Infinity;
      let y1 = -Infinity;
      for (const s of sujeto) {
        tmp.copy(s).project(camAux);
        const sx = tmp.x * 0.5 * W;
        const sy = -tmp.y * 0.5 * Hp;
        x0 = Math.min(x0, sx);
        x1 = Math.max(x1, sx);
        y0 = Math.min(y0, sy);
        y1 = Math.max(y1, sy);
      }
      bx = (x0 + x1) / 2;
      by = (y0 + y1) / 2;
      const s = Math.max((x1 - x0) / ((libre.x1 - libre.x0) * holgura), (y1 - y0) / ((libre.y1 - libre.y0) * holgura));
      const nueva = enMesa ? Math.max(k[2], dist * s) : dist * s;
      if (Math.abs(nueva - dist) < dist * 0.004) break;
      dist = nueva;
    }
    return [k[0], k[1], Math.log(dist), k[3], k[4], k[5], (cx - bx) / W, (cy - by) / Hp, lado];
  }

  function medir() {
    rodillo = buscarRodillo();
    const vista = rodillo ? rodillo.clientHeight : window.innerHeight;
    if (raiz.style.getPropertyValue("--vista") !== `${vista}px`) raiz.style.setProperty("--vista", `${vista}px`);
    movil = window.innerWidth < 900;
    W = Math.max(1, escenario.clientWidth);
    Hp = Math.max(1, escenario.clientHeight);
    const base = Math.min(window.devicePixelRatio || 1, 2, Math.sqrt(PRESUPUESTO_PX / (W * Hp)));
    DPR = Math.max(0.5, base * NIVELES[nivel].escala);
    renderer.setPixelRatio(DPR);
    renderer.setSize(W, Hp, false);
    matCasco.uniforms.uRes.value.set(W * DPR, Hp * DPR);
    const sombra = Math.min(NIVELES[nivel].sombra, renderer.capabilities.maxTextureSize);
    sol.castShadow = sombra > 0;
    if (sombra > 0 && sombra !== tamSombra) {
      tamSombra = sombra;
      sol.shadow.mapSize.set(sombra, sombra);
      if (sol.shadow.map) {
        sol.shadow.map.dispose();
        sol.shadow.map = null;
      }
    }

    const cajaEsc = escenario.getBoundingClientRect();
    const techo = rodillo ? rodillo.getBoundingClientRect().top : 0;
    const renglon = movil ? Hp + (vista - Hp) * 0.45 : vista * 0.5;
    const max = Math.max(1, (rodillo ? rodillo.scrollHeight : document.documentElement.scrollHeight) - vista);
    const cols = estaciones.map((e) => e.querySelector<HTMLElement>(".landing-col")!.getBoundingClientRect());
    anclas = cols.map((r) => r.top - techo + arriba() + r.height / 2 - renglon);
    anclas[0] = 0;
    anclas[N - 1] = max;
    for (let i = 1; i < N; i++) anclas[i] = Math.max(anclas[i - 1] + 1, Math.min(anclas[i], max - (N - 1 - i)));
    MARGEN = parseFloat(getComputedStyle(estaciones[0].querySelector(".landing-col")!).paddingLeft) || 40;
    anchoPie = pie.offsetWidth;
    anchosRot = rotulos.map((r) => r.offsetWidth);

    const altoPie = pie.offsetHeight;
    const filas = estaciones.map((e, i) => {
      const r = cols[i];
      const libre = { x0: 0, x1: W, y0: 0, y1: Hp };
      if (movil) libre.y1 = Hp - altoPie;
      else if (i >= 1 && i <= 4) libre.y0 = altoPie + 22; // la cartela de la escena va arriba: la torre empieza debajo
      if (!movil && i === N - 1) libre.y1 = Math.max(Hp * 0.4, Hp - r.height);
      if (!movil && i < N - 1) {
        const der = e.classList.contains("landing-der");
        if (der) libre.x1 = r.left - cajaEsc.left;
        else libre.x0 = r.right - cajaEsc.left;
        // sobre la ciudad la cartela de la escena ocupa una esquina de arriba: el mapa se corre un poco al otro lado
        if (i >= 5) libre[der ? "x0" : "x1"] += (der ? 1 : -1) * anchoPie * 0.3;
      }
      return encuadrar(i, libre);
    });
    CUR = filas[0].map((_, j) => curva(filas.map((f) => f[j])));
    leer();
  }
  function leer() {
    const y = entre(arriba(), anclas[0], anclas[N - 1]);
    let i = 0;
    while (i < N - 2 && y >= anclas[i + 1]) i++;
    pObj = i + entre((y - anclas[i]) / (anclas[i + 1] - anclas[i]), 0, 1);
  }

  /* ---- el pulso: cada golpecito es un impulso; la torre responde como oscilador amortiguado en tiempo real ---- */
  // La frecuencia dibujada es de ilustración (se ve a simple vista); la de la torre real no se conoce.
  type Golpe = { t0: number; f: number; a: number; g: number };
  const golpes: Golpe[] = [];
  let t = 0;
  let proximo = 0.6;
  let enRafaga = 0;
  let programa = "";
  let enSismo = false;
  let tSismo = -99;
  let caida = 0;
  let amp = 0;
  let roto = false;
  function programar(q: number, ts: number) {
    // el desplazamiento elige el capítulo; dentro, el reloj da los golpecitos
    const cual = q < 2.6 ? "uno" : q < 3.5 ? "cinco" : q < 4.75 ? (ts > 2.3 ? "cinco-tras" : "sismo") : "nada";
    if (cual !== programa) {
      programa = cual;
      enRafaga = 0;
      proximo = t + (cual === "cinco-tras" ? 0.1 : 0.45);
    }
    if (cual === "nada" || cual === "sismo" || t < proximo) return;
    if (cual === "uno") {
      golpes.push({ t0: t, f: 2.8, a: 1.9, g: 0.34 });
      proximo = t + 3.4;
      return;
    }
    const tras = cual === "cinco-tras";
    golpes.push({ t0: t, f: tras ? 1.75 : 2.8, a: tras ? 1.7 : 2.1, g: tras ? 0.5 : 0.42 });
    enRafaga++;
    if (enRafaga >= 5) {
      enRafaga = 0;
      proximo = t + 3.6; // deja que la oscilación se apague sola antes de repetir
    } else proximo = t + 0.62;
  }
  function respuesta(): [number, number] {
    let s = 0;
    let ult = 9;
    for (let i = golpes.length - 1; i >= 0; i--) {
      const g = golpes[i];
      const d = t - g.t0;
      const e = Math.exp(-g.a * d);
      if (e < 0.004) {
        golpes.splice(i, 1);
        continue;
      }
      s += g.g * e * Math.sin(2 * Math.PI * g.f * d);
      ult = Math.min(ult, d);
    }
    return [s, ult];
  }
  const forma = (y: number, r: boolean) =>
    y <= 1.2 ? 0 : !r ? Math.pow(y / ALTO, 1.15) : y < H ? (0.55 * y) / H : 0.55 + (0.45 * (y - H)) / (ALTO - H);

  const m4 = new THREE.Matrix4();
  const q4 = new THREE.Quaternion();
  const va = new V3();
  const vb = new V3();
  const ex = new V3();
  const ey = new V3();
  const ez = new V3();
  const mid = new V3();
  const uno = new V3(1, 1, 1);
  const v = new V3();
  const mover = (u: Tres) => {
    if (u.y > 1.2) {
      const d = amp * forma(u.y, roto);
      u.x += d * 0.5;
      u.z += d * 0.86;
    }
    return u;
  };
  function colocar() {
    for (const c of Object.values(clases)) {
      c.lista.forEach((s, i) => {
        va.copy(s.a);
        vb.copy(s.b);
        ez.copy(s.n);
        if (s.cae && caida > 0) {
          const e = suave(caida);
          mover(va).lerp(CAIDO.a, e);
          mover(vb).lerp(CAIDO.b, e);
          va.y += Math.sin(Math.PI * e) * 0.6;
          ez.lerp(Y, e).normalize();
        } else {
          mover(va);
          mover(vb);
        }
        ey.subVectors(vb, va).normalize();
        ez.addScaledVector(ey, -ez.dot(ey)).normalize();
        ex.crossVectors(ey, ez);
        m4.makeBasis(ex, ey, ez).setPosition(mid.addVectors(va, vb).multiplyScalar(0.5));
        c.malla.setMatrixAt(i, m4);
      });
      c.malla.instanceMatrix.needsUpdate = true;
    }
    gotas.forEach((g, i) => {
      mover(v.copy(g));
      m4.compose(v, q4.identity(), uno.set(1, 1, 0.45));
      mallaGotas.setMatrixAt(i, m4);
    });
    mallaGotas.instanceMatrix.needsUpdate = true;
    /* zonas: cuatro esquinas por piso, en el plano de la cara poniente */
    let j = 0;
    const z = 1.9;
    const b = 0.9;
    for (let k = 1; k <= PISOS; k++) {
      mover(v.set(-M - 0.78, k * H, M));
      for (const sy of [-1, 1])
        for (const sz of [-1, 1]) {
          m4.makeScale(1, b, 1).setPosition(v.x, v.y + sy * (z - b / 2), v.z + sz * z);
          zonas.setMatrixAt(j++, m4);
          m4.makeScale(1, 0.24, b / 0.24).setPosition(v.x, v.y + sy * z, v.z + sz * (z - b / 2));
          zonas.setMatrixAt(j++, m4);
        }
    }
    zonas.instanceMatrix.needsUpdate = true;
  }

  const mira = new V3();
  const proy = new V3();
  let estadoVisto = "";
  function cuadroEn(q: number, dt: number) {
    /* cámara */
    const dist = Math.exp(CUR[2](q));
    mira.set(CUR[3](q), CUR[4](q), CUR[5](q));
    const fx = CUR[6](q);
    const fy = CUR[7](q);
    posar(camara, CUR[0](q), CUR[1](q), dist, mira.x, mira.y, mira.z);
    camara.near = Math.max(1, dist * 0.08);
    camara.far = dist * 3 + 3000;
    camara.aspect = W / Hp;
    camara.setViewOffset(W, Hp, (0.5 - fx) * W, (0.5 - fy) * Hp, W, Hp);
    camara.updateMatrixWorld();
    const pxcm = Hp / (2 * dist * Math.tan((FOV / 2) * D2R));

    /* sol: su sombra abarca lo que se mira */
    const medio = entre(dist * 0.42, 62, 2100);
    sol.position.copy(mira).addScaledVector(SOL, medio * 4);
    sol.target.position.copy(mira);
    const sc = sol.shadow.camera;
    sc.left = sc.bottom = -medio;
    sc.right = sc.top = medio;
    sc.near = medio * 0.5;
    sc.far = medio * 8;
    sc.updateProjectionMatrix();
    sol.shadow.normalBias = ((medio * 2) / tamSombra) * 1.3;

    /* sismo: se dispara al cruzar la estación, corre con el reloj y se deshace al volver */
    if (q >= 3.5 && !enSismo) {
      enSismo = true;
      tSismo = t;
    }
    if (q < 3.5) enSismo = false;
    const ts = enSismo ? t - tSismo : -1;
    const env = ts >= 0 && ts < 2 ? Math.sin((Math.PI * ts) / 2) : 0;
    const meta = enSismo && ts > 0.7 ? 1 : 0;
    caida = entre(caida + entre(meta - caida, -dt / 0.5, dt / 0.6), 0, 1);
    roto = caida > 0.5;
    mesa.position.set(
      env * (0.45 * Math.sin(2 * Math.PI * 3.1 * t) + 0.2 * Math.sin(2 * Math.PI * 4.7 * t + 1)),
      0,
      env * 0.3 * Math.sin(2 * Math.PI * 2.6 * t + 2),
    );

    /* golpecitos y oscilación (poca: menos de 1 cm en la azotea) */
    programar(q, ts);
    const [libreOsc, ult] = respuesta();
    amp = libreOsc + env * 0.8 * Math.sin(2 * Math.PI * 2.3 * t + 0.6);
    colocar();
    const chispa = ult < 0.26 && q < 4.6 ? 1 - ult / 0.26 : 0;
    matGolpe.opacity = chispa;
    golpe.visible = chispa > 0.01;
    if (golpe.visible) {
      golpe.position.set(-M + mesa.position.x, ALTO + 1.2, -M);
      golpe.quaternion.copy(camara.quaternion);
      golpe.scale.setScalar(1.25 - chispa * 0.45);
    }

    matZona.opacity = suave((q - 1.55) / 0.35) * (1 - suave((q - 4.25) / 0.3));
    zonas.visible = matZona.opacity > 0.01;

    /* contorno: 1.5 px, y se apaga cuando la torre ya es un punto */
    const px = 1.5 * DPR * entre(pxcm / 3, 0, 1);
    matCasco.uniforms.uPx.value = px;
    const conCasco = px > 0.35 * DPR;
    for (const c of cascos) c.visible = conCasco;

    /* la ciudad aparece al subir */
    const ciudad = suave((q - 4.14) / 0.34);
    mapa.visible = suelo.visible = ciudad > 0.004;
    matPapel.opacity = ciudad;
    matBorde.opacity = ciudad * 0.9;
    matSuelo.opacity = ciudad * 0.26;

    /* estado y puntos */
    const e = estadoDe(q);
    if (e !== estadoVisto) {
      if (estadoVisto) puntos[0].tOnda = t;
      estadoVisto = e;
      pieIco.dataset.pieForma = TEXTO[e][0];
      pieEstado.textContent = TEXTO[e][1];
      anchoPie = pie.offsetWidth;
    }
    const visPuntos = suave((q - 4.5) / 0.18);
    const visRot = suave((q - 4.82) / 0.13);
    const ocupados: [number, number, number][] = [];
    puntos.forEach((pt, i) => {
      const forma3 = i === 0 ? TEXTO[e][0] : "gris";
      const r = Math.max(i === 0 ? 5 : 0, ((movil ? 11 : 15) * pt.escala) / pxcm);
      pt.g.visible = visPuntos > 0.01;
      pt.g.position.copy(pt.base);
      pt.g.position.y += r * 1.15;
      pt.g.quaternion.copy(camara.quaternion);
      pt.g.scale.setScalar(r);
      for (const mt of pt.mats) mt.opacity = visPuntos;
      for (const f of Object.keys(pt.formas)) pt.formas[f].visible = f === forma3;
      const onda = (t - pt.tOnda) / 0.8;
      pt.onda.visible = onda >= 0 && onda < 1 && visPuntos > 0.5;
      if (pt.onda.visible) {
        pt.onda.scale.setScalar(1 + onda * 1.5);
        pt.onda.material.opacity = 1 - onda;
      }
      const rt = rotulos[i];
      if (!rt) return;
      if (visRot > 0.01) {
        proy.copy(pt.g.position).project(camara);
        const cx = (proy.x * 0.5 + 0.5) * W;
        const sy = (0.5 - proy.y * 0.5) * Hp;
        const sep = r * pxcm * 1.15 + 6;
        // a la derecha del punto; si no cabe o pisa otro rótulo, a la izquierda; si tampoco, ese rótulo no se muestra
        const choca = (x: number) => x < 4 || x + anchosRot[i] > W - 4 || ocupados.some((o) => x < o[1] && x + anchosRot[i] > o[0] && Math.abs(sy - o[2]) < 22);
        let sx = cx + sep;
        if (choca(sx)) sx = cx - sep - anchosRot[i];
        const cabe = !choca(sx);
        if (cabe) ocupados.push([sx, sx + anchosRot[i], sy]);
        rt.style.opacity = cabe ? visRot.toFixed(2) : "0";
        rt.style.transform = `translate(${sx.toFixed(1)}px,${sy.toFixed(1)}px) translateY(-50%)`;
      } else if (rt.style.opacity !== "0") rt.style.opacity = "0";
    });
    if (!movil) {
      // cambia de lado sin cruzar la pantalla: se apaga, salta y vuelve a encenderse
      const lado = CUR[8](q);
      pie.style.transform = `translateX(${(lado < 0.5 ? MARGEN : W - MARGEN - anchoPie).toFixed(1)}px)`;
      pie.style.opacity = (suave((Math.abs(2 * lado - 1) - 0.45) / 0.4) * (1 - suave((q - 8.2) / 0.5))).toFixed(2);
    } else if (pie.style.transform) {
      pie.style.transform = "";
      pie.style.opacity = "1";
    }

    renderer.render(scene, camara);
  }

  /* ---- bucle: el avance sigue al desplazamiento con amortiguación; en pausa si la pestaña no se ve ---- */
  let cuadro = 0;
  let previo = 0;
  let sucio = true;
  let contados = 0;
  let acumulado = 0;
  let gracia = 20;
  let dibujados = 0;
  let vivo = true;
  function paso(ahora: number) {
    cuadro = requestAnimationFrame(paso);
    const real = previo ? (ahora - previo) / 1000 : 0.016;
    const dt = Math.min(0.1, real);
    previo = ahora;
    const falta = pObj - p;
    if (Math.abs(falta) > 0.0004) {
      p += falta * (1 - Math.exp(-dt * 5.2));
      sucio = true;
    } else if (p !== pObj) {
      p = pObj;
      sucio = true;
    }
    // sobre la ciudad, sin desplazamiento, nada se mueve: no se dibuja
    const anima = p < 4.9 || t - puntos[0].tOnda < 1;
    if (!anima && !sucio) return;
    t += dt;
    sucio = false;
    cuadroEn(p, dt);
    dibujados++;
    /* degradación automática: si el promedio de un segundo seguido queda bajo el mínimo, baja un nivel */
    if (gracia > 0) gracia--;
    else if (real < 0.5) {
      acumulado += real;
      contados++;
      if (acumulado >= 1) {
        if (contados / acumulado < CUADROS_MINIMOS && nivel < NIVELES.length - 1) {
          nivel++;
          gracia = 6; // los primeros cuadros tras el cambio recompilan y no cuentan
          medir();
        }
        contados = acumulado = 0;
      }
    }
  }
  const andar = () => {
    if (vivo && !cuadro && !document.hidden) {
      previo = 0;
      gracia = 20;
      contados = acumulado = 0;
      cuadro = requestAnimationFrame(paso);
    }
  };
  const parar = () => {
    cancelAnimationFrame(cuadro);
    cuadro = 0;
  };
  const alVer = () => (document.hidden ? parar() : andar());
  const alRodar = () => {
    leer();
    sucio = true;
  };
  let espera = 0;
  const remedir = () => {
    window.clearTimeout(espera);
    espera = window.setTimeout(() => {
      if (!vivo) return;
      medir();
      sucio = true;
    }, 60);
  };
  const alPerder = (ev: Event) => {
    ev.preventDefault();
    destruir();
    o.alPerder();
  };
  document.addEventListener("visibilitychange", alVer);
  window.addEventListener("scroll", alRodar, { passive: true, capture: true });
  window.addEventListener("resize", remedir);
  const observador = "ResizeObserver" in window ? new ResizeObserver(remedir) : null;
  observador?.observe(raiz);
  document.fonts?.ready.then(remedir);
  lienzo.addEventListener("webglcontextlost", alPerder);

  function destruir() {
    if (!vivo) return;
    vivo = false;
    parar();
    window.clearTimeout(espera);
    document.removeEventListener("visibilitychange", alVer);
    window.removeEventListener("scroll", alRodar, { capture: true });
    window.removeEventListener("resize", remedir);
    observador?.disconnect();
    lienzo.removeEventListener("webglcontextlost", alPerder);
    scene.traverse((m: Tres) => {
      m.geometry?.dispose?.();
      for (const mt of Array.isArray(m.material) ? m.material : m.material ? [m.material] : []) mt.dispose?.();
    });
    renderer.dispose();
    delete (window as unknown as Record<string, unknown>).__viaje;
  }

  medir();
  mapa.visible = suelo.visible = true;
  for (const pt of puntos) pt.g.visible = true;
  camara.updateMatrixWorld();
  renderer.compile(scene, camara); // compila todo de una vez: sin tirones al llegar a la ciudad
  p = pObj;
  if (p >= 3.5) {
    enSismo = true;
    tSismo = -99;
    caida = 1;
  }
  cuadroEn(p, 0);
  puntos[0].tOnda = -9;
  // Lectura para las pruebas en navegador: avance, nivel de calidad y amplitud de la oscilación.
  (window as unknown as Record<string, unknown>).__viaje = {
    get p() {
      return p;
    },
    get objetivo() {
      return pObj;
    },
    get nivel() {
      return nivel;
    },
    get dpr() {
      return DPR;
    },
    get sombra() {
      return tamSombra;
    },
    get amp() {
      return amp;
    },
    get cuadros() {
      return dibujados;
    },
    anclas: () => anclas.slice(),
  };
  andar();
  return { destruir };
}
