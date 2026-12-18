'use strict';
// Generiert die Assets fuer screensaver.pvflow2 (animierte Szene).
// Laeuft im Addon-Ordner:  node gen_assets2.js
//
// Neu gegenueber script.pvflow (gen_assets.js):
//   - sky_day/sky_night.png   Vollbild-Himmel (Verlauf) statt flachem bg
//   - star_0..3.png           Stern-Helligkeitsframes (Funkeln per Flipbook)
//   - cloud_0..2.png          Wolkenformen (Drift per setPosition)
//   - sun_rays_00..11.png     Sonnen-Strahlen-Drehframes (Flipbook)
//   - arrow_<dir>_<col>_p<p>.png  GESTRICHTELTE Pfeile, 4 Dash-Phasen
//   - batt_pulse_0/1.png      Batterie-Pulsframes
// Die UI-Textur (panels, banner, batt fill/outline, sun) bleibt 1:1 die aus
// screensaver.pvflow 1.7.9 - wird per Copy-Item uebernommen, nicht neu gebaut.

const fs = require('fs'), path = require('path'), zlib = require('zlib');

const ROOT = __dirname;
const MEDIA = path.join(ROOT, 'resources', 'skins', 'DefaultSkin', 'media');
fs.mkdirSync(MEDIA, { recursive: true });

// ---------------- PNG-Encoder ----------------
let CRC_TABLE = null;
function crc32(buf) {
  if (!CRC_TABLE) {
    CRC_TABLE = new Int32Array(256);
    for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1); CRC_TABLE[n] = c; }
  }
  let c = ~0;
  for (let i = 0; i < buf.length; i++) c = CRC_TABLE[(c ^ buf[i]) & 0xFF] ^ (c >>> 8);
  return ~c;
}
function chunk(type, data) {
  const len = Buffer.alloc(4); len.writeUInt32BE(data.length, 0);
  const td = Buffer.concat([Buffer.from(type, 'ascii'), data]);
  const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(td) >>> 0, 0);
  return Buffer.concat([len, td, crc]);
}
function encodePNG(w, h, rgba) {
  const sig = Buffer.from([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A]);
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4);
  ihdr[8] = 8; ihdr[9] = 6; ihdr[10] = 0; ihdr[11] = 0; ihdr[12] = 0;
  const stride = w * 4;
  const raw = Buffer.alloc((stride + 1) * h);
  for (let y = 0; y < h; y++) {
    raw[y * (stride + 1)] = 0;
    rgba.copy(raw, y * (stride + 1) + 1, y * stride, (y + 1) * stride);
  }
  return Buffer.concat([sig, chunk('IHDR', ihdr), chunk('IDAT', zlib.deflateSync(raw, { level: 9 })), chunk('IEND', Buffer.alloc(0))]);
}

class Img {
  constructor(w, h) { this.w = w; this.h = h; this.d = Buffer.alloc(w * h * 4); }
  setPx(x, y, r, g, b, a) {
    if (x < 0 || y < 0 || x >= this.w || y >= this.h || a <= 0) return;
    if (a > 255) a = 255;
    const i = (y * this.w + x) * 4;
    const sa = a / 255, da = this.d[i + 3] / 255;
    const oa = sa + da * (1 - sa);
    if (oa <= 0) { this.d[i] = this.d[i + 1] = this.d[i + 2] = this.d[i + 3] = 0; return; }
    this.d[i] = Math.round((r * sa + this.d[i] * da * (1 - sa)) / oa);
    this.d[i + 1] = Math.round((g * sa + this.d[i + 1] * da * (1 - sa)) / oa);
    this.d[i + 2] = Math.round((b * sa + this.d[i + 2] * da * (1 - sa)) / oa);
    this.d[i + 3] = Math.round(oa * 255);
  }
  save(name) { fs.writeFileSync(path.join(MEDIA, name), encodePNG(this.w, this.h, this.d)); console.log('  ' + name); }
}

