'use strict';
// Ergaebt beide Skin-XMLs (1080p + 720p, identisches Layout in %) um die
// Animations-Controls der Szene. Idempotent: laeuft nur, wenn die neuen
// IDs noch fehlen.
//
// Neue Control-IDs (Z-Ordnung = Dokumentreihenfolge):
//   330-347  Sterne   (nach banner_night, unter Sonne/Chart)
//   360-362  Wolken   (ebenso)
//   365      Sonnen-Strahlen (direkt VOR der Sonne 313)
//   370      Batterie-Puls   (direkt NACH den Fill-Controls 600..682)
// Die Texturen der Flipbook-Controls werden zur Laufzeit per setImage
// gewechselt; die XML-Texturen sind nur Startwerte.

const fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, 'resources', 'skins', 'DefaultSkin');

// Sterne: deterministische Verteilung ueber den oberen Himmel
// (Banner-Hoehe 13.889 %; boxes beginnen bei ~14.8 %).
const STARS = 18;
const starCtrl = (i) => {
  const x = ((i * 61) % 100);            // 0..99, primnah -> keine Reis
  const y = 0.8 + ((i * 37) % 10);       // 0.8..10.8 %
  return '    <control type="image" id="' + (330 + i) + '">\n'
    + '      <left>' + x.toFixed(3) + '%</left><top>' + y.toFixed(3)
    + '%</top><width>1.4%</width><height>2.593%</height>\n'
    + '      <texture>star_3.png</texture>\n'
    + '    </control>\n';
};
const starBlock = Array.from({ length: STARS }, (_, i) => starCtrl(i)).join('');
const cloudBlock = [
  [360, 'cloud_0.png', 6.0, 1.5, 9.0, 4.63],
  [361, 'cloud_1.png', 46.0, 4.5, 12.0, 6.173],
  [362, 'cloud_2.png', 78.0, 7.5, 7.0, 3.6],
].map(c => '    <control type="image" id="' + c[0] + '">\n'
  + '      <left>' + c[2] + '%</left><top>' + c[3] + '%</top><width>'
  + c[4] + '%</width><height>' + c[5] + '%</height>\n'
  + '      <texture>' + c[1] + '</texture>\n'
  + '    </control>\n').join('');
const raysBlock = '    <control type="image" id="365">\n'
  + '      <left>46%</left><top>3%</top><width>8%</width><height>8%</height>\n'
  + '      <texture>sun_rays_00.png</texture>\n'
  + '    </control>\n';
const pulseBlock = '    <control type="image" id="370">\n'
  + '      <left>26.042%</left><top>54.167%</top><width>7.292%</width>'
  + '<height>24.259%</height>\n'
  + '      <texture>batt_pulse_0.png</texture>\n'
  + '    </control>\n';

for (const res of ['1080p', '720p']) {
  const file = path.join(ROOT, res, 'screensaver.xml');
  let xml = fs.readFileSync(file, 'utf8');
  if (xml.includes('id="330"')) { console.log(res + ': uebersprungen (already patched)'); continue; }

  // 1) Sterne + Wolken nach dem banner_night-Block (id 301)
  const bannerNightEnd = xml.indexOf('</control>', xml.indexOf('id="301"'));
  if (bannerNightEnd < 0) throw new Error(res + ': banner_night nicht gefunden');
  const ins1 = bannerNightEnd + '</control>\n'.length;
  xml = xml.slice(0, ins1) + starBlock + cloudBlock + xml.slice(ins1);

  // 2) Strahlen direkt vor der Sonne (id 313)
  const sunStart = xml.lastIndexOf('<control', xml.indexOf('id="313"'));
  if (sunStart < 0) throw new Error(res + ': Sonne nicht gefunden');
  xml = xml.slice(0, sunStart) + raysBlock + xml.slice(sunStart);

  // 3) Puls nach dem letzten Fill-Control (id 682)
  const lastFill = xml.indexOf('id="682"');
  if (lastFill < 0) throw new Error(res + ': letzter Fill nicht gefunden');
  const fillEnd = xml.indexOf('</control>', lastFill) + '</control>\n'.length;
  xml = xml.slice(0, fillEnd) + pulseBlock + xml.slice(fillEnd);

  fs.writeFileSync(file, xml, 'utf8');
  console.log(res + ': gepatcht (' + (xml.match(/id="3[3-7]\d"/g) || []).length
    + ' neue IDs)');
}
