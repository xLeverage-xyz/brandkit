/*! xl-dither.js · xLeverage brand dither, blue-noise threshold, no dependencies.
 * Usage:
 *   import { dither } from "./noether-dither.js";
 *   const canvas = await dither(imgOrCanvas, { width: 960, fg: "#97FCB9", bg: "#04070A", cell: 1 });
 *   container.appendChild(canvas);
 * Options: width (output px, default source width), fg/bg (hex), cell (dot size, default 1),
 *   contrast (default 1.15), brightness (default 0), invert (default false), hush: [[x0,y0,x1,y1], ...] in 0..1.
 * The mask is the same 64 x 64 blue-noise mask used for every image and pattern in the brand kit. */
const MASK_SRC = "data:image/png;base64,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";
let maskData = null;
async function loadMask() {
  if (maskData) return maskData;
  const img = new Image(); img.src = MASK_SRC; await img.decode();
  const c = document.createElement("canvas"); c.width = c.height = 64;
  const x = c.getContext("2d"); x.drawImage(img, 0, 0);
  const d = x.getImageData(0, 0, 64, 64).data; maskData = new Float32Array(4096);
  for (let i = 0; i < 4096; i++) maskData[i] = (d[i * 4] + 0.5) / 256;
  return maskData;
}
const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
export async function dither(source, opts = {}) {
  const { fg = "#97FCB9", bg = "#04070A", cell = 1, contrast = 1.15, brightness = 0, invert = false, hush = [] } = opts;
  const sw = source.naturalWidth || source.width, sh = source.naturalHeight || source.height;
  const W = Math.round(opts.width || sw), H = Math.round(W * sh / sw);
  const w = Math.max(1, Math.floor(W / cell)), h = Math.max(1, Math.floor(H / cell));
  const work = document.createElement("canvas"); work.width = w; work.height = h;
  const wx = work.getContext("2d", { willReadFrequently: true }); wx.imageSmoothingQuality = "high";
  wx.drawImage(source, 0, 0, w, h);
  const px = wx.getImageData(0, 0, w, h), d = px.data, m = await loadMask();
  const F = hex(fg), B = hex(bg);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = (y * w + x) * 4;
    let L = (0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]) / 255;   // linear-ish luminance
    L = (L - 0.5) * contrast + 0.5 + brightness;
    if (invert) L = 1 - L;
    for (const [x0, y0, x1, y1] of hush) {                                 // thin dots behind text
      const u = x / w, v = y / h, dx = Math.max(x0 - u, u - x1, 0), dy = Math.max(y0 - v, v - y1, 0);
      L *= Math.min(1, Math.pow(Math.hypot(dx, dy) / 0.18, 1.5));
    }
    const on = L > m[(y & 63) * 64 + (x & 63)], C = on ? F : B;
    d[i] = C[0]; d[i + 1] = C[1]; d[i + 2] = C[2]; d[i + 3] = 255;
  }
  wx.putImageData(px, 0, 0);
  const out = document.createElement("canvas"); out.width = w * cell; out.height = h * cell;
  const ox = out.getContext("2d"); ox.imageSmoothingEnabled = false; ox.drawImage(work, 0, 0, out.width, out.height);
  out.style.imageRendering = "pixelated";
  return out;
}
/** Fill a canvas area with a dithered vertical fade, e.g. under a price line. */
export async function ditherFade(ctx, x, y, w, h, { fg = "#97FCB9", from = 0.6, to = 0, cell = 1 } = {}) {
  const m = await loadMask(); ctx.fillStyle = fg;
  for (let j = 0; j < h / cell; j++) {
    const t = j / (h / cell), L = from + (to - from) * t;
    for (let i = 0; i < w / cell; i++) if (L > m[(j & 63) * 64 + (i & 63)]) ctx.fillRect(x + i * cell, y + j * cell, cell, cell);
  }
}
