// One engine per canvas: our engine (Phế Thổ wgpu, WebGPU with WebGL2 on phones), the owner's pick 2026-12-16
// ("A. Our engine (Phế Thổ wgpu)"). The engine draws sprites: each sprite is 11 numbers (texture, centre x, centre y,
// half width, half height, turn, red, green, blue, alpha, additive). Pictures are our own SVG drawings, rasterised once
// and kept per page load. Engine source: K:\Projects\0-500kv\khoa\game\phetho-tactics\poc (pkg built with wasm-pack).
import init, { start, type Engine } from "./engine/pocengine.js";
import wasmUrl from "./engine/pocengine_bg.wasm?url";
import rig from "./engine/rig.json?raw";
import anims from "./engine/anims.json?raw";
import show from "./engine/show.json?raw";
import { glowCanvas, raster } from "./scene";

export const VIEW_W = 1280, VIEW_H = 720;
let ready: Promise<unknown> | null = null;
const pics = new Map<string, Promise<{ c: HTMLCanvasElement; x0: number; y0: number }>>();

/** A picture from an SVG string, rasterised once per page load; crop: cut to its drawn pixels. */
export const pic = (svg: string, crop = false) => {
  const k = (crop ? "1" : "0") + svg;
  let p = pics.get(k);
  if (!p) { p = raster(svg, crop) as Promise<{ c: HTMLCanvasElement; x0: number; y0: number }>; pics.set(k, p); }
  return p;
};

export type Stage = {
  eng: Engine; backend: string; canvas: HTMLCanvasElement;
  tex: (key: string, c: HTMLCanvasElement) => number; // upload once per key
  solid: (col: string) => number; glow: number;
  draw: (sprites: number[], now: number) => void;
  /** a texture that changes (the town ground): the first call makes it, later calls replace it in place */
  put: (id: number | null, c: HTMLCanvasElement) => number;
  stop: () => void;
};

// Each stage gets its own GPU device from the engine, and the engine never destroys it: eng.free() drops only the wasm
// side, so every zoom step kept one more device alive until a garbage collection that seldom came (live check
// 2026-12-16: 88 adapters and 45 GPU contexts after 12 round trips; the owner: "Frozen, no response", "c first then a").
// The device each canvas is configured with is kept here and destroyed when its stage stops.
type Dev = { destroy: () => void };
type GpuCtx = { canvas: HTMLCanvasElement | OffscreenCanvas; configure: (c: { device: Dev }) => void };
const devOf = new WeakMap<object, Dev>();
const CtxProto = (globalThis as unknown as { GPUCanvasContext?: { prototype: GpuCtx & { __kept?: boolean } } }).GPUCanvasContext?.prototype;
if (CtxProto && !CtxProto.__kept) {
  const configure = CtxProto.configure;
  CtxProto.configure = function (this: GpuCtx, c: { device: Dev }) { devOf.set(this.canvas, c.device); return configure.call(this, c); };
  CtxProto.__kept = true;
}
/** Free the canvas's GPU now: destroy its WebGPU device, or lose its WebGL2 context, and drop its pixels. */
const freeGpu = (canvas: HTMLCanvasElement) => {
  const dev = devOf.get(canvas);
  if (dev) { try { dev.destroy(); } catch { /* gone */ } devOf.delete(canvas); }
  else { try { (canvas.getContext("webgl2") as WebGL2RenderingContext | null)?.getExtension("WEBGL_lose_context")?.loseContext(); } catch { /* not webgl */ } }
};

export async function openStage(canvas: HTMLCanvasElement): Promise<Stage> {
  ready ??= init({ module_or_path: wasmUrl });
  await ready;
  const eng = await start(canvas, rig, anims, show);
  eng.set_mode(2);
  const ids = new Map<string, number>();
  const tex = (key: string, c: HTMLCanvasElement) => {
    const had = ids.get(key);
    if (had !== undefined) return had;
    const d = c.getContext("2d")!.getImageData(0, 0, c.width, c.height).data;
    const id = eng.add_texture(c.width, c.height, new Uint8Array(d.buffer));
    ids.set(key, id);
    return id;
  };
  const solid = (col: string) => { const c = document.createElement("canvas"); c.width = c.height = 4; const x = c.getContext("2d")!; x.fillStyle = col; x.fillRect(0, 0, 4, 4); return tex("solid:" + col, c); };
  const glow = tex("glow", glowCanvas() as HTMLCanvasElement);
  let live = true;
  return {
    eng, backend: eng.backend(), canvas, tex, solid, glow,
    put: (id, c) => {
      const d = c.getContext("2d")!.getImageData(0, 0, c.width, c.height).data;
      if (id === null || id < 0) return eng.add_texture(c.width, c.height, new Uint8Array(d.buffer));
      eng.update_texture(id, c.width, c.height, new Uint8Array(d.buffer)); return id;
    },
    draw: (sprites, now) => { if (!live) return; eng.set_sprites(new Float32Array(sprites)); eng.frame(now, canvas.width, canvas.height); },
    stop: () => { if (!live) return; live = false; try { eng.free(); } catch { /* already gone */ } freeGpu(canvas); },
  };
}
