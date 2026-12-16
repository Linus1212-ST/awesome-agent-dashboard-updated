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
  eng: Engine; backend: string;
  tex: (key: string, c: HTMLCanvasElement) => number; // upload once per key
  solid: (col: string) => number; glow: number;
  draw: (sprites: number[], now: number) => void;
  stop: () => void;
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
    eng, backend: eng.backend(), tex, solid, glow,
    draw: (sprites, now) => { if (!live) return; eng.set_sprites(new Float32Array(sprites)); eng.frame(now, canvas.width, canvas.height); },
    stop: () => { live = false; try { eng.free(); } catch { /* already gone */ } },
  };
}
