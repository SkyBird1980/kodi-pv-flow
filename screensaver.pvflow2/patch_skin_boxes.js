'use strict';
// Ergaebt beide Skin-XMLs (1080p + 720p) um die 4 optionalen PV-Boxen
// (PV 1..PV 4), featuregleich zur HA-Card pv-flow-card:
//   406-409  PV 1  (zweiter Ost-String,    zwischen PV Ost und PV West)
//   416-419  PV 2  (zweiter West-String,   rechts von PV West)
//   435-438  PV 3  (dritter Kostal-String, rechts neben dem Kostal WR)
//   475-478  PV 4  (vierter String,        unten links unter dem WR)
// plus 4 DC-Pfeile (513-516, amber). Idempotent: entfernt zuerst alle
// neuen IDs (406..478-Bereich + 513..516) und fuegt sie dann frisch ein.
// Die Box-Grafik nutzt die vorhandene Textur panel_src.png (wie PV Ost/West).

const fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, 'resources', 'skins', 'DefaultSkin');

// Box-Geometrie: x/w in %, y-Offsets relativ zur Box-Top.
// Korrekte Positionen aus der HA-Card pv-flow-card (viewBox 900x528),
// umgerechnet auf Kodi-Prozent (1920x1080 bzw. 1280x720).
// Die bestehenden Boxen (PV Ost/West/Front/Kostal/Haus/Batt/Netz) bleiben
// unveraendert - die neuen optionalen Boxen kommen zusaetzlich dazu.
const BOX_TOP = 18.561, BOX_H = 11.364;
const T_OFF = 1.894, W_OFF = 4.545, K_OFF = 9.848;
const boxGeom = {
  pv1: { x: 10.000, w: 15.556, y: 18.561, title: 'PV 1', kwp: '6,15 kWp' },
  pv2: { x: 47.778, w: 15.556, y: 18.561, title: 'PV 2', kwp: '6,15 kWp' },
  pv3: { x: 29.556, w: 15.111, y: 18.561, title: 'PV 3', kwp: '' },
  pv4: { x: 10.444, w: 15.111, y: 56.818, title: 'PV 4', kwp: '' },
};

// Pfeile: left/top in %, 3.333 x 5.926 (Standard-Pfeilmass).
// Positionen berechnet basierend auf den neuen Box-Geometrien und dem
// Kostal WR bei (20.3125%, 40%). Die Pfeile zeigen von den Boxen zum WR.
const arrowGeom = {
  513: { l: 15.278, t: 32.500 },  // PV1 -> Kostal (unten)
  514: { l: 52.778, t: 32.500 },  // PV2 -> Kostal (unten links)
  515: { l: 34.722, t: 32.500 },  // PV3 -> Kostal (unten)
  516: { l: 15.833, t: 50.000 },  // PV4 -> Kostal (oben)
};

// Neue Control-IDs (Box: image + title + wert [+ kwp]; Pfeile):
//   PV1: 406(image) 407(title) 408(wert) 409(kwp)
//   PV2: 416(image) 417(title) 418(wert) 419(kwp)
//   PV3: 435(image) 436(title) 437(wert)        (kein kwp)
//   PV4: 475(image) 476(title) 477(wert)        (kein kwp)
//   Pfeile: 513, 514, 515, 516
const NEW_IDS = [406, 407, 408, 409, 416, 417, 418, 419,
                 435, 436, 437, 475, 476, 477, 513, 514, 515, 516];

function boxBlock(idImg, idTitle, idWert, idKwp, g, title, kwp) {
  const x = g.x.toFixed(3), w = g.w.toFixed(3), y = g.y.toFixed(3);
  let out = '    <control type="image" id="' + idImg + '">\n'
    + '      <left>' + x + '%</left><top>' + y + '%</top><width>' + w
    + '%</width><height>' + BOX_H + '%</height>\n'
    + '      <texture>panel_src.png</texture>\n'
    + '    </control>\n';
  out += '    <control id="' + idTitle + '" type="label">\n'
    + '      <left>' + x + '%</left><top>' + (g.y + T_OFF).toFixed(3)
    + '%</top><width>' + w + '%</width><height>2.407%</height>\n'
    + '      <label>' + title + '</label>\n'
    + '      <textcolor>FFB8A35E</textcolor>\n'
    + '      <font>font12</font>\n'
    + '      <align>center</align>\n'
    + '    </control>\n';
  out += '    <control type="label" id="' + idWert + '">\n'
    + '      <left>' + x + '%</left><top>' + (g.y + W_OFF).toFixed(3)
    + '%</top><width>' + w + '%</width><height>5%</height>\n'
    + '      <label>0 W</label>\n'
    + '      <textcolor>FFFFFFFF</textcolor>\n'
    + '      <font>font14</font>\n'
    + '      <align>center</align>\n'
    + '    </control>\n';
  if (kwp) {
    out += '    <control id="' + idKwp + '" type="label">\n'
      + '      <left>' + x + '%</left><top>' + (g.y + K_OFF).toFixed(3)
      + '%</top><width>' + w + '%</width><height>2.407%</height>\n'
      + '      <label>' + kwp + '</label>\n'
      + '      <textcolor>FFB8A35E</textcolor>\n'
      + '      <font>font12</font>\n'
      + '      <align>center</align>\n'
      + '    </control>\n';
  }
  return out;
}

function arrowBlock(id, g) {
  return '    <control type="image" id="' + id + '">\n'
    + '      <left>' + g.l + '%</left><top>' + g.t + '%</top><width>3.333%</width><height>5.926%</height>\n'
    + '      <texture>arrow_d_amber.png</texture>\n'
    + '    </control>\n';
}

// Entfernt alle Controls mit den neuen IDs (fuer Idempotenz).
function removeNewControls(xml) {
  for (const id of NEW_IDS) {
    const re = new RegExp('\\s*<control[^>]*id="' + id + '"[^>]*>[\\s\\S]*?</control>\\n?');
    xml = xml.replace(re, '');
  }
  return xml;
}

for (const res of ['1080p', '720p']) {
  const file = path.join(ROOT, res, 'screensaver.xml');
  let xml = fs.readFileSync(file, 'utf8');

  // 1) Alte neue Controls entfernen (Idempotenz).
  xml = removeNewControls(xml);

  // 2) Neue Boxen + Pfeile nach der PV-West-Box (id 412) einfuegen.
  const anchor = xml.indexOf('id="412"');
  if (anchor < 0) throw new Error(res + ': PV-West-kwp (412) nicht gefunden');
  const pos = xml.indexOf('</control>', anchor) + '</control>\n'.length;

  let block = '';
  block += boxBlock(406, 407, 408, 409, boxGeom.pv1, boxGeom.pv1.title, boxGeom.pv1.kwp);
  block += boxBlock(416, 417, 418, 419, boxGeom.pv2, boxGeom.pv2.title, boxGeom.pv2.kwp);
  block += boxBlock(435, 436, 437, 0,    boxGeom.pv3, boxGeom.pv3.title, boxGeom.pv3.kwp);
  block += boxBlock(475, 476, 477, 0,    boxGeom.pv4, boxGeom.pv4.title, boxGeom.pv4.kwp);
  for (const id of [513, 514, 515, 516]) block += arrowBlock(id, arrowGeom[id]);
  xml = xml.slice(0, pos) + block + xml.slice(pos);

  fs.writeFileSync(file, xml, 'utf8');
  const ids = (xml.match(/id="(40[6-9]|41[6-9]|43[5-8]|47[5-8]|51[3-6])"/g) || []);
  console.log(res + ': gepatcht (' + ids.length + ' neue IDs, erwartet 18)');
}
