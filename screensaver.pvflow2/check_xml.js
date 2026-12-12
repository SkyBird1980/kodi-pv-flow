'use strict';
const fs = require('fs');
for (const res of ['1080p', '720p']) {
  const xml = fs.readFileSync('resources/skins/DefaultSkin/' + res + '/screensaver.xml', 'utf8');
  const open = (xml.match(/<control\b/g) || []).length;
  const close = (xml.match(/<\/control>/g) || []).length;
  const ids = (xml.match(/id="(\d+)"/g) || []).map(s => s.match(/\d+/)[0]);
  const dup = ids.filter((v, i) => ids.indexOf(v) !== i);
  console.log(res + ': control ' + open + '/' + close + (open === close ? ' OK' : ' FEHLER') +
    ', doppelte IDs: ' + (dup.length ? [...new Set(dup)].join(',') : 'keine'));
}
const ax = fs.readFileSync('addon.xml', 'utf8');
console.log('addon.xml non-ascii:', [...ax].filter(c => c.charCodeAt(0) > 127).length);
const st = fs.readFileSync('resources/settings.xml', 'utf8');
console.log('settings.xml parse-Check (Category-Anzahl):', (st.match(/<category/g) || []).length);