function gradRect(img, x0, y0, w, h, c1, c2) {
  for (let y = 0; y < h; y++) {
    const t = h <= 1 ? 0 : y / (h - 1);
    const r = c1[0] + (c2[0] - c1[0]) * t, g = c1[1] + (c2[1] - c1[1]) * t, b = c1[2] + (c2[2] - c1[2]) * t;
    for (let x = 0; x < w; x++) img.setPx(x0 + x, y0 + y, r, g, b, 255);
  }
}
function circle(img, cx, cy, rad, col, a) {
  const r2 = rad * rad;
  for (let y = Math.floor(cy - rad); y <= cy + rad; y++)
    for (let x = Math.floor(cx - rad); x <= cx + rad; x++) {
      const dx = x - cx, dy = y - cy, d2 = dx * dx + dy * dy;
      if (d2 > r2) continue;
      const edge = Math.min(1, (rad - Math.sqrt(d2)) * 1.5);
      img.setPx(x, y, col[0], col[1], col[2], a * edge);
    }
}
function ellipse(img, cx, cy, rx, ry, col, a) {
  for (let y = Math.floor(cy - ry); y <= cy + ry; y++)
    for (let x = Math.floor(cx - rx); x <= cx + rx; x++) {
      const dx = (x - cx) / rx, dy = (y - cy) / ry, d2 = dx * dx + dy * dy;
      if (d2 > 1) continue;
      const edge = Math.min(1, (1 - Math.sqrt(d2)) * 4);
      img.setPx(x, y, col[0], col[1], col[2], a * edge);
    }
}
function fillRR(img, x, y, w, h, rad, col, a) {
  for (let yy = 0; yy < h; yy++) for (let xx = 0; xx < w; xx++) {
    let inside = true;
    const cx = xx < rad ? rad - xx : (xx >= w - rad ? xx - (w - rad - 1) : 0);
    const cy = yy < rad ? rad - yy : (yy >= h - rad ? yy - (h - rad - 1) : 0);
    if ((xx < rad || xx >= w - rad) && (yy < rad || yy >= h - rad)) {
      inside = cx * cx + cy * cy <= rad * rad;
    }
    if (inside) img.setPx(x + xx, y + yy, col[0], col[1], col[2], a);
  }
}
function eraseRR(img, x, y, w, h, rad) {
  for (let yy = 0; yy < h; yy++) for (let xx = 0; xx < w; xx++) {
    let inside = true;
    const cx = xx < rad ? rad - xx : (xx >= w - rad ? xx - (w - rad - 1) : 0);
    const cy = yy < rad ? rad - yy : (yy >= h - rad ? yy - (h - rad - 1) : 0);
    if ((xx < rad || xx >= w - rad) && (yy < rad || yy >= h - rad)) inside = cx * cx + cy * cy <= rad * rad;
    if (inside) { const i = ((y + yy) * img.w + (x + xx)) * 4; img.d[i] = img.d[i + 1] = img.d[i + 2] = img.d[i + 3] = 0; }
  }
}
function drawSeg(img, x1, y1, x2, y2, thick, col, a) {
  const dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy) || 1;
  const ux = dx / len, uy = dy / len, px = -uy, py = ux, half = thick / 2;
  for (let t = 0; t <= len; t += 0.5) {
    const cx = x1 + ux * t, cy = y1 + uy * t;
    for (let o = -half; o <= half; o += 0.5) {
      const edge = Math.min(1, (half - Math.abs(o)) * 2);
      img.setPx(Math.round(cx + px * o), Math.round(cy + py * o), col[0], col[1], col[2], a * edge);
    }
  }
}
function fillTri(img, x1, y1, x2, y2, x3, y3, col, a) {
  const minX = Math.floor(Math.min(x1, x2, x3)), maxX = Math.ceil(Math.max(x1, x2, x3));
  const minY = Math.floor(Math.min(y1, y2, y3)), maxY = Math.ceil(Math.max(y1, y2, y3));
  const s = (ax, ay, bx, by, cx2, cy2) => (bx - ax) * (cy2 - ay) - (by - ay) * (cx2 - ax);
  for (let y = minY; y <= maxY; y++) for (let x = minX; x <= maxX; x++) {
    const d1 = s(x, y, x1, y1, x2, y2), d2 = s(x, y, x2, y2, x3, y3), d3 = s(x, y, x3, y3, x1, y1);
    const neg = (d1 < 0) || (d2 < 0) || (d3 < 0), pos = (d1 > 0) || (d2 > 0) || (d3 > 0);
    if (!(neg && pos)) img.setPx(x, y, col[0], col[1], col[2], a);
  }
}

// ---------------- Assets ----------------
const DIRV = {
  r: [1, 0], l: [-1, 0], u: [0, -1], d: [0, 1],
  rd: [Math.SQRT1_2, Math.SQRT1_2], ld: [-Math.SQRT1_2, Math.SQRT1_2],
  ru: [Math.SQRT1_2, -Math.SQRT1_2], lu: [-Math.SQRT1_2, -Math.SQRT1_2]
};
const COLORS = {
  amber: [245, 158, 11], ac: [251, 191, 36], chg: [52, 211, 153],
  dis: [167, 139, 250], imp: [239, 68, 68], exp: [34, 197, 94],
  // sur = Textfarbe des Labels "Laden - Ueberschuss" (FF24BFBB)
  sur: [36, 191, 187]
};

