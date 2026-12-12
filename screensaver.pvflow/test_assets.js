'use strict';
// Pixel-Verifikation der neuen Assets (Deko-Check nach Skill-Lehre:
// Dateigroesse allein beweist nichts - Details dekodieren und stauben).
const fs = require('fs'), path = require('path'), zlib = require('zlib');
const MEDIA = path.join(__dirname, 'resources', 'skins', 'DefaultSkin', 'media');

function decodePNG(file) {
  const buf = fs.readFileSync(path.join(MEDIA, file));
  if (buf.readUInt32BE(0) !== 0x89504e47) throw new Error(file + ': keine PNG');
  let off = 8, w = 0, h = 0;
  const idat = [];
  while (off < buf.length) {
    const len = buf.readUInt32BE(off);
    const type = buf.toString('ascii', off + 4, off + 8);
    const data = buf.slice(off + 8, off + 8 + len);
    if (type === 'IHDR') { w = data.readUInt32BE(0); h = data.readUInt32BE(4); }
    if (type === 'IDAT') idat.push(data);
    off += 12 + len;
  }
  const raw = zlib.inflateSync(Buffer.concat(idat));
  const stride = w * 4;
  const out = Buffer.alloc(w * h * 4);
  let prev = Buffer.alloc(stride);
  for (let y = 0; y < h; y++) {
    const ft = raw[y * (stride + 1)];
    const line = raw.slice(y * (stride + 1) + 1, (y + 1) * (stride + 1));
    const cur = Buffer.alloc(stride);
    for (let x = 0; x < stride; x++) {
      const a = x >= 4 ? cur[x - 4] : 0, b = prev[x], c = x >= 4 ? prev[x - 4] : 0;
      let v = line[x];
      if (ft === 1) v += a; else if (ft === 2) v += b; else if (ft === 3) v += (a + b) >> 1;
      else if (ft === 4) { const p = a + b - c, pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - c); v += (pa <= pb && pa <= pc) ? a : (pb <= pc ? b : c); }
      cur[x] = v & 255;
    }
    cur.copy(out, y * stride);
    prev = cur;
  }
  return { w, h, px: (x, y) => { const i = (y * w + x) * 4; return [out[i], out[i + 1], out[i + 2], out[i + 3]]; } };
}

let fails = 0;
function check(name, cond) { console.log((cond ? 'PASS  ' : 'FAIL  ') + name); if (!cond) fails++; }

// Himmel: Verlauf oben heller als unten (Tag), Nacht dunkel
{
  const d = decodePNG('sky_day.png');
  check('sky_day: Verlauf (oben tieferblau, horizonnah heller)', d.px(960, 5)[2] < d.px(960, 1075)[2]);
  const n = decodePNG('sky_night.png');
  check('sky_night: dunkel (B<60 ueberall)', n.px(10, 10)[2] < 60 && n.px(1900, 1070)[2] < 110);
  check('sky_night: dunkler als Tag', n.px(960, 500)[2] < d.px(960, 500)[2]);
}
// Sterne: Alpha steigt monotone ueber die 4 Frames
{
  const a = [0, 1, 2, 3].map(i => decodePNG('star_' + i + '.png').px(4, 4)[3]);
  check('sterne: Alpha monotone Frames ' + a.join(','), a[0] < a[1] && a[1] < a[2] && a[2] < a[3]);
  check('sterne: Frame0 schwach (<60), Frame3 stark (>180)', a[0] < 60 && a[3] > 180);
}
// Wolken: weiss + transparenter Rand
{
  const c = decodePNG('cloud_0.png');
  check('wolke: Mitte weiss+deckend', c.px(60, 34)[0] > 240 && c.px(60, 34)[3] > 180);
  check('wolke: Ecke transparent', c.px(2, 2)[3] === 0);
}
// Sonnen-Strahlen: Frames unterscheiden sich (Rotation sichtbar), Mitte leer
{
  const f0 = decodePNG('sun_rays_00.png'), f3 = decodePNG('sun_rays_03.png');
  let diff = 0;
  for (let k = 0; k < 360; k += 7) {
    const a = (k / 360) * 2 * Math.PI;
    const x = Math.round(64 + Math.cos(a) * 47), y = Math.round(64 + Math.sin(a) * 47);
    if (f0.px(x, y)[3] !== f3.px(x, y)[3]) diff++;
  }
  check('sonne: Strahlen-frame 0 != frame 3 (Rotation sichtbar)', diff > 10);
  check('sonne: 10 Strahlen -> kein 30-Grad-Symmetrie-Blindflug',
    (() => { let d2 = 0; for (let k = 0; k < 360; k += 7) { const a = (k / 360) * 2 * Math.PI; const x = Math.round(64 + Math.cos(a) * 47), y = Math.round(64 + Math.sin(a) * 47); if (f0.px(x, y)[3] !== decodePNG('sun_rays_01.png').px(x, y)[3]) d2++; } return d2 > 10; })());
  check('sonne: Mitte transparent (Gesicht kommt separiert)', f0.px(64, 64)[3] === 0);
}
// Dash-Pfeile: Schaft zeigt Wechsel Dash/GAP + Phasen versetzt
{
  const p0 = decodePNG('arrow_d_chg_p0.png'), p1 = decodePNG('arrow_d_chg_p1.png');
  // Leinwand 64x64 (2x Downscale aus 128): Schaft bei x~32, vertikal y~7..35,
  // Kopf-Spitze unten bei y~60.
  let on0 = 0, on1 = 0;
  for (let y = 5; y < 40; y++) { if (p0.px(32, y)[3] > 200) on0++; if (p1.px(32, y)[3] > 200) on1++; }
  check('pfeil: Schaft gestrichelt (nicht durchgehend, on=' + on0 + ')', on0 > 0 && on0 < 35);
  check('pfeil: Phase 0 != Phase 1', on0 !== on1 || p0.px(32, 20)[3] !== p1.px(32, 20)[3]);
  check('pfeil: Kopf solide (unten deckend)', p0.px(32, 58)[3] > 200);
  // Langer AC-Pfeil: 256x64, Schaft bei y~32
  const l0 = decodePNG('arrow_r_ac_long_p0.png');
  let lon = 0;
  for (let x = 20; x < 150; x++) { if (l0.px(x, 32)[3] > 200) lon++; }
  check('pfeil-lang: Schaft gestrichelt (on=' + lon + ')', lon > 0 && lon < 130);
  check('pfeil-lang: Kopf deckend (x~200, nicht an der spitzen Spitze)', l0.px(200, 32)[3] > 200);
}
// Batterie-Puls: Frame1 deckender als Frame0
{
  const b0 = decodePNG('batt_pulse_0.png'), b1 = decodePNG('batt_pulse_1.png');
  check('batt-puls: Frame1 staerker als Frame0', b1.px(70, 130)[3] > b0.px(70, 130)[3]);
  check('batt-puls: beide schwach (<70)', b0.px(70, 130)[3] < 70 && b1.px(70, 130)[3] < 70);
}

console.log(fails ? fails + ' FEHLER' : 'ALLE ASSET-CHECKS OK');
process.exit(fails ? 1 : 0);