// 1) Himmel Tag/Nacht (Vollbild 1920x1080, Verlauf wie die Card:
//    Tag hellblau, Nacht dunkelblau).
{
  const img = new Img(1920, 1080);
  gradRect(img, 0, 0, 1920, 1080, [125, 185, 232], [205, 233, 250]); // Tag
  img.save('sky_day.png');
  const n = new Img(1920, 1080);
  gradRect(n, 0, 0, 1920, 1080, [9, 13, 34], [26, 38, 86]);           // Nacht
  n.save('sky_night.png');
}

// 2) Sterne: 4 Helligkeitsstufen (Flipbook-Funkeln). Radius 3px, weiss.
{
  const ALPHAS = [38, 97, 155, 214]; // ~0.15/0.38/0.61/0.84 * 255
  ALPHAS.forEach((a, i) => {
    const img = new Img(8, 8);
    circle(img, 4, 4, 3.2, [255, 255, 255], a);
    img.save('star_' + i + '.png');
  });
}

// 3) Wolken: 3 Formen (weichliche Ellipsen-Cluster, weiss, halbtransparent).
{
  const shapes = [
    [[0, 0, 34, 13], [24, -7, 21, 11], [-22, -4, 18, 10], [3, -12, 17, 9]],
    [[0, 0, 28, 11], [20, -6, 17, 9], [-18, -3, 15, 8]],
    [[0, 0, 40, 14], [28, -8, 24, 12], [-26, -5, 20, 11], [6, -14, 19, 10]]
  ];
  shapes.forEach((parts, ci) => {
    const img = new Img(120, 60);
    parts.forEach(p => ellipse(img, 60 + p[0], 34 + p[1], p[2], p[3], [255, 255, 255], 215));
    img.save('cloud_' + ci + '.png');
  });
}

// 4) Sonnen-Strahlen: 12 Drehframes (Strahlenkranz ohne Gesicht/Flaeche).
//    Der Strahlenkranz wird HINTER der sun.png (Gesicht) gezeichnet.
{
  const FR = 12, R_OUT = 60, R_IN = 34, N_RAYS = 10;
  for (let f = 0; f < FR; f++) {
    const img = new Img(128, 128);
    const rot = (f / FR) * 2 * Math.PI;
    // Strahlen als Segmente von innen nach aussen
    for (let k = 0; k < N_RAYS; k++) {
      const a = rot + (k / N_RAYS) * 2 * Math.PI;
      const x1 = 64 + Math.cos(a) * R_IN, y1 = 64 + Math.sin(a) * R_IN;
      const x2 = 64 + Math.cos(a) * R_OUT, y2 = 64 + Math.sin(a) * R_OUT;
      drawSeg(img, x1, y1, x2, y2, 7, [255, 214, 90], 235);
    }
    // Duerfer Ring damit die Strahlen zusammenhaengen
    for (let t = 0; t < 360; t += 2) {
      const a = (t / 360) * 2 * Math.PI;
      const x = 64 + Math.cos(a) * R_IN, y = 64 + Math.sin(a) * R_IN;
      img.setPx(Math.round(x), Math.round(y), 255, 214, 90, 200);
      img.setPx(Math.round(x + 1), Math.round(y), 255, 214, 90, 160);
    }
    img.save('sun_rays_' + String(f).padStart(2, '0') + '.png');
  }
}

// 5) Gestrichelte fliessende Pfeile: 4 Dash-Phasen pro Pfeil.
//    Gleiche Geometrie wie die soliden Pfeile (Schaft+Kopf), aber der Schaft
//    ist gestrichelt (Dash 8 / Gap 6, Periode 14) und die Dash-Phase laeuft
//    pro Frame weiter -> Flipbook-Fluss wie stroke-dashoffset in der Card.
function makeDashArrow(dir, col, size, phase) {
  const S = size * 2;
  const img = new Img(S, S);
  const V = DIRV[dir];
  const cx = S / 2, cy = S / 2, P = S * 0.44;
  const tipX = cx + V[0] * P, tipY = cy + V[1] * P;
  const baseX = cx + V[0] * P * 0.12, baseY = cy + V[1] * P * 0.12;
  const tailX = cx - V[0] * P * 0.88, tailY = cy - V[1] * P * 0.88;
  const perpX = -V[1], perpY = V[0];
  const shaftT = S * 0.09, headW = S * 0.21;
  // Geschwanzelter Schaft ( Glow wie beim Original )
  const dx = baseX - tailX, dy = baseY - tailY, len = Math.hypot(dx, dy);
  const ux = dx / len, uy = dy / len;
  const DASH = 8, GAP = 6, PER = DASH + GAP;
  const off = (phase / 4) * PER;
  for (let t = -off % PER; t < len; t += PER) {
    const t0 = Math.max(0, t), t1 = Math.min(len, t + DASH);
    if (t1 <= t0) continue;
    const x1 = tailX + ux * t0, y1 = tailY + uy * t0;
    const x2 = tailX + ux * t1, y2 = tailY + uy * t1;
    drawSeg(img, x1, y1, x2, y2, shaftT * 2.0, col, 60);  // Glow
    drawSeg(img, x1, y1, x2, y2, shaftT, col, 255);       // Schaft
  }
  fillTri(img, tipX, tipY, baseX + perpX * headW, baseY + perpY * headW,
          baseX - perpX * headW, baseY - perpY * headW, col, 255);
  // 2x Downscale
  const out = new Img(size, size);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    let r = 0, g = 0, b = 0, a = 0;
    for (let dy2 = 0; dy2 < 2; dy2++) for (let dx2 = 0; dx2 < 2; dx2++) {
      const i = ((y * 2 + dy2) * S + (x * 2 + dx2)) * 4;
      r += img.d[i]; g += img.d[i + 1]; b += img.d[i + 2]; a += img.d[i + 3];
    }
    out.setPx(x, y, r / 4, g / 4, b / 4, a / 4);
  }
  return out;
}
// Nur die Pfeile, die das Addon tatsaechlich benutzt (aus 1.7.9 media/).
const USED = ['d_chg', 'd_exp', 'ld_ac', 'ld_amber', 'lu_imp',
              'rd_amber', 'rd_exp', 'u_dis',
              'd_amber', 'u_amber',
              // 2.2.3: ru_amber (PV4 -> WR, diagonal) und ld_sur
              // (Ueberschuss-Pfeil in Label-Farbe FF24BFBB)
              'ru_amber', 'ld_sur'];
for (const key of USED) {
  const dir = key.slice(0, key.indexOf('_'));
  const cname = key.slice(key.indexOf('_') + 1);
  for (let p = 0; p < 4; p++) {
    makeDashArrow(dir, COLORS[cname], 64, p)
      .save('arrow_' + key + '_p' + p + '.png');
  }
}
// Langer AC-Pfeil (Kostal->Haus): gleiche Dash-Logik, 256x64-Leinwand.
function makeDashArrowLong(col, phase) {
  const W = 512, H = 128;
  const img = new Img(W, H);
  const cx = W / 2, cy = H / 2;
  const tipX = cx + 210, baseX = cx + 30, tailX = cx - 210;
  const shaftT = 12, headW = 26;
  const DASH = 16, GAP = 12, PER = DASH + GAP;
  const off = (phase / 4) * PER;
  for (let t = -off % PER; t < (baseX - tailX); t += PER) {
    const t0 = Math.max(0, t), t1 = Math.min(baseX - tailX, t + DASH);
    if (t1 <= t0) continue;
    drawSeg(img, tailX + t0, cy, tailX + t1, cy, shaftT * 2.0, col, 60);
    drawSeg(img, tailX + t0, cy, tailX + t1, cy, shaftT, col, 255);
  }
  fillTri(img, tipX, cy, baseX, cy - headW, baseX, cy + headW, col, 255);
  const out = new Img(256, 64);
  for (let y = 0; y < 64; y++) for (let x = 0; x < 256; x++) {
    let r = 0, g = 0, b = 0, a = 0;
    for (let dy2 = 0; dy2 < 2; dy2++) for (let dx2 = 0; dx2 < 2; dx2++) {
      const i = ((y * 2 + dy2) * W + (x * 2 + dx2)) * 4;
      r += img.d[i]; g += img.d[i + 1]; b += img.d[i + 2]; a += img.d[i + 3];
    }
    out.setPx(x, y, r / 4, g / 4, b / 4, a / 4);
  }
  return out;
}
for (let p = 0; p < 4; p++) makeDashArrowLong(COLORS.ac, p).save('arrow_r_ac_long_p' + p + '.png');

// 6) Batterie-Puls: 2 Frames, halbtransparentes Ueberlagerungs-Rechteck
//    (wird ueber der aktiven Fuellung eingeblendet, Takt wie Card pvc-pls).
{
  [0, 1].forEach(f => {
    const img = new Img(140, 262);
    fillRR(img, 10, 18, 120, 238, 10, [255, 255, 255], f === 0 ? 14 : 44);
    img.save('batt_pulse_' + f + '.png');
  });
}

console.log('FERTIG: Assets in ' + MEDIA);
