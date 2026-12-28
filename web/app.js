'use strict';

const $ = id => document.getElementById(id);
const STORAGE_KEY = 'homelab-links-v4';
const IGNORED_KEY = 'homelab-discovery-ignored-v1';
const USAGE_KEY = 'homelab-usage-v1';
const SYNCED_KEY = 'homelab-synced-v1';
const ACCENT_KEY = 'homelab-accent-v1';
const THEME_KEY = 'homelab-theme-v1';
const TILES_KEY = 'homelab-tiles-v1';
const VISIT_KEY = 'homelab-visit-v1';
const LOGIN_KEY = 'homelab-login-v1'; // '1' while the server requires a login.
const USAGE_HALF_LIFE = 30 * 24 * 60 * 60 * 1000; // A click counts half after 30 days.
const QUICK_LIMIT = 8;
const GROUPS = ['Geschäftlich', 'Privat', 'Anwendungen', 'Infra', 'Netzwerk', 'Kameras', 'Smart Home', 'Sonstiges'];
const LEGACY_GROUP = { Router:'Netzwerk', Proxy:'Netzwerk', Apps:'Geschäftlich', Docker:'Geschäftlich', Dokumente:'Geschäftlich', Proxmox:'Infra', Storage:'Infra' };
const ICONS = {
  home:'M3 10 12 3l9 7v11h-7v-7h-4v7H3Z',
  grid:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  radar:'M21 12a9 9 0 1 1-9-9 M17 12a5 5 0 1 1-5-5 M12 12 21 3 M16 3h5v5',
  star:'m12 3 2.8 5.7 6.3.9-4.5 4.4 1 6.2-5.6-3-5.6 3 1-6.2-4.5-4.4 6.3-.9Z',
  server:'M4 3h16v7H4z M4 14h16v7H4z M7 6.5h.01 M7 17.5h.01 M11 6.5h6 M11 17.5h6',
  settings:'m9 3-.8 2.5-2.6.5-1.6 2.8 1.7 2v2.4l-1.7 2 1.6 2.8 2.6.5L9 21h6l.8-2.5 2.6-.5 1.6-2.8-1.7-2v-2.4l1.7-2L18.4 6l-2.6-.5L15 3Z M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
  network:'M9 3h6v5H9z M3 16h6v5H3z M15 16h6v5h-6z M12 8v4 M6 16v-4h12v4',
  plus:'M12 5v14 M5 12h14',
  layers:'m12 3 10 5-10 5L2 8Z M2 12l10 5 10-5 M2 16l10 5 10-5',
  refresh:'M20 7v5h-5 M4 17v-5h5 M6 6a8 8 0 0 1 13 3 M18 18A8 8 0 0 1 5 15',
  search:'M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0 M15 15l6 6',
  list:'M9 5h12 M9 12h12 M9 19h12 M3 5h.01 M3 12h.01 M3 19h.01',
  close:'m6 6 12 12 M6 18 18 6',
  more:'M5 12h.01 M12 12h.01 M19 12h.01',
  briefcase:'M3 7h18v14H3z M8 7V3h8v4 M3 12h18 M10 12v3h4v-3',
  folder:'M3 5h7l2 3h9v13H3Z',
  camera:'M3 7h12v12H3z m12 4 6-4v12l-6-4',
  plug:'M8 3v5 M16 3v5 M6 8h12v4a6 6 0 0 1-12 0Z M12 18v4',
  download:'M12 3v12 m-5-5 5 5 5-5 M4 16v5h16v-5',
  upload:'M12 16V4 m-5 5 5-5 5 5 M4 16v5h16v-5',
  check:'m5 12 4 4L19 6',
  eye:'M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12 M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
  external:'M14 3h7v7 M21 3l-9 9 M10 3H3v18h18v-7',
  shield:'m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6Z',
  document:'M5 3h9l5 5v13H5Z M14 3v6h5 M8 13h8 M8 17h6',
  box:'m12 3 9 5v9l-9 5-9-5V8Z M3 8l9 5 9-5 M12 13v9 M7 5.7l9 5',
  bot:'M5 8h14v12H5z M12 8V3 M10 3h4 M9 13h.01 M15 13h.01 M9 17h6 M2 11v6 M22 11v6',
  workflow:'M3 3h6v6H3z M15 15h6v6h-6z M15 3h6v6h-6z M9 6h6 M6 9v9h9',
  chart:'M4 3v18h17 M8 16v-5 M13 16V7 M18 16V4',
  sun:'M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0 M12 2v2 M12 20v2 M2 12h2 M20 12h2 M5 5l1.4 1.4 M17.6 17.6 19 19 M5 19l1.4-1.4 M17.6 6.4 19 5',
  moon:'M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5Z',
  system:'M3 4h18v12H3z M8 21h8 M12 16v5',
  lock:'M5 11h14v10H5z M8 11V7a4 4 0 0 1 8 0v4 M12 15v2',
  key:'M11 15a4 4 0 1 1-8 0 4 4 0 0 1 8 0 M10 12 20 3 M16 6.500l3 3',
  globe:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0 M3 12h18 M12 3c5 5 5 13 0 18-5-5-5-13 0-18',
  wifi:'M2 9a15 15 0 0 1 20 0 M5 12.5a10 10 0 0 1 14 0 M8.5 16a5 5 0 0 1 7 0 M12 19.5h.01',
  database:'M20 6c0 1.7-3.6 3-8 3S4 7.7 4 6s3.6-3 8-3 8 1.3 8 3 M4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6 M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3',
  disk:'M3 13h18v7H3z M3 13l3-9h12l3 9 M7 16.5h.01 M11 16.5h6',
  cloud:'M7 19a5 5 0 0 1-.5-10 6 6 0 0 1 11.5 1.5A4.3 4.3 0 0 1 17.5 19Z',
  terminal:'M3 4h18v16H3z M7 9l3 3-3 3 M13 15h4',
  code:'m8 7-5 5 5 5 M16 7l5 5-5 5 M14 4l-4 16',
  play:'M3 5h18v14H3z M10 9v6l5-3Z',
  music:'M9 18V5l11-2v13 M9 18a3 3 0 1 1-6 0 3 3 0 0 1 6 0 M20 16a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
  image:'M3 4h18v16H3z M10 9a1.5 1.5 0 1 1-3 0 1.5 1.5 0 0 1 3 0 M3 17l5-4 4 3 4-5 5 5',
  book:'M12 6C10 4.5 7 4 3 4v15c4 0 7 .5 9 2 2-1.5 5-2 9-2V4c-4 0-7 .5-9 2Z M12 6v15',
  mail:'M3 5h18v14H3z M3 7l9 6 9-6',
  chat:'M4 4h16v12h-9l-5 4v-4H4Z',
  phone:'M7 2h10v20H7z M11 18.5h2',
  printer:'M7 8V3h10v5 M7 17H3V8h18v9h-4 M7 14h10v7H7z',
  bulb:'M9 17h6 M10 21h4 M9 17c0-3-3-4-3-8a6 6 0 0 1 12 0c0 4-3 5-3 8',
  bolt:'M13 2 4 14h7l-1 8 9-12h-7Z',
  temp:'M10 13.5V5a2 2 0 0 1 4 0v8.5a4 4 0 1 1-4 0Z M12 9v8',
  car:'M3 17v-5l2-6h14l2 6v5Z M3 12h18 M6 17v3 M18 17v3 M7 14.5h.01 M17 14.5h.01',
  cart:'M2 3h3l3 12h10l3-8H6 M9 20h.01 M17 20h.01',
  calendar:'M3 5h18v16H3z M3 10h18 M8 3v4 M16 3v4',
  clock:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0 M12 7v5l3 2',
  user:'M16 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0 M4 21c0-4 3.5-6 8-6s8 2 8 6',
  bell:'M6 16v-6a6 6 0 0 1 12 0v6l2 2H4Z M10 21h4',
  heart:'M12 20 4 12a5 5 0 0 1 8-6 5 5 0 0 1 8 6Z',
  gamepad:'M7 7h10a5 5 0 0 1 5 5v2a3.5 3.5 0 0 1-6.5 2h-7A3.5 3.5 0 0 1 2 14v-2a5 5 0 0 1 5-5Z M8 10v4 M6 12h4 M15.5 11h.01 M17.5 13h.01',
  tool:'M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z',
};
// Symbols offered in the editor. A choice is saved in the emoji field as "icon:<name>" (16 characters at most).
const SYMBOLS = { globe:'Webseite', server:'Server', box:'Container', layers:'Anwendungen', database:'Datenbank', disk:'Festplatte', cloud:'Cloud', network:'Netzwerk', wifi:'WLAN', shield:'Schutz', lock:'Schloss', key:'Schlüssel', terminal:'Terminal', code:'Code', workflow:'Automatisierung', bot:'KI', chart:'Statistik', system:'Bildschirm', phone:'Handy', printer:'Drucker', document:'Dokument', folder:'Ordner', briefcase:'Geschäft', calendar:'Kalender', clock:'Uhr', mail:'E-Mail', chat:'Chat', bell:'Benachrichtigung', camera:'Kamera', image:'Bilder', play:'Video', music:'Musik', book:'Buch', gamepad:'Spiele', download:'Download', home:'Zuhause', plug:'Steckdose', bulb:'Licht', bolt:'Strom', sun:'Solar', temp:'Temperatur', car:'Auto', cart:'Einkauf', user:'Person', heart:'Herz', star:'Stern', tool:'Werkzeug', settings:'Zahnrad' };
const EMOJI_ICONS = {'🐳':'box','📄':'document','🤖':'bot','⚡':'workflow','📶':'network','🛡':'shield','🔀':'network','🖥':'server','💾':'server','🗄':'server','🔌':'plug','📹':'camera','📊':'chart','🌐':'globe','🔗':'globe','🏠':'home','💡':'plug','☁':'server','💬':'bot'};
let DEFAULT_LINKS = [];
let links = [];
let ignored = new Set();
let usage = {}; // URL -> {score,last}
// Last state confirmed by the server. Local storage only holds a copy for offline use.
let server = {epoch:null,version:-1,links:[],ignored:[],usage:{}};
let hadLocalData = false;
let joined = false; // True once this browser's own collection has reached the server.
let pushes = 0;
let pushQueue = Promise.resolve();
const launchView = new URLSearchParams(location.search).get('view');
let view = ['favorites','discover'].includes(launchView) ? launchView : 'dashboard';
let activeGroup = 'Alle';
let activeSubgroup = '';
let activeTag = '';
let layout = 'grid';
let showTags = false;
let discovery = {services:[], scanning:false, lastScan:null, network:'', interval:300};
let entries = []; // Reachable discoveries, one per device and application.
let backendAvailable = false;
let fallbackMode = false;
let pollTimer;
let toastTimer;
let hasPolled = false;
let renderSignature = '';
let reorderPending = false;
let login = {enabled:false,allowed:true,passkeys:[]};
let locked = false;
let lastActivity = Date.now();
let reportedActivity = lastActivity;
const dismissedNotices = new Set();
let dragged = null; // {item,isNew} while a tile is being dragged.
let renderWaiting = false;

function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox','0 0 24 24');
  svg.setAttribute('aria-hidden','true');
  svg.classList.add('icon');
  const path = document.createElementNS(svg.namespaceURI,'path');
  path.setAttribute('d', ICONS[name] || ICONS.folder);
  svg.append(path);
  return svg;
}
function el(tag, className='', text='') {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== '') node.textContent = text;
  return node;
}
function iconButton(name, label, action, className='') {
  const button = el('button', 'icon-button ' + className);
  button.type = 'button';
  button.setAttribute('aria-label', label);
  button.title = label;
  button.append(icon(name));
  button.onclick = action;
  return button;
}
function newId() { return globalThis.crypto?.randomUUID?.() || 'id-' + Date.now() + '-' + Math.random().toString(36).slice(2); }
function normalizeUrl(value) {
  let input = String(value || '').trim();
  if (!input) throw new Error(t('Bitte eine Adresse eingeben.'));
  if (!/^https?:\/\//i.test(input)) {
    // Host:port is an address, not a URL scheme.
    if (/^[a-z][a-z\d+.-]*:/i.test(input) && !/^[\w.-]+:\d+(?:[/?#]|$)/.test(input)) throw new Error(t('Nur HTTP- und HTTPS-Adressen sind erlaubt.'));
    const host = input.split(/[/:]/)[0];
    const local = /^(localhost|\d{1,3}(?:\.\d{1,3}){3})$/i.test(host) || !host.includes('.') || /\.(local|lan|lab|box)$/i.test(host);
    input = (local ? 'http://' : 'https://') + input;
  }
  let url;
  try { url = new URL(input); } catch { throw new Error(t('Bitte eine gültige Adresse mit IP oder Hostnamen eingeben.')); }
  if (!['http:','https:'].includes(url.protocol) || !url.hostname || url.username || url.password) throw new Error(t('Bitte eine HTTP- oder HTTPS-Adresse ohne Zugangsdaten verwenden.'));
  return url.href;
}
function originKey(value) { try { return new URL(value).origin; } catch { return ''; } }
function normalizeLink(item) {
  if (!item || typeof item !== 'object' || Array.isArray(item)) throw new Error(t('Ungültiger Diensteintrag.'));
  const name = String(item.name || '').trim().slice(0,80);
  if (!name) throw new Error(t('Jeder Dienst braucht einen Namen.'));
  const group = String(item.group || 'Sonstiges').trim().slice(0,40) || 'Sonstiges';
  return {id:String(item.id || newId()), name, url:normalizeUrl(item.url), group:LEGACY_GROUP[group] || group, subgroup:String(item.subgroup || '').trim().slice(0,60), emoji:String(item.emoji || '🔗').slice(0,16), description:String(item.description || '').slice(0,180), tags:(Array.isArray(item.tags) ? item.tags.join(', ') : String(item.tags || '')).slice(0,180), alias:item.alias ? normalizeUrl(item.alias) : '',output:Number.isInteger(item.output) && item.output >= 1 && item.output <= 8 ? item.output : 0,favorite:item.favorite === true};
}
function toast(message, error=false, actionText='', action=null) {
  clearTimeout(toastTimer);
  $('toastText').textContent = message;
  $('toast').className = 'toast' + (error ? ' error' : '');
  $('toastAction').hidden = !action; $('toastAction').textContent = actionText;
  $('toastAction').onclick = () => { $('toast').hidden = true; action?.(); };
  $('toast').hidden = false;
  toastTimer = setTimeout(() => { $('toast').hidden = true; },action ? 8000 : 4500);
}
function writeStorage(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); return true; }
  catch { toast(t('Speichern im Browser nicht möglich. Bitte die Sammlung als JSON sichern.'), true); return false; }
}
// Applies the change right away and sends only the difference, so devices never overwrite each other.
function save() { renderAll(); push(); return true; }
function difference() {
  const before = new Map(server.links.map(item => [item.id,JSON.stringify(item)]));
  const ids = new Set(links.map(item => item.id));
  const known = new Set(server.ignored);
  return {
    upsert:links.filter(item => before.get(item.id) !== JSON.stringify(item)),
    remove:server.links.filter(item => !ids.has(item.id)).map(item => item.id),
    ignore:[...ignored].filter(origin => !known.has(origin)),
    unignore:server.ignored.filter(origin => !ignored.has(origin))
  };
}
function push(extra={}) {
  pushes++;
  const result = pushQueue.then(async () => {
    const change = {...difference(),...extra};
    if (!Object.values(change).some(value => value === true || value?.length || (value && typeof value === 'object' && Object.keys(value).length))) return true;
    try { if (!joined && !extra.usage) throw new Error('Noch nicht verbunden.'); confirmState(await sendChange(change)); return true; }
    catch { return false; }
  }).then(ok => {
    if (--pushes) return ok;
    if (ok) adoptState();
    else { adoptState(true); toast(t('Nicht gespeichert: Der Server ist nicht erreichbar oder hat die Änderung abgelehnt.'),true); }
    return ok;
  });
  pushQueue = result.catch(() => {});
  return result;
}
function sendChange(change) { return requestJson('/api/collection',{method:'POST',headers:{'X-Homelab-Request':'1','Content-Type':'application/json'},body:JSON.stringify(change)}); }
function confirmState(data) {
  if (!data || !Array.isArray(data.links) || !Array.isArray(data.ignored)) throw new Error(t('Ungültige Sammlung.'));
  if (data.epoch === server.epoch && data.version < server.version) return; // An older answer arrived late.
  server = {...data,links:data.links.flatMap(item => { try { return [normalizeLink(item)]; } catch { return []; } }),usage:data.usage || {}};
}
function adoptState(force=false) {
  const changed = force || JSON.stringify(server.links) !== JSON.stringify(links) || JSON.stringify(server.ignored) !== JSON.stringify([...ignored]);
  usage = {...server.usage};
  if (changed) { links = server.links.map(item => ({...item})); ignored = new Set(server.ignored); }
  storeCopy();
  if (changed) renderAll();
}
// With a login the offline copy would stay readable on the device, so none is kept.
function storeCopy() {
  if (login.enabled) { if (joined) clearCopy(); return; }
  writeStorage(STORAGE_KEY,links); writeStorage(IGNORED_KEY,[...ignored]); writeStorage(USAGE_KEY,usage);
}
function clearCopy() {
  try { if (localStorage.getItem(SYNCED_KEY) === '1') [STORAGE_KEY,IGNORED_KEY,USAGE_KEY,'homelab-links-v3','homelab-links-v2','homelab-links-v1'].forEach(key => localStorage.removeItem(key)); } catch {}
}
async function syncCollection() {
  if (pushes) return;
  const data = await requestJson('/api/collection');
  if (pushes) return; // A change started meanwhile; its answer is newer.
  let synced = true;
  try { synced = localStorage.getItem(SYNCED_KEY) === '1'; } catch {}
  if (!synced || !data.initialized) { await joinCollection(data); return; }
  confirmState(data); joined = true; adoptState();
}
// First contact: bring this browser's collection along without losing anyone's work.
async function joinCollection(data) {
  const mine = links, mineIgnored = [...ignored], mineUsage = usage;
  const content = item => JSON.stringify({...normalizeLink(item),id:'',favorite:false});
  const defaults = new Set(DEFAULT_LINKS.map(content));
  try { if (hadLocalData && localStorage.getItem('homelab-backup-vor-server') === null) localStorage.setItem('homelab-backup-vor-server',JSON.stringify(mine)); } catch {}
  confirmState(data);
  const merged = server.links.map(item => ({...item}));
  if (!data.initialized || hadLocalData) for (const item of mine) {
    const same = merged.findIndex(other => other.url === item.url);
    const untouched = defaults.has(content(item));
    if (same < 0) {
      // A default that is missing on the server was removed there on purpose.
      if (!data.initialized || !untouched || item.favorite) merged.push({...item,id:merged.some(other => other.id === item.id) ? newId() : item.id});
    } else {
      const favorite = merged[same].favorite || item.favorite;
      merged[same] = !untouched && defaults.has(content(merged[same])) ? {...item,id:merged[same].id,favorite} : {...merged[same],favorite};
    }
  }
  links = merged; ignored = new Set([...server.ignored,...mineIgnored]);
  if (await push({usage:mineUsage})) { joined = true; try { localStorage.setItem(SYNCED_KEY,'1'); } catch {} storeCopy(); }
  else { server = {epoch:null,version:-1,links:mine.map(item => ({...item})),ignored:mineIgnored,usage:mineUsage}; links = mine; ignored = new Set(mineIgnored); usage = mineUsage; writeStorage(STORAGE_KEY,links); writeStorage(IGNORED_KEY,mineIgnored); writeStorage(USAGE_KEY,usage); renderAll(); }
}
function load() {
  let found = false;
  for (const key of [STORAGE_KEY,'homelab-links-v3','homelab-links-v2','homelab-links-v1']) {
    try {
      const raw = localStorage.getItem(key);
      if (raw === null) continue;
      const parsed = JSON.parse(raw);
      if (!Array.isArray(parsed)) continue;
      const valid = parsed.map(item => {
        const source = DEFAULT_LINKS.find(link => originKey(link.url) === originKey(item.url) && link.group === item.group);
        return normalizeLink({...item,subgroup:item.subgroup === undefined ? source?.subgroup || '' : item.subgroup});
      });
      const ids = new Set();
      links = valid.map(item => { if (ids.has(item.id)) item.id = newId(); ids.add(item.id); return item; });
      found = true;
      if (key !== STORAGE_KEY) writeStorage(STORAGE_KEY, links);
      break;
    } catch { /* Leave invalid old data intact and try an older backup. */ }
  }
  hadLocalData = found;
  if (!found) {
    links = DEFAULT_LINKS.map(normalizeLink);
  }
  try { const data = JSON.parse(localStorage.getItem(IGNORED_KEY) || '[]'); if (Array.isArray(data)) ignored = new Set(data.filter(x => typeof x === 'string')); } catch {}
  readUsage();
  server.links = links.map(item => ({...item})); server.ignored = [...ignored]; server.usage = {...usage};
  try { layout = localStorage.getItem('homelab-layout') === 'list' ? 'list' : 'grid'; } catch {}
}
function groupOrder(a,b) { const i = GROUPS.indexOf(a), j = GROUPS.indexOf(b); return (i < 0 ? 99 : i) - (j < 0 ? 99 : j) || a.localeCompare(b,'de'); }
function groupsFor(items) { return [...new Set(items.map(item => item.group))].sort(groupOrder); }
// The built-in groups are stored under their German names, so every device shares one collection.
function groupLabel(group) { return GROUPS.includes(group) ? t(group) : group; }
// Back from what the editor shows. An unchanged group stays, even if another one looks the same.
function groupValue(text, current='') {
  const label = text.trim();
  if (current && label === groupLabel(current)) return current;
  return links.some(item => item.group === label) ? label : GROUPS.find(group => t(group) === label) || label;
}
function groupIcon(group) { return ({'Anwendungen':'layers','Geschäftlich':'briefcase','Privat':'home','Netzwerk':'network','Infra':'server','Smart Home':'plug','Kameras':'camera'})[group] || 'folder'; }
function matchesSearch(item, query=$('search').value) {
  const words = query.toLocaleLowerCase('de').trim().split(/\s+/).filter(Boolean);
  const haystack = [item.name,item.url,item.alias,item.group,groupLabel(item.group),item.subgroup,item.description,item.tags,item.hostname,item.kind].join(' ').toLocaleLowerCase('de');
  return words.every(word => haystack.includes(word));
}
function tagsFor(item) {
  const value = String(item.tags || '').trim();
  const parts = /[,;]/.test(value) ? value.split(/[,;]+/) : value.split(/\s+/);
  const seen = new Set();
  return parts.map(tag => tag.trim().replace(/^#+/,'')).filter(tag => {
    const key = tag.toLocaleLowerCase('de');
    if (!tag || seen.has(key)) return false;
    seen.add(key); return true;
  });
}
// A single tag with spaces needs the comma, otherwise it would be read as several.
function joinTags(tags) { return tags.length === 1 && /\s/.test(tags[0]) ? tags[0] + ',' : tags.join(', '); }
function allTags(items) {
  const tags = new Map();
  for (const tag of items.flatMap(tagsFor)) { const key = tag.toLocaleLowerCase('de'); if (!tags.has(key)) tags.set(key,tag); }
  return [...tags.values()].sort((a,b) => a.localeCompare(b,'de'));
}
function matchesStructure(item) {
  return (activeGroup === 'Alle' || item.group === activeGroup) && (!activeSubgroup || item.subgroup === activeSubgroup);
}
function matchesFilters(item) {
  return matchesStructure(item) && (!activeTag || tagsFor(item).some(tag => tag.toLocaleLowerCase('de') === activeTag.toLocaleLowerCase('de'))) && matchesSearch(item);
}
function toggleTag(tag) {
  activeTag = activeTag.toLocaleLowerCase('de') === tag.toLocaleLowerCase('de') ? '' : tag;
  renderAll();
}
function buildTags(item) {
  const row = el('div','card-tag-list');
  for (const tag of tagsFor(item)) {
    const selected = tag.toLocaleLowerCase('de') === activeTag.toLocaleLowerCase('de');
    const button = el('button','tag-chip' + (selected ? ' active' : ''),'#' + tag);
    button.type = 'button'; button.title = t('Nach Tag „{tag}“ filtern',{tag});
    button.setAttribute('aria-label',t('Nach Tag {tag} filtern',{tag}));
    button.setAttribute('aria-pressed',String(selected));
    button.onclick = () => toggleTag(tag); row.append(button);
  }
  return row;
}
// Known emojis become line icons. A leading "=" marks an emoji the user picked, which stays as it is.
function emojiIcon(emoji) { return EMOJI_ICONS[emoji.replace(/\uFE0F/g,'')]; }
function symbolIcon(value) { return value.startsWith('icon:') ? (Object.hasOwn(SYMBOLS,value.slice(5)) ? value.slice(5) : 'globe') : emojiIcon(value); }
function symbolEmoji(value) { return symbolIcon(value) ? '' : value.replace(/^=/,''); }
function serviceSymbol(item) {
  const span = el('span','service-icon ' + tone(item));
  const name = symbolIcon(item.emoji);
  if (name) span.append(icon(name)); else span.textContent = symbolEmoji(item.emoji);
  return span;
}
function buildAddress(value) {
  const address = el('div','card-address');
  const url = new URL(value);
  address.append(el('span','address-host',url.hostname));
  if (url.port) address.append(el('span','address-port',':' + url.port));
  if (url.pathname !== '/') address.append(el('span','address-path',url.pathname));
  return address;
}
function isUseful(item) { return !item.httpStatus || item.httpStatus < 400 || [401,403].includes(item.httpStatus); }
function existingOrigins() { return new Set(links.map(item => originKey(item.url))); }
function originsOf(item) { return item.origins || [originKey(item.url)]; }
function isSaved(item, saved=existingOrigins()) { return originsOf(item).some(origin => saved.has(origin)); }
function isIgnored(item) { return originsOf(item).some(origin => ignored.has(origin)); }
function pendingServices() { const saved = existingOrigins(); return entries.filter(item => isUseful(item) && !isSaved(item,saved) && !isIgnored(item)); }
// One device answering with the same page on several ports is one suggestion, not two.
function mergeEndpoints(services) {
  const online = services.filter(item => item.online !== false);
  const merged = [];
  for (const item of online) {
    if (item.port !== 80 && item.port !== 443) { merged.push(item); continue; }
    const twin = online.find(other => other.ip === item.ip && other.port === (item.port === 80 ? 443 : 80));
    const redirect = service => service.httpStatus >= 300 && service.httpStatus < 400;
    const same = twin && (item.title === twin.title || redirect(item) || redirect(twin));
    if (!same) { merged.push(item); continue; }
    if (item.port === 443) continue; // Handled together with port 80.
    const main = item.httpStatus === 200 || !isUseful(twin) ? item : twin;
    merged.push({...main,origins:[originKey(item.url),originKey(twin.url)]});
  }
  // A further port repeating the page of port 80 or 443 belongs to that entry. Two further ports stay
  // separate, as they may be two instances of one application. Generic titles have no description.
  const standard = merged.filter(item => (item.port === 80 || item.port === 443) && isUseful(item)).map(item => ({...item,origins:originsOf(item)}));
  const entryFor = item => standard.find(main => main.ip === item.ip && item.title && item.description && ['title','name','description'].every(key => main[key] === item[key]));
  return merged.flatMap(item => {
    const main = entryFor(item);
    if (!main) return [item];
    if (main.port === item.port) return [main];
    main.origins.push(originKey(item.url));
    return [];
  });
}
function shortAddress(url) { try { const parsed = new URL(url); return parsed.host + (parsed.pathname === '/' ? '' : parsed.pathname); } catch { return url; } }
// Inside the scanned network the leading blocks are always the same: 192.168.1.39:8000 becomes .39:8000.
function tileAddress(url) {
  const address = shortAddress(url);
  try {
    const host = new URL(url).hostname;
    if (!discovery.network || !ipv4InNetwork(host,discovery.network)) return address;
    const fixed = Math.min(3,Math.floor(Number(discovery.network.split('/')[1]) / 8));
    return fixed ? '.' + address.split('.').slice(fixed).join('.') : address;
  } catch { return address; }
}
function tone(item) {
  const name = item.name.toLowerCase();
  if (/paperless|paper|dokument/.test(name)) return 'tone-amber';
  if (/portainer|docker|proxmox|pbs/.test(name)) return 'tone-blue';
  if (/n8n|open webui|(^|[^a-zäöüß])(ai|ki)([^a-zäöüß]|$)/.test(name)) return 'tone-violet';
  if (item.group === 'Kameras' || /cam|frigate/.test(name)) return 'tone-rose';
  return 'tone-green';
}
function statusFor(item) {
  if (!backendAvailable || !discovery.lastScan) return {type:'',text:fallbackMode ? t('Scan-Datei') : t('Nicht geprüft'),quiet:true};
  const service = lastKnown(item);
  if (!service) {
    const url = new URL(item.url);
    const port = Number(url.port || (url.protocol === 'https:' ? 443 : 80));
    const scanned = discovery.ports?.includes(port) && ipv4InNetwork(url.hostname, discovery.network);
    return {type:scanned ? 'offline' : '',text:scanned ? t('Nicht gefunden') : t('Nicht geprüft')};
  }
  if (!service.online) return {type:'offline',text:t('Nicht erreichbar')};
  if (service.httpStatus >= 400) return {type:'error',text:'HTTP ' + service.httpStatus};
  const age = Date.now() - new Date(discovery.lastScan).getTime();
  return age > discovery.interval * 2000 ? {type:'',text:t('Zuletzt erreichbar')} : {type:'online',text:t('Erreichbar')};
}
function ipv4InNetwork(host, cidr) {
  const parts = host.split('.');
  if (parts.length !== 4 || parts.some(p => !/^\d+$/.test(p) || Number(p)>255)) return false;
  const [base,prefix] = cidr.split('/');
  const toInt = ip => ip.split('.').reduce((value,p) => (value*256 + Number(p)) >>> 0,0);
  const mask = (0xffffffff << (32-Number(prefix))) >>> 0;
  return (toInt(host) & mask) === (toInt(base) & mask);
}
function statusElement(item) {
  const info = statusFor(item);
  const node = el('span','status ' + info.type + (info.quiet ? ' quiet' : ''));
  node.append(el('span','status-dot'),el('span','status-text',info.text));
  const days = uptimeOf(item);
  node.title = info.text + (days ? ' · ' + days.text : '') + ' · ' + (discovery.lastScan ? t('Letzte Prüfung: {time}',{time:new Date(discovery.lastScan).toLocaleString(LOCALE)}) : t('Noch kein bestätigter Netzwerkscan'));
  return node;
}
let knownServices = {services:null,byOrigin:new Map()};
function lastKnown(item) {
  if (knownServices.services !== discovery.services) knownServices = {services:discovery.services,byOrigin:new Map(discovery.services.map(service => [originKey(service.url),service]).reverse())};
  return knownServices.byOrigin.get(originKey(item.url));
}
function uptimeOf(item) {
  const days = Object.entries(lastKnown(item)?.days || {});
  const total = days.reduce((sum,[,day]) => sum + day[1],0);
  if (total < 3) return null;
  const percent = days.reduce((sum,[,day]) => sum + day[0],0) / total * 100;
  const shown = percent === 100 ? '100' : Math.min(99.9,percent).toLocaleString(LOCALE,{minimumFractionDigits:1,maximumFractionDigits:1});
  return {days,text:days.length === 1 ? t('{percent} % erreichbar in 1 Tag',{percent:shown}) : t('{percent} % erreichbar in {days} Tagen',{percent:shown,days:days.length})};
}
// A saved service that is gone while the same application answers at another address.
function movedTo(item) {
  if (!['offline','error'].includes(statusFor(item).type) || [401,403].includes(lastKnown(item)?.httpStatus)) return null;
  const known = lastKnown(item);
  const same = value => String(value || '').toLocaleLowerCase('de').trim();
  const saved = existingOrigins();
  const found = entries.filter(service => isUseful(service) && !isSaved(service,saved) && !isIgnored(service)
    && (same(service.name) === same(item.name) || (known?.title && same(service.title) === same(known.title))
      || (known?.hostname && service.ip !== known.ip && service.port === known.port && same(service.hostname) === same(known.hostname))));
  return found.length === 1 ? found[0] : null; // Several candidates would be guesswork.
}
function notice(key, message, actionText, action) {
  const row = el('div','notice'); row.append(el('span','',message));
  if (action) { const button = el('button','',actionText); button.type = 'button'; button.onclick = action; row.append(button); }
  const close = iconButton('close',t('Hinweis schließen'),() => { dismissedNotices.add(key); renderNotices(); });
  row.append(close); return row;
}
function renderNotices() {
  const rows = [], devices = new Set();
  const news = view === 'dashboard' ? unseenLog() : [];
  if (news.length) rows.push(newsNotice(news));
  if (backendAvailable && view !== 'discover') for (const item of links) {
    const target = movedTo(item);
    const movedKey = 'moved ' + item.id + ' ' + target?.url;
    if (target && !dismissedNotices.has(movedKey)) {
      rows.push(notice(movedKey,t('{name} antwortet nicht mehr unter {from}. Gefunden unter {to}.',{name:item.name,from:shortAddress(item.url),to:shortAddress(target.url)}),t('Link anpassen'),() => {
        const before = item.url, id = item.id;
        const change = url => { const entry = links.find(link => link.id === id); if (entry) { entry.url = normalizeUrl(url); save(); if (entry.alias && intranetDomain) setIntranetName(id,intranetName(entry)).catch(error => toast(t('Name im Intranet nicht angepasst: {error}',{error:error.message}),true)); } };
        change(target.url); toast(t('{name} zeigt jetzt auf {address}.',{name:item.name,address:shortAddress(target.url)}),false,t('Rückgängig'),() => change(before));
      }));
      continue;
    }
    const known = lastKnown(item);
    if (!item.favorite || !known || known.online || devices.has(known.ip)) continue;
    // One cause instead of many outages: a silent device is reported once for all its services.
    const silent = discovery.services.every(service => service.ip !== known.ip || !service.online);
    const affected = silent ? links.filter(link => lastKnown(link)?.ip === known.ip).length : 1;
    if (affected > 1) devices.add(known.ip);
    const key = 'down ' + (affected > 1 ? known.ip : item.id) + ' ' + known.lastSeen;
    const time = new Date(known.lastSeen).toLocaleString(LOCALE,SHORT_TIME);
    const text = affected > 1 ? t('{device} antwortet nicht, {count} Dienste betroffen, zuletzt gesehen {time}.',{device:deviceLabel(known.ip,known.hostname),count:affected,time}) : t('{name} ist nicht erreichbar, zuletzt gesehen {time}.',{name:item.name,time});
    if (!dismissedNotices.has(key)) rows.push(notice(key,text));
  }
  $('notices').replaceChildren(...rows); $('notices').hidden = !rows.length;
}
// ---- Network logbook: what changed between two scans, told in sentences.
const LOG_TYPES = {new:'neu',gone:'ausgefallen',back:'wieder da',moved:'umgezogen',renamed:'umbenannt'};
const SHORT_TIME = {day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'};
const VISIT_GAP = 30 * 60 * 1000; // Shorter absences, such as opening a service, belong to the same visit.
let logEntries = [];
let logStamp = null;
let visit = {since:Date.now(),left:Date.now()};
function startVisit() {
  try { const saved = JSON.parse(localStorage.getItem(VISIT_KEY)); if (Number.isFinite(saved?.since) && Number.isFinite(saved?.left)) visit = {since:Date.now() - saved.left > VISIT_GAP ? saved.left : saved.since}; } catch {}
  keepVisit();
}
function keepVisit() { visit.left = Date.now(); try { localStorage.setItem(VISIT_KEY,JSON.stringify(visit)); } catch {} }
function markLogSeen() { visit.since = Date.now(); keepVisit(); renderNotices(); }
function unseenLog() { return logEntries.filter(entry => Date.parse(entry.at) > visit.since); }
async function loadLog(stamp) {
  const data = await requestJson('/api/log');
  if (Array.isArray(data)) { logEntries = data.filter(entry => entry && Object.hasOwn(LOG_TYPES,entry.type)); logStamp = stamp; }
}
function deviceLabel(ip, host) { const name = String(host || '').split('.')[0]; return name ? name + ' (' + tileAddress('http://' + ip) + ')' : ip; }
function listNames(names, total=names.length) {
  const shown = names.slice(0,total > 4 ? 3 : 4), rest = total - shown.length;
  if (rest > 0) return t('{names} und {rest} weitere',{names:shown.join(', '),rest});
  return shown.length > 1 ? t('{names} und {last}',{names:shown.slice(0,-1).join(', '),last:shown.at(-1)}) : shown.join('');
}
function logSentence(entry) {
  const {count} = entry;
  if (entry.devices) {
    const names = listNames(entry.devices,count);
    return entry.type === 'gone' ? t('{count} Geräte sind gleichzeitig ausgefallen, vermutlich hat das eine gemeinsame Ursache: {names}.',{count,names}) : t('{count} Geräte sind wieder da: {names}.',{count,names});
  }
  const names = (entry.services || []).map(service => links.find(link => originKey(link.url) === originKey(service.url))?.name || suggestedName(service.name));
  const services = listNames(names,count), device = deviceLabel(entry.ip,entry.host), many = count > 1;
  const single = !many && entry.whole; // One device with one service is known by the service's name.
  if (entry.type === 'new') {
    if (single) return t('Neu im Netz: {services} unter {address}.',{services,address:tileAddress(entry.services[0].url)});
    return entry.whole ? t('Neu im Netz: {device} mit {services}.',{device,services}) : t('Neu auf {device}: {services}.',{device,services});
  }
  if (entry.type === 'renamed') return t('{address} heißt jetzt „{to}“ statt „{from}“.',{address:tileAddress('http://' + entry.ip),to:entry.to,from:entry.from});
  if (entry.type === 'moved') {
    const values = {services,from:tileAddress(entry.from),to:tileAddress(entry.to)};
    if (entry.guess) return many ? t('{services} sind vermutlich umgezogen, von {from} nach {to}.',values) : t('{services} ist vermutlich umgezogen, von {from} nach {to}.',values);
    return many ? t('{services} sind umgezogen, von {from} nach {to}.',values) : t('{services} ist umgezogen, von {from} nach {to}.',values);
  }
  const subject = single ? services : entry.whole ? device : t('{services} auf {device}',{services,device});
  const plural = many && !entry.whole;
  if (entry.type === 'back') return plural ? t('{subject} sind wieder da.',{subject}) : t('{subject} ist wieder da.',{subject});
  if (many && entry.whole) return t('{subject} antwortet nicht mehr, {count} Dienste betroffen: {services}.',{subject,count,services});
  return plural ? t('{subject} antworten nicht mehr.',{subject}) : t('{subject} antwortet nicht mehr.',{subject});
}
function duration(ms) {
  const minutes = Math.max(1,Math.round(ms / 60000));
  return minutes < 60 ? t('{count} Min.',{count:minutes}) : minutes < 2880 ? t('{count} Std.',{count:Math.round(minutes / 60)}) : t('{count} Tage',{count:Math.round(minutes / 1440)});
}
function newsNotice(news) {
  const counts = Object.entries(LOG_TYPES).map(([type,label]) => [news.filter(entry => entry.type === type).length,label]).filter(([count]) => count);
  const row = notice('',news.length === 1 ? logSentence(news[0]) : t('Seit deinem letzten Besuch: {changes}.',{changes:counts.map(([count,label]) => count + ' ' + t(label)).join(', ')}),t('Logbuch'),openLog);
  row.classList.add('news'); row.lastChild.onclick = markLogSeen;
  return row;
}
function openLog() {
  const list = $('logList'); list.replaceChildren();
  let day = '', items;
  for (const entry of [...logEntries].reverse()) {
    const when = new Date(entry.at), label = when.toLocaleDateString(LOCALE,{weekday:'long',day:'numeric',month:'long'});
    if (label !== day) { day = label; items = el('ul','log-day'); list.append(el('h3','',label),items); }
    const row = el('li',entry.type + (when > visit.since ? ' unseen' : '')), text = el('span','',logSentence(entry));
    if (entry.type === 'gone' && entry.since) text.append(el('small','',t('Letzte Antwort {time}',{time:new Date(entry.since).toLocaleString(LOCALE,SHORT_TIME)})));
    if (entry.type === 'back' && entry.since) text.append(el('small','',t('Pause: rund {duration}',{duration:duration(when - new Date(entry.since))})));
    const time = el('time','',when.toLocaleTimeString(LOCALE,{hour:'2-digit',minute:'2-digit'})); time.dateTime = entry.at;
    row.append(time,text); items.append(row);
  }
  if (!list.children.length) list.append(el('p','',t('Noch keine Änderungen. Sobald etwas neu ist, ausfällt oder umzieht, steht es hier.')));
  $('logDialog').showModal(); $('logDialog').scrollTop = 0;
}

// ---- Switching from the search line: "flur aus" or "hall off". The server only reaches released devices.
function switchTargets() {
  const [,query,word] = /^(.+?)\s+(an|ein|aus|on|off)$/i.exec($('search').value.trim()) || [];
  if (!query || !login.enabled || !backendAvailable) return [];
  const text = $('search').value.toLocaleLowerCase('de').trim();
  if (links.some(item => item.name.toLocaleLowerCase('de').includes(text))) return []; // A service of that name wins.
  return links.filter(item => item.output && matchesSearch(item,query)).sort((a,b) => searchRank(a,query) - searchRank(b,query) || a.name.localeCompare(b.name,'de')).slice(0,4).map(item => ({item,on:!['aus','off'].includes(word.toLowerCase())}));
}
function buildCommand({item,on}, index) {
  const button = el('button','command'); button.type = 'button';
  button.append(icon('bolt'),el('span','',on ? t('{name} einschalten',{name:item.name}) : t('{name} ausschalten',{name:item.name})));
  if (!index) button.append(el('kbd','','Enter'));
  button.onclick = () => { $('search').value = ''; renderContent(); $('search').focus({preventScroll:true}); runSwitch(item,on); };
  return button;
}
async function runSwitch(item, on, undo=false) {
  const {name} = item;
  toast(on ? t('{name} wird eingeschaltet …',{name}) : t('{name} wird ausgeschaltet …',{name}));
  try {
    await pushQueue;
    const {before} = await requestJson('/api/switch',{method:'POST',timeout:12000,explain:true,headers:{'X-Homelab-Request':'1','Content-Type':'application/json'},body:JSON.stringify({id:item.id,on})});
    if (before === on) toast(on ? t('{name} war schon an.',{name}) : t('{name} war schon aus.',{name}));
    else if (undo) toast(on ? t('{name} ist wieder an.',{name}) : t('{name} ist wieder aus.',{name}));
    else toast(on ? t('{name} ist an.',{name}) : t('{name} ist aus.',{name}),false,t('Rückgängig'),() => runSwitch(item,!on,true));
  } catch (error) { toast(name + ': ' + (error.name === 'AbortError' ? t('Keine Antwort, der Zustand ist unklar.') : error.message),true); }
}
function usageScore(item) {
  const entry = usage[item.url];
  return entry ? entry.score * 2 ** (-Math.max(0,Date.now() - entry.last) / USAGE_HALF_LIFE) : 0;
}
function readUsage() {
  usage = {};
  try {
    const data = JSON.parse(localStorage.getItem(USAGE_KEY) || '{}');
    for (const [url,entry] of Object.entries(data || {})) if (Number.isFinite(entry?.score) && Number.isFinite(entry?.last)) usage[url] = {score:entry.score,last:entry.last};
  } catch {}
}
function countOpen(item) {
  usage[item.url] = {score:usageScore(item) + 1,last:Date.now()};
  reorderPending = true; // Reorder on return, not under the pointer.
  // keepalive lets the request finish if the page is left. A lost click is harmless.
  fetch('/api/collection',{method:'POST',keepalive:true,headers:{'X-Homelab-Request':'1','Content-Type':'application/json'},body:JSON.stringify({open:item.url})}).catch(() => {});
}
// Stars stay first; the remaining places go to the most used services.
function quickAccess(items) {
  const byUsage = (a,b) => usageScore(b) - usageScore(a);
  const starred = items.filter(item => item.favorite).sort(byUsage);
  const used = items.filter(item => !item.favorite && usageScore(item) > .05).sort(byUsage);
  return [...starred,...used.slice(0,Math.max(0,QUICK_LIMIT - starred.length))];
}
function openLink(item, className, isNew=false) {
  const anchor = el('a',className);
  anchor.href = item.alias || item.url; anchor.target = '_blank'; anchor.rel = 'noopener noreferrer';
  anchor.addEventListener('click',() => countOpen(item));
  anchor.addEventListener('auxclick',event => { if (event.button === 1) countOpen(item); });
  anchor.addEventListener('dragstart',event => startDrag(event,item,isNew));
  anchor.title = [item.name,item.alias,item.url,item.hostname,item.description !== item.name && item.description,tagsFor(item).map(tag => '#' + tag).join(' ')].filter(Boolean).join('\n');
  return anchor;
}
function favoriteButton(item) {
  const button = iconButton('star',item.favorite ? t('{name} aus Favoriten entfernen',{name:item.name}) : t('{name} als Favorit merken',{name:item.name}),() => { item.favorite = !item.favorite; save(); },'favorite-button' + (item.favorite ? ' is-favorite' : ''));
  button.setAttribute('aria-pressed',String(item.favorite));
  return button;
}
// Compact quick link. The whole tile opens the application.
function buildTile(item, isNew=false) {
  const tile = el('article','tile' + (isNew ? ' is-new' : ''));
  const anchor = openLink(item,'tile-link',isNew);
  const status = statusElement(item);
  anchor.title += '\n' + status.querySelector('.status-text').textContent; // Mini tiles show the status only as a dot.
  const text = el('span','tile-text');
  const address = el('span','tile-address'); address.append(status,el('span','tile-host',tileAddress(item.alias || item.url)));
  text.append(el('span','tile-name',item.name),address);
  anchor.append(serviceSymbol(item),text);
  const actions = el('div','tile-actions');
  if (isNew) actions.append(hideButton(item),iconButton('plus',t('{name} hinzufügen',{name:item.name}),() => addServices([item]),'add-button'));
  else actions.append(favoriteButton(item),iconButton('more',t('{name} bearbeiten',{name:item.name}),() => openEditor(item)));
  tile.append(anchor,actions);
  return tile;
}
function hideButton(item) {
  const hidden = isIgnored(item);
  return iconButton(hidden ? 'eye' : 'close',hidden ? t('{name} wieder anzeigen',{name:item.name}) : t('{name} ausblenden',{name:item.name}),() => {
    const origins = originsOf(item);
    const toggle = hide => { origins.forEach(origin => hide ? ignored.add(origin) : ignored.delete(origin)); save(); };
    toggle(!hidden);
    if (!hidden) toast(t('{name} ausgeblendet.',{name:item.name}),false,t('Rückgängig'),() => toggle(false));
  });
}
function buildCard(item) {
  const card = el('article','service-card');
  const anchor = openLink(item,'service-link');
  const top = el('div','card-top');
  const title = el('div','card-titles');
  title.append(el('h3','card-name',item.name),el('span','card-type',[groupLabel(item.group),item.subgroup].filter(Boolean).join(' / ')));
  top.append(serviceSymbol(item),title);
  anchor.append(top);
  if (item.description) anchor.append(el('p','card-description',item.description));
  anchor.append(buildAddress(item.alias || item.url));
  const bottom = el('div','card-bottom');
  bottom.append(statusElement(item));
  anchor.append(bottom);
  const actions = el('div','card-actions');
  actions.append(favoriteButton(item),iconButton('more',t('{name} bearbeiten',{name:item.name}),() => openEditor(item)));
  card.append(anchor,actions);
  if (tagsFor(item).length) card.append(buildTags(item));
  return card;
}
// Dragging a tile onto a tag or group files the service there. New discoveries are saved on the way.
function dropTarget(node, kind, value='') { node.dataset.drop = kind; node.dataset.value = value; return node; }
function startDrag(event, item, isNew) {
  const tile = event.currentTarget.parentElement;
  const rect = tile.getBoundingClientRect();
  event.dataTransfer.effectAllowed = 'all';
  event.dataTransfer.setDragImage(tile,event.clientX - rect.left,event.clientY - rect.top);
  dragged = {item,isNew};
  const top = event.clientY > innerHeight / 2; // Never opens under the pointer.
  // Changing the page during dragstart would cancel the drag in some browsers.
  setTimeout(() => { if (dragged?.item === item) { tile.classList.add('is-dragged'); showDropPanel(item,top); } });
}
function showDropPanel(item, top) {
  const row = (label, targets) => { const node = el('div','drop-row'); node.append(el('span','drop-label',label),...targets); return node; };
  const own = tagsFor(item).map(tag => tag.toLocaleLowerCase('de'));
  const tags = allTags(links).map(tag => dropTarget(el('span','drop-target' + (own.includes(tag.toLocaleLowerCase('de')) ? ' is-set' : ''),'#' + tag),'tag',tag));
  const create = dropTarget(el('span','drop-target drop-new'),'new-tag'); create.append(icon('plus'),t('Neuer Tag'));
  const groups = groupsFor(links).filter(group => dragged.isNew || group !== item.group).map(group => { const node = dropTarget(el('span','drop-target'),'group',group); node.append(icon(groupIcon(group)),groupLabel(group)); return node; });
  $('dropPanel').replaceChildren(el('p','drop-title',t('„{name}“ hier ablegen',{name:item.name})),row(t('Tag'),[create,...tags]));
  if (groups.length) $('dropPanel').append(row(t('Gruppe'),groups));
  $('dropPanel').classList.toggle('at-top',top);
  $('dropPanel').hidden = false; $('toast').hidden = true;
  document.body.classList.add('is-dragging');
}
function markDropTarget(target) {
  document.querySelectorAll('.drop-over').forEach(node => { if (node !== target) node.classList.remove('drop-over'); });
  target?.classList.add('drop-over');
}
function endDrag() {
  if (!dragged) return;
  dragged = null; markDropTarget(null);
  $('dropPanel').hidden = true; document.body.classList.remove('is-dragging');
  document.querySelectorAll('.is-dragged').forEach(node => node.classList.remove('is-dragged'));
  if (renderWaiting) { renderWaiting = false; renderAll(); }
}
function fileService(item, isNew, change) {
  let link = links.find(entry => entry.id === item.id) || (isNew && links.find(entry => originsOf(item).includes(originKey(entry.url))));
  if (!link && !isNew) { toast(t('{name} ist nicht mehr in deiner Sammlung.',{name:item.name}),true); return; }
  const added = !link;
  if (added) link = normalizeLink({...item,id:newId(),favorite:false});
  const before = {tags:link.tags,group:link.group};
  const {name} = link;
  let message = '';
  if (change.group) {
    const group = groupLabel(change.group);
    if (!added && link.group === change.group) { toast(t('{name} ist schon unter „{group}“.',{name,group})); return; }
    link.group = change.group; message = t('{name} ist jetzt unter „{group}“.',{name,group});
  } else {
    const own = tagsFor(link);
    const known = new Set(own.map(tag => tag.toLocaleLowerCase('de')));
    const fresh = change.tags.filter(tag => !known.has(tag.toLocaleLowerCase('de')));
    const shown = (fresh.length ? fresh : change.tags).map(tag => '#' + tag).join(', ');
    if (!added && !fresh.length) { toast(t('{name} hat {tags} schon.',{name,tags:shown})); return; }
    const tags = joinTags([...own,...fresh]);
    if (tags.length > 180) { toast(t('Zu viele Tags: Zusammen sind höchstens 180 Zeichen möglich.'),true); return; }
    link.tags = tags; message = added ? t('{name} gespeichert mit {tags}.',{name,tags:shown}) : t('{name} hat jetzt {tags}.',{name,tags:shown});
  }
  if (added) links.push(link);
  save();
  const id = link.id;
  toast(message,false,t('Rückgängig'),() => {
    if (added) links = links.filter(entry => entry.id !== id);
    else { const current = links.find(entry => entry.id === id); if (current) { if (change.group) current.group = before.group; else current.tags = before.tags; } }
    save();
  });
}
let tagTarget = null;
function askNewTag(item, isNew) {
  tagTarget = {item,isNew};
  $('tagTitle').textContent = t('Tag für „{name}“',{name:item.name});
  $('tagForm').reset(); $('tagError').hidden = true;
  $('tagDialog').showModal(); $('tagName').focus();
}
function emptyState(title, message, iconName, actionText, action) {
  const node = el('div','empty-state');
  const symbol = el('div','empty-icon'); symbol.append(icon(iconName));
  node.append(symbol,el('h3','',title),el('p','',message));
  if (action) { const button = el('button','button secondary',actionText); button.onclick = action; node.append(button); }
  return node;
}
function switchView(next, group='Alle', subgroup='') {
  view = next; activeGroup = group; activeSubgroup = subgroup; activeTag = ''; $('search').value = ''; renderAll();
}
function renderNavigation() {
  document.querySelectorAll('[data-view]').forEach(button => {
    const active = button.dataset.view === view && activeGroup === 'Alle';
    button.classList.toggle('active',active);
    button.classList.toggle('in-view',button.dataset.view === view);
    if (active) button.setAttribute('aria-current','page'); else button.removeAttribute('aria-current');
  });
  const groups = groupsFor(links);
  $('groupNav').replaceChildren();
  for (const group of groups) {
    const button = el('button','nav-item group-nav-button' + (group === activeGroup && !activeSubgroup && view !== 'discover' ? ' active' : ''));
    button.append(icon(groupIcon(group)),el('span','',groupLabel(group)),el('span','count',String(links.filter(l => l.group === group).length)));
    button.onclick = () => switchView('dashboard',group); dropTarget(button,'group',group);
    $('groupNav').append(button);
    if (activeGroup === group) {
      const children = [...new Set(links.filter(item => item.group === group && item.subgroup).map(item => item.subgroup))].sort((a,b) => a.localeCompare(b,'de'));
      for (const subgroup of children) {
        const child = el('button','nav-item subgroup-nav-button' + (activeSubgroup === subgroup ? ' active' : ''));
        child.append(el('span','subgroup-branch'),el('span','',subgroup),el('span','count',String(links.filter(item => item.group === group && item.subgroup === subgroup).length)));
        child.onclick = () => switchView('dashboard',group,subgroup);
        if (activeSubgroup === subgroup) child.setAttribute('aria-current','page');
        $('groupNav').append(child);
      }
    }
  }
  const list = [...new Set([...GROUPS,...groups])].sort(groupOrder);
  $('groupList').replaceChildren(...list.map(group => { const option = el('option'); option.value = groupLabel(group); return option; }));
}
function renderFilters() {
  const items = view === 'discover' ? discoverable() : links.filter(item => view !== 'favorites' || item.favorite);
  const availableGroups = ['Alle',...groupsFor(items)];
  if (!availableGroups.includes(activeGroup)) activeGroup = 'Alle';
  $('groupChips').replaceChildren();
  for (const group of availableGroups) {
    const button = el('button','chip' + (group === activeGroup ? ' active' : ''),group === 'Alle' ? t('Alle') : groupLabel(group));
    button.type = 'button';
    button.setAttribute('aria-pressed',String(group === activeGroup));
    const count = items.filter(item => group === 'Alle' || item.group === group).length;
    button.append(el('span','chip-count',String(count)));
    button.onclick = () => { activeGroup = group; activeSubgroup = ''; activeTag = ''; renderAll(); };
    if (group !== 'Alle') dropTarget(button,'group',group);
    $('groupChips').append(button);
  }
  const scoped = items.filter(item => activeGroup === 'Alle' || item.group === activeGroup);
  const subgroups = [...new Set(scoped.map(item => item.subgroup).filter(Boolean))].sort((a,b) => a.localeCompare(b,'de'));
  if (activeGroup === 'Alle' || !subgroups.includes(activeSubgroup)) activeSubgroup = '';
  $('subgroupFilters').replaceChildren();
  $('subgroupFilters').hidden = activeGroup === 'Alle' || !subgroups.length;
  if (!$('subgroupFilters').hidden) {
    for (const subgroup of ['',...subgroups]) {
      const button = el('button','chip subgroup-chip' + (subgroup === activeSubgroup ? ' active' : ''),subgroup || t('Alle Untergruppen'));
      button.setAttribute('aria-pressed',String(subgroup === activeSubgroup));
      button.onclick = () => { activeSubgroup = subgroup; activeTag = ''; renderAll(); };
      $('subgroupFilters').append(button);
    }
  }
  const tags = new Map();
  for (const item of items.filter(matchesStructure)) for (const tag of tagsFor(item)) {
    const key = tag.toLocaleLowerCase('de');
    const existing = tags.get(key); tags.set(key,{name:existing?.name || tag,count:(existing?.count || 0)+1});
  }
  $('tagFilters').replaceChildren();
  $('tagToggle').hidden = !tags.size;
  $('tagToggle').setAttribute('aria-expanded',String(showTags || Boolean(activeTag)));
  $('tagToggle').classList.toggle('active',showTags || Boolean(activeTag));
  $('tagFilterRow').hidden = !tags.size || !(showTags || activeTag);
  if (tags.size) {
    const clear = el('button','chip' + (!activeTag ? ' active' : ''),t('Alle Tags'));
    clear.setAttribute('aria-pressed',String(!activeTag)); clear.onclick = () => { activeTag = ''; renderAll(); };
    $('tagFilters').append(clear);
    for (const {name,count} of [...tags.values()].sort((a,b) => a.name.localeCompare(b.name,'de'))) {
      const button = el('button','chip' + (name.toLocaleLowerCase('de') === activeTag.toLocaleLowerCase('de') ? ' active' : ''),'#' + name);
      button.setAttribute('aria-pressed',String(name.toLocaleLowerCase('de') === activeTag.toLocaleLowerCase('de')));
      button.append(el('span','chip-count',String(count))); button.onclick = () => toggleTag(name);
      dropTarget(button,'tag',name); $('tagFilters').append(button);
    }
  }
  if (activeTag && !tags.has(activeTag.toLocaleLowerCase('de'))) {
    const clear = el('button','chip active',t('Filter löschen: #{tag}',{tag:activeTag}));
    clear.onclick = () => { activeTag = ''; renderAll(); }; $('tagFilters').append(clear); $('tagFilterRow').hidden = false;
  }
  $('ignoredControl').hidden = view !== 'discover';
  $('gridView').disabled = view === 'discover'; $('listView').disabled = view === 'discover';
  $('gridView').classList.toggle('active',layout === 'grid'); $('listView').classList.toggle('active',layout === 'list');
  $('gridView').setAttribute('aria-pressed',String(layout === 'grid')); $('listView').setAttribute('aria-pressed',String(layout === 'list'));
}
function searchRank(item, text=$('search').value) {
  const query = text.toLocaleLowerCase('de').trim();
  const name = item.name.toLocaleLowerCase('de');
  return (name === query ? 0 : name.startsWith(query) ? 1 : name.split(/[\s·_-]+/).some(word => word.startsWith(query)) ? 2 : name.includes(query) ? 3 : 4) - (item.favorite ? .3 : 0) - Math.min(.6,usageScore(item) / 20);
}
function groupSection(title, iconName, items, build, action=null) {
  const section = el('section','service-group');
  const heading = el('div','group-heading');
  heading.append(icon(iconName),el('h3','',title),el('span','group-total',String(items.length)));
  if (action) heading.append(action);
  const grid = el('div',build === buildCard ? 'service-list' : 'tile-grid');
  items.forEach(item => grid.append(build(item)));
  section.append(heading,grid);
  return section;
}
function renderSaved() {
  const searching = Boolean($('search').value.trim());
  const filtered = searching || activeGroup !== 'Alle' || activeTag;
  const build = layout === 'list' ? buildCard : item => buildTile(item);
  const list = links.filter(item => (view !== 'favorites' || item.favorite) && matchesFilters(item));
  const pending = view === 'dashboard' ? pendingServices().filter(matchesFilters) : [];
  $('resultCount').textContent = String(list.length);
  $('content').replaceChildren();
  if (searching) {
    const commands = switchTargets();
    if (commands.length) { const box = el('div','commands'); box.append(...commands.map(buildCommand)); $('content').append(box); }
    const byRank = (a,b) => searchRank(a) - searchRank(b) || a.name.localeCompare(b.name,'de');
    if (list.length) $('content').append(groupSection(t('Treffer'),'search',list.sort(byRank),build));
    if (pending.length) $('content').append(groupSection(t('Noch nicht gespeichert'),'radar',pending.sort(byRank),item => buildTile(item,true)));
  } else {
    // Groups keep every service at its usual place; quick access is an addition.
    const quick = view === 'dashboard' && !filtered ? quickAccess(list) : [];
    if (quick.length) {
      const section = groupSection(t('Schnellzugriff'),'star',quick,build);
      section.classList.add('quick-section'); $('content').append(section);
    }
    for (const group of groupsFor(list)) {
      const items = list.filter(item => item.group === group).sort((a,b) => a.subgroup.localeCompare(b.subgroup,'de') || a.name.localeCompare(b.name,'de'));
      $('content').append(groupSection(groupLabel(group),groupIcon(group),items,build));
    }
    if (pending.length) {
      const all = el('button','text-button heading-action',t('Alle {count} ansehen',{count:pending.length})); all.onclick = () => switchView('discover',activeGroup);
      const newest = [...pending].sort((a,b) => String(b.firstSeen || '').localeCompare(String(a.firstSeen || '')) || groupOrder(a.group,b.group)).slice(0,8);
      const section = groupSection(t('Neu im Netzwerk'),'radar',newest,item => buildTile(item,true),all);
      section.querySelector('.group-total').textContent = String(pending.length);
      $('content').append(section);
    }
  }
  if (!$('content').children.length) $('content').append(emptyState(filtered ? t('Kein Treffer.') : view === 'favorites' ? t('Noch keine Favoriten.') : t('Dein Homelab beginnt hier.'),filtered ? t('Versuche einen anderen Namen, eine IP oder einen Tag.') : view === 'favorites' ? t('Tippe bei einem Dienst auf den Stern. Er steht dann fest im Schnellzugriff auf der Startseite.') : t('Sobald die Suche etwas findet, erscheint es hier. Du kannst Dienste auch selbst eintragen.'),view === 'favorites' ? 'star' : 'search',filtered ? t('Filter zurücksetzen') : view === 'favorites' ? t('Zur Übersicht') : t('Dienst hinzufügen'),filtered || view === 'favorites' ? () => switchView(filtered ? view : 'dashboard') : () => openEditor()));
}
function addServices(items) {
  const saved = existingOrigins();
  const added = items.filter(item => !isSaved(item,saved)).map(item => normalizeLink({...item,id:newId(),favorite:false}));
  if (!added.length) return;
  links.push(...added);
  if (!save()) return;
  if (added.length === 1) toast(t('{name} ist jetzt unter „{group}“.',{name:added[0].name,group:groupLabel(added[0].group)}),false,t('Anpassen'),() => openEditor(added[0]));
  else { const ids = new Set(added.map(item => item.id)); toast(t('{count} Dienste hinzugefügt.',{count:added.length}),false,t('Rückgängig'),() => { links = links.filter(item => !ids.has(item.id)); save(); }); }
}
function discoverable() {
  const saved = existingOrigins();
  return entries.filter(item => isUseful(item) && !isSaved(item,saved) && ($('showIgnored').checked || !isIgnored(item)));
}
function renderDiscovery() {
  const list = discoverable().filter(matchesFilters);
  $('resultCount').textContent = String(list.length);
  $('content').replaceChildren();
  if (!list.length) {
    const filtered = $('search').value.trim() || activeGroup !== 'Alle' || activeTag;
    $('content').append(filtered ? emptyState(t('Kein Treffer.'),t('Versuche einen anderen Suchbegriff oder Bereich.'),'search',t('Filter zurücksetzen'),() => switchView('discover'))
      : discovery.scanning ? emptyState(t('Dein Netzwerk wird durchsucht.'),t('Die Ergebnisse erscheinen automatisch hier.'),'radar')
      : !backendAvailable ? emptyState(t('Die Netzwerksuche ist nicht verbunden.'),t('Bitte den Suchdienst auf dem Server starten.'),'network')
      : emptyState(t('Alles übernommen.'),t('Neue Geräte und Dienste erscheinen hier von selbst.'),'check',t('Zur Übersicht'),() => switchView('dashboard')));
    return;
  }
  for (const group of groupsFor(list)) {
    const items = list.filter(item => item.group === group).sort((a,b) => a.name.localeCompare(b.name,'de'));
    const candidates = items.filter(item => !isIgnored(item));
    let all = null;
    if (candidates.length > 1) { all = el('button','text-button heading-action',t('Alle {count} hinzufügen',{count:candidates.length})); all.setAttribute('aria-label',t('Alle {count} aus {group} hinzufügen',{count:candidates.length,group:groupLabel(group)})); all.onclick = () => addServices(candidates); }
    $('content').append(groupSection(groupLabel(group),groupIcon(group),items,item => buildTile(item,true),all));
  }
}
function renderContent() { if (view === 'discover') renderDiscovery(); else renderSaved(); }
function renderAll() {
  if (locked) return;
  if (dragged) { renderWaiting = true; return; } // The dragged tile has to stay in the page.
  renderFilters(); renderNavigation();
  const label = view === 'discover' ? t('Neu im Netzwerk') : view === 'favorites' ? t('Favoriten') : activeGroup === 'Alle' ? t('Deine Dienste') : [groupLabel(activeGroup),activeSubgroup].filter(Boolean).join(' / ');
  $('sectionTitle').replaceChildren(document.createTextNode(label + ' '),el('span'));
  $('sectionTitle').lastChild.id = 'resultCount';
  renderStatus(); renderNotices(); renderContent();
}
function renderStatus() {
  const pending = pendingServices().length;
  $('discoveryBadge').textContent = pending; $('discoveryBadge').hidden = !pending;
  $('sidebarNetwork').textContent = discovery.network;
  $('scanButton').disabled = discovery.scanning;
  $('scanButton').classList.toggle('is-spinning',discovery.scanning);
  $('scanProgress').hidden = !discovery.scanning;
  $('scanProgressBar').style.width = Math.max(2,discovery.checked / (discovery.total || 1) * 100) + '%';
  $('scanButtonText').textContent = discovery.scanning ? t('Suche läuft…') : t('Jetzt suchen');
  const interval = Math.round(discovery.interval / 60);
  const disconnected = !backendAvailable && hasPolled;
  $('scanNotice').hidden = !disconnected && !discovery.error;
  $('scanNotice').textContent = disconnected ? t('Der Suchdienst ist gerade nicht erreichbar. Deine Links funktionieren weiter.') : translateMessage(discovery.error || '');
  if (disconnected) { $('scanTimestamp').textContent = ''; $('footerScan').textContent = t('Netzwerksuche nicht verbunden'); }
  else if (discovery.scanning) $('scanTimestamp').textContent = t('{percent} % geprüft',{percent:Math.round(discovery.checked / (discovery.total || 1) * 100)});
  else if (discovery.lastScan) {
    const when = new Date(discovery.lastScan);
    $('scanTimestamp').textContent = t('Stand {time}',{time:when.toLocaleTimeString(LOCALE,{hour:'2-digit',minute:'2-digit'})});
    $('scanTimestamp').title = when.toLocaleString(LOCALE);
  }
  if (backendAvailable) $('footerScan').textContent = t('Automatische Suche · alle {minutes} Min.',{minutes:interval});
  $('settingsScan').textContent = backendAvailable ? t('Findet Weboberflächen in deinem Netz. Die Suche läuft auf dem Server weiter, auch wenn dieses Dashboard geschlossen ist.') : t('Die automatische Suche ist nicht erreichbar. Bitte den Suchdienst mit ./start.sh starten.');
}
// Intranet names live in Node64; the server creates them and answers with the new collection.
let intranetDomain = '';
function intranetName(item) { try { const host = new URL(item.alias).hostname; return host.endsWith('.' + intranetDomain) ? host.slice(0,-intranetDomain.length - 1) : host; } catch { return ''; } }
function suggestName(name) { return name.toLowerCase().replace(/ä/g,'ae').replace(/ö/g,'oe').replace(/ü/g,'ue').replace(/ß/g,'ss').replace(/[^a-z0-9]+/g,'-').slice(0,40).replace(/^-+|-+$/g,''); }
async function setIntranetName(id, name) {
  if (await pushQueue === false) throw new Error(t('Der Dienst konnte nicht gespeichert werden.'));
  try { confirmState(await requestJson('/api/intranet',{method:'POST',timeout:15000,explain:true,headers:{'X-Homelab-Request':'1','Content-Type':'application/json'},body:JSON.stringify({id,name})})); if (!pushes) adoptState(); }
  catch (error) { syncCollection().catch(() => {}); throw error.name === 'AbortError' ? new Error(t('Node64 antwortet nicht.')) : error; }
}
function renderIntranet() {
  const suggestion = suggestName($('linkName').value);
  $('linkIntranet').placeholder = t('z. B. {name}',{name:suggestion || 'frigate'});
  $('intranetSuggestion').hidden = !suggestion || Boolean($('linkIntranet').value.trim());
  $('intranetSuggestion').textContent = t('{name} übernehmen',{name:suggestion + '.' + intranetDomain});
  $('intranetSecure').hidden = !/^\s*https:/i.test($('linkUrl').value);
}
$('intranetSuggestion').onclick = () => { $('linkIntranet').value = suggestName($('linkName').value); renderIntranet(); $('linkIntranet').focus(); };
for (const id of ['linkName','linkUrl','linkIntranet']) $(id).addEventListener('input',renderIntranet);
let editedGroup = ''; // Stored group of the service in the editor.
let symbol = '🔗'; // Chosen in the editor, saved with the form.
function renderSymbol() {
  const name = symbolIcon(symbol);
  $('symbolButton').replaceChildren(serviceSymbol({name:$('linkName').value,group:groupValue($('linkGroup').value,editedGroup),emoji:symbol}));
  for (const button of $('symbolGrid').children) button.setAttribute('aria-pressed',String(button.dataset.symbol === name));
}
function toggleSymbols(open) { $('symbolPicker').hidden = !open; $('symbolButton').setAttribute('aria-expanded',String(open)); }
function openEditor(item=null) {
  $('linkForm').reset(); $('formError').hidden = true;
  $('editTitle').textContent = item ? t('Dienst bearbeiten') : t('Dienst hinzufügen');
  $('linkId').value = item?.id || '';
  $('linkName').value = item?.name || '';
  $('linkUrl').value = item?.url || '';
  $('intranetField').hidden = !intranetDomain; $('intranetSuffix').textContent = '.' + intranetDomain;
  $('linkIntranet').value = item ? intranetName(item) : '';
  renderIntranet();
  editedGroup = item?.group || (activeGroup === 'Alle' ? 'Sonstiges' : activeGroup);
  $('linkGroup').value = groupLabel(editedGroup);
  $('linkSubgroup').value = item?.subgroup || activeSubgroup;
  refreshSubgroups();
  symbol = item?.emoji || '🔗'; $('linkEmoji').value = symbolEmoji(symbol);
  renderSymbol(); toggleSymbols(false);
  $('linkDescription').value = item?.description || '';
  $('linkTags').value = item?.tags || '';
  $('linkFavorite').checked = Boolean(item?.favorite);
  $('deleteButton').hidden = !item;
  $('outputField').hidden = !item || !(item.output || ['ESP','Smart Home'].includes(lastKnown(item)?.kind));
  $('linkOutput').value = String(item?.output || 0); $('linkOutput').disabled = !login.enabled;
  $('outputHint').textContent = login.enabled ? t('Für Shelly, WLED und Tasmota. Danach genügt in der Suche „{name} aus“ und Enter.',{name:item?.name || ''}) : t('Geht erst mit eingeschaltetem Login, sonst könnte jeder im Heimnetz schalten.');
  const uptime = item && uptimeOf(item);
  $('uptime').hidden = !uptime; $('uptime').replaceChildren();
  if (uptime) {
    for (const [day,[ok,total]] of uptime.days) { const bar = el('span','uptime-day' + (ok === total ? '' : ok ? ' some' : ' none')); bar.title = t('{day}: {ok} von {total} Prüfungen erreichbar',{day:new Date(day).toLocaleDateString(LOCALE),ok,total}); $('uptime').append(bar); }
    $('uptime').append(el('span','',uptime.text));
  }
  $('editDialog').showModal(); $('editDialog').scrollTop = 0;
  // Editing on a phone should not cover the form with the keyboard right away.
  if (!item || matchMedia('(hover:hover) and (pointer:fine)').matches) $('linkName').focus();
}
function refreshSubgroups() {
  const group = groupValue($('linkGroup').value,editedGroup);
  const values = [...new Set(links.filter(item => item.group === group && item.subgroup).map(item => item.subgroup))].sort((a,b) => a.localeCompare(b,'de'));
  $('subgroupList').replaceChildren(...values.map(value => { const option = el('option'); option.value = value; return option; }));
}
async function requestJson(path, options={}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(),options.timeout || 6000);
  const headers = {...options.headers};
  const activity = lastActivity;
  if (login.enabled && activity > reportedActivity) headers['X-Homelab-Active'] = '1';
  try {
    const response = await fetch(path,{...options,headers,cache:'no-store',signal:controller.signal});
    if (response.status === 401) lock();
    if (response.ok && headers['X-Homelab-Active']) reportedActivity = activity;
    if (!response.ok) { const detail = options.explain && await response.json().catch(() => null); throw Object.assign(new Error(translateMessage(detail?.error) || 'HTTP ' + response.status),{status:response.status}); }
    return await response.json();
  } finally { clearTimeout(timer); }
}
function acceptDiscovery(data) {
  if (!data || !Array.isArray(data.services) || typeof data.network !== 'string') throw new Error(t('Ungültige Suchantwort.'));
  const services = [];
  for (const service of data.services) { try { services.push({...service,...normalizeLink(translateSuggestion(service))}); } catch {} }
  discovery = {...data,services,interval:Number(data.interval) || 300};
  entries = mergeEndpoints(services);
  backendAvailable = true; fallbackMode = false;
}
async function pollDiscovery() {
  clearTimeout(pollTimer);
  if (locked) return;
  try {
    const data = await requestJson('/api/discovery');
    acceptDiscovery(data);
    if (data.lastEvent && data.lastEvent !== logStamp) await loadLog(data.lastEvent).catch(() => {});
    if (data.collectionVersion && data.collectionVersion !== server.epoch + ':' + server.version) await syncCollection().catch(() => {});
  }
  catch {
    if (locked) return;
    // Without a connection the server cannot end the session, so the page does.
    if (login.enabled && login.idle && Date.now() - lastActivity > login.idle * 60000) { lock(); return; }
    backendAvailable = false; discovery.scanning = false;
    if (!hasPolled) {
      try {
        const data = await requestJson('/discovered.json');
        if (Array.isArray(data)) {
          discovery.services = data.flatMap(item => { try { return [{...item,...normalizeLink(translateSuggestion(item)),online:true}]; } catch { return []; } });
          entries = discovery.services;
          fallbackMode = true;
        }
      } catch {}
    }
  }
  if (locked) return;
  hasPolled = true;
  const signature = JSON.stringify([discovery.services,backendAvailable,fallbackMode,discovery.lastScan]);
  if (signature !== renderSignature) { renderSignature = signature; renderAll(); } else renderStatus();
  pollTimer = setTimeout(pollDiscovery,document.hidden ? 30000 : discovery.scanning ? 1800 : 12000);
}
async function startScan() {
  if (discovery.scanning) return;
  $('scanButton').disabled = true;
  try {
    acceptDiscovery(await requestJson('/api/scan',{method:'POST',headers:{'X-Homelab-Request':'1'}}));
    renderAll(); clearTimeout(pollTimer); pollTimer = setTimeout(pollDiscovery,1200);
  } catch { toast(t('Die Suche ist nicht erreichbar. Bitte den Suchdienst auf dem Server starten.'),true); $('scanButton').disabled = false; }
}

// ---- Accent colour: the whole palette follows one hue; lightness stays fixed so text remains readable.
const ACCENTS = {mint:['Mint',157,1],blau:['Blau',250,1.1],tuerkis:['Türkis',205,1],violett:['Violett',300,1.15],rose:['Rosé',355,1.1],orange:['Orange',60,1.15],gelb:['Gelb',95,1.1],grau:['Grau',250,.12]};
function hexToAccent(hex) {
  const [r,g,b] = [1,3,5].map(i => parseInt(hex.slice(i,i + 2),16) / 255).map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
  const l = Math.cbrt(.4122214708*r + .5363325363*g + .0514459929*b), m = Math.cbrt(.2119034982*r + .6806995451*g + .1073969566*b), t = Math.cbrt(.0883024619*r + .2817188376*g + .6299787005*b);
  const a = 1.9779984951*l - 2.428592205*m + .4505937099*t, c = .0259040371*l + .7827717662*m - .808675766*t;
  return [Math.round((Math.atan2(c,a) * 180 / Math.PI + 360) % 360),Math.round(Math.min(1.5,Math.hypot(a,c) / .11) * 100) / 100];
}
function readAccent() {
  try { const saved = JSON.parse(localStorage.getItem(ACCENT_KEY)); if (saved && Number.isFinite(saved.hue) && Number.isFinite(saved.chroma)) return saved; } catch {}
  return {name:'mint',hue:157,chroma:1};
}
function applyAccent(accent=readAccent()) {
  document.documentElement.style.setProperty('--hue',accent.hue);
  document.documentElement.style.setProperty('--tint',accent.chroma);
  document.documentElement.toggleAttribute('data-accent',accent.name !== 'mint');
  document.querySelectorAll('#accentOptions input[type=radio]').forEach(input => { input.checked = input.value === accent.name; });
  if (accent.hex) $('accentCustom').value = accent.hex;
}
function setAccent(accent) { writeStorage(ACCENT_KEY,accent); applyAccent(accent); }
for (const [name,[label,hue,chroma]] of Object.entries(ACCENTS)) {
  const option = el('label','accent-option'); const input = el('input'); input.type = 'radio'; input.name = 'accent'; input.value = name;
  const dot = el('span','accent-dot'); dot.style.setProperty('--hue',hue); dot.style.setProperty('--tint',chroma);
  input.onchange = () => setAccent({name,hue,chroma});
  option.append(input,dot,el('span','',t(label))); $('accentOptions').insertBefore(option,$('accentCustomOption'));
}
function useCustomAccent() { const hex = $('accentCustom').value; const [hue,chroma] = hexToAccent(hex); setAccent({name:'eigene',hue,chroma,hex}); }
$('accentCustom').oninput = useCustomAccent;
$('accentCustomRadio').onchange = useCustomAccent;
applyAccent();

// ---- Day, night or whatever the device uses.
const THEMES = {system:['System','system'],light:[language === 'de' ? 'Tag' : t('Tag (hell)'),'sun'],dark:['Nacht','moon']};
const systemDark = matchMedia('(prefers-color-scheme: dark)');
function readTheme() { try { const value = localStorage.getItem(THEME_KEY); return THEMES[value] ? value : 'system'; } catch { return 'system'; } }
function applyTheme(theme=readTheme()) {
  if (theme === 'system') delete document.documentElement.dataset.theme; else document.documentElement.dataset.theme = theme;
  const dark = theme === 'dark' || (theme === 'system' && systemDark.matches);
  document.querySelector('meta[name=theme-color]').content = dark ? '#101513' : '#f3f7f4';
  document.querySelectorAll('#themeOptions input').forEach(input => { input.checked = input.value === theme; });
  const label = dark ? t('Zur Tagansicht wechseln') : t('Zur Nachtansicht wechseln');
  $('themeButton').replaceChildren(icon(dark ? 'sun' : 'moon')); $('themeButton').title = label; $('themeButton').setAttribute('aria-label',label);
  $('themeButton').onclick = () => setTheme(dark ? 'light' : 'dark');
}
function setTheme(theme) { try { localStorage.setItem(THEME_KEY,theme); } catch {} applyTheme(theme); }
for (const [name,[label,symbol]] of Object.entries(THEMES)) {
  const option = el('label','accent-option'); const input = el('input'); input.type = 'radio'; input.name = 'theme'; input.value = name;
  input.onchange = () => setTheme(name); option.append(input,icon(symbol),el('span','',t(label))); $('themeOptions').append(option);
}
systemDark.addEventListener('change',() => applyTheme());
applyTheme();

// ---- Language. Reloading is the simplest way to renew every text on the page.
for (const [name,label] of Object.entries({auto:t('Automatisch'),...LANGUAGES})) {
  const option = el('label','accent-option'); const input = el('input'); input.type = 'radio'; input.name = 'language'; input.value = name;
  input.checked = name === languageChoice;
  input.onchange = () => { try { localStorage.setItem(LANGUAGE_KEY,name); } catch { return; } pushQueue.then(() => location.reload()); };
  option.append(input,el('span','',label)); $('languageOptions').append(option);
}

// ---- Tile size. The stylesheet does the rest; new discoveries always keep the normal size.
const TILE_SIZES = {normal:['Normal','layers'],mini:['Mini','grid']};
function readTileSize() { try { const value = localStorage.getItem(TILES_KEY); return Object.hasOwn(TILE_SIZES,value) ? value : 'normal'; } catch { return 'normal'; } }
function applyTileSize(size=readTileSize()) {
  if (size === 'normal') delete document.documentElement.dataset.tiles; else document.documentElement.dataset.tiles = size;
  document.querySelectorAll('#tileOptions input').forEach(input => { input.checked = input.value === size; });
}
for (const [name,[label,symbol]] of Object.entries(TILE_SIZES)) {
  const option = el('label','accent-option'); const input = el('input'); input.type = 'radio'; input.name = 'tiles'; input.value = name;
  input.onchange = () => { try { localStorage.setItem(TILES_KEY,name); } catch {} applyTileSize(name); };
  option.append(input,icon(symbol),el('span','',t(label))); $('tileOptions').append(option);
}
applyTileSize();

// ---- Optional login with a passkey, or a password without trusted HTTPS. The server decides; this is only the user interface.
const fromBase64 = value => Uint8Array.from(atob(value.replace(/-/g,'+').replace(/_/g,'/')),char => char.charCodeAt(0));
const toBase64 = buffer => btoa(Array.from(new Uint8Array(buffer),byte => String.fromCharCode(byte)).join('')).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
const passkeysPossible = () => window.isSecureContext && Boolean(window.PublicKeyCredential) && !/^[\d.]+$|:/.test(location.hostname);
// A passkey belongs to one address; everywhere else the password is the way in.
const passkeyHere = () => passkeysPossible() && (!login.origin || login.origin === location.origin);
async function authRequest(action, body={}) {
  let response;
  try { response = await fetch('/api/auth/' + action,{method:'POST',cache:'no-store',headers:{'X-Homelab-Request':'1','Content-Type':'application/json'},body:JSON.stringify(body)}); }
  catch { throw new Error(t('Der Server ist nicht erreichbar.')); }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw Object.assign(new Error(translateMessage(data.error) || t('Der Server hat die Anfrage abgelehnt.')),{status:response.status});
  return data;
}
async function askPasskey(run) {
  try { return await run(); }
  catch (error) {
    // Chrome refuses passkeys behind a self-signed certificate.
    if (/certificate/i.test(error.message)) throw Object.assign(new Error(t('Passkeys brauchen ein Zertifikat, dem dein Browser vertraut.')),{untrusted:true});
    if (error.name === 'NotAllowedError' || error.name === 'AbortError') throw new Error(t('Abgebrochen oder abgelaufen. Bitte noch einmal versuchen.'));
    if (error.name === 'InvalidStateError') throw new Error(t('Auf diesem Gerät ist schon ein Passkey eingerichtet.'));
    if (error.name === 'SecurityError') throw new Error(t('Der Browser erlaubt unter dieser Adresse keine Passkeys.'));
    throw error;
  }
}
const credentialList = list => list.map(item => ({...item,id:fromBase64(item.id)}));
async function signIn() {
  const options = await authRequest('login-options');
  const result = await askPasskey(() => navigator.credentials.get({publicKey:{...options,challenge:fromBase64(options.challenge),allowCredentials:credentialList(options.allowCredentials)}}));
  await authRequest('login',{id:toBase64(result.rawId),clientDataJSON:toBase64(result.response.clientDataJSON),authenticatorData:toBase64(result.response.authenticatorData),signature:toBase64(result.response.signature)});
}
function deviceName() { const agent = navigator.userAgent; return [['iPhone',/iPhone/],['iPad',/iPad/],['Android',/Android/],['Windows',/Windows/],['Mac',/Mac OS/],['Linux',/Linux/]].find(([,pattern]) => pattern.test(agent))?.[0] || t('Gerät'); }
async function createPasskey() {
  const options = await authRequest('register-options');
  const result = await askPasskey(() => navigator.credentials.create({publicKey:{...options,challenge:fromBase64(options.challenge),user:{...options.user,id:fromBase64(options.user.id)},excludeCredentials:credentialList(options.excludeCredentials)}}));
  await authRequest('register',{name:deviceName(),clientDataJSON:toBase64(result.response.clientDataJSON),attestationObject:toBase64(result.response.attestationObject)});
}
function rememberLogin() { try { if (login.enabled) localStorage.setItem(LOGIN_KEY,'1'); else localStorage.removeItem(LOGIN_KEY); } catch {} }
function renderLogin() {
  const possible = passkeysPossible();
  const keys = login.passkeys || [];
  const elsewhere = login.origin && login.origin !== location.origin && !login.password;
  $('loginControls').hidden = Boolean(elsewhere);
  $('loginInfo').textContent = elsewhere ? t('Der Login ist unter {address} eingerichtet. Bitte dort ändern.',{address:login.origin})
    : login.enabled ? t('Ohne Anmeldung sind Links und Suchergebnisse auf keinem Gerät sichtbar.')
    : t('Aus: Jeder im Netzwerk kann das Dashboard öffnen.') + ' ' + (possible ? t('Beim Einschalten fragt dein Gerät nach PIN, Finger oder Gesicht.') : t('Unter dieser Adresse schützt du es mit einem Passwort. Über eine HTTPS-Adresse mit Namen und gültigem Zertifikat geht es auch per Passkey.'));
  $('changePassword').hidden = !login.password; $('removePassword').hidden = !login.password || (login.enabled && !keys.length);
  $('loginEnabled').checked = login.enabled;
  $('loginIdle').value = String(login.idle ?? 15);
  $('passkeyList').replaceChildren(...keys.map(key => {
    const row = el('li','setting-row'); const text = el('span','',key.name);
    text.append(el('small','',t('Eingerichtet am {date}',{date:new Date(key.created).toLocaleDateString(LOCALE)}) + (key.current ? ' · ' + t('hier angemeldet') : '')));
    const remove = el('button','text-button danger',t('Entfernen')); remove.type = 'button'; remove.setAttribute('aria-label',t('Passkey {name} entfernen',{name:key.name}));
    remove.onclick = () => { if (confirm(t('Passkey „{name}“ entfernen? Das Gerät kann sich damit nicht mehr anmelden.',{name:key.name}))) changeLogin(() => authRequest('remove',{id:key.id})); };
    row.append(text,remove); return row;
  }));
  $('addPasskey').hidden = !passkeyHere() || (!keys.length && !login.password);
  $('lockButton').hidden = !login.enabled;
}
async function refreshLogin() {
  try { login = await requestJson('/api/auth'); rememberLogin(); } catch {}
  renderLogin();
}
// Resolves with the entered password; cancelling rejects without a message.
function askPassword(isNew) {
  $('passwordForm').reset(); $('passwordForm').hidden = false; $('passwordError').hidden = true;
  $('passwordRepeatField').hidden = $('passwordHint').hidden = !isNew;
  $('passwordLabel').textContent = isNew ? t('Neues Passwort') : t('Zum Ändern bitte dein Passwort eingeben');
  $('passwordInput').autocomplete = isNew ? 'new-password' : 'current-password';
  $('passwordInput').focus();
  return new Promise((resolve,reject) => {
    const finish = () => { $('passwordForm').hidden = true; $('passwordForm').reset(); $('settingsDialog').removeEventListener('close',cancel); };
    const cancel = () => { finish(); reject(new Error('')); };
    $('passwordCancel').onclick = cancel; $('settingsDialog').addEventListener('close',cancel);
    $('passwordForm').onsubmit = event => {
      event.preventDefault();
      const value = $('passwordInput').value;
      const problem = !isNew ? '' : value.length < 8 ? t('Das Passwort braucht mindestens 8 Zeichen.') : value !== $('passwordRepeat').value ? t('Die beiden Passwörter sind nicht gleich.') : '';
      $('passwordError').textContent = problem; $('passwordError').hidden = !problem;
      if (!problem) { finish(); resolve(value); }
    };
  });
}
async function createPassword() { const password = await askPassword(true); await authRequest('set-password',{password}); }
// An existing passkey or password protects these settings even while the login is switched off.
async function withProof(change) {
  try { await change(); }
  catch (error) { if (error.status !== 401) throw error; if (login.origin && passkeyHere()) await signIn(); else await authRequest('password-login',{password:await askPassword(false)}); await change(); }
}
async function changeLogin(change) {
  $('loginError').hidden = true; $('loginControls').inert = true;
  try { await withProof(change); }
  catch (error) { if (error.message) { $('loginError').textContent = error.message; $('loginError').hidden = false; } }
  finally { $('loginControls').inert = false; await refreshLogin(); storeCopy(); }
}
$('loginEnabled').onchange = () => { const enabled = $('loginEnabled').checked; changeLogin(async () => { if (enabled && !login.passkeys?.length && !login.password) await (passkeysPossible() ? createPasskey().catch(error => { if (!error.untrusted) throw error; return createPassword(); }) : createPassword()); await authRequest('settings',{enabled}); }); };
$('loginIdle').onchange = () => { const idle = Number($('loginIdle').value); changeLogin(() => authRequest('settings',{idle})); };
$('addPasskey').onclick = () => changeLogin(createPasskey);
$('changePassword').onclick = () => { let password; changeLogin(async () => { password ??= await askPassword(true); await authRequest('set-password',{password}); }); };
$('removePassword').onclick = () => { if (confirm(t('Passwort entfernen? Danach gelten nur noch deine Passkeys.'))) changeLogin(() => authRequest('remove-password')); };
$('lockButton').onclick = async () => { try { await authRequest('logout'); lock(); } catch (error) { toast(t('Nicht gesperrt: {error}',{error:error.message}),true); } };
// Reloading is the simplest way to drop every loaded name and address from the page.
function lock() {
  if (locked) return;
  locked = true; clearTimeout(pollTimer);
  try { localStorage.setItem(LOGIN_KEY,'1'); } catch {}
  clearCopy();
  document.documentElement.dataset.locked = '';
  location.reload();
}
function showLock(state) {
  locked = true; document.documentElement.dataset.locked = '';
  const usePasskey = state?.origin === location.origin && passkeysPossible();
  const elsewhere = state?.origin && state.origin !== location.origin && !state.password;
  $('unlockForm').hidden = !state?.password;
  $('unlockButton').className = 'button ' + (state?.password ? 'secondary' : 'primary');
  $('lockRetry').hidden = Boolean(state); $('lockLink').hidden = !elsewhere;
  $('unlockButton').hidden = !usePasskey;
  $('lockText').textContent = !state ? t('Der Server ist gerade nicht erreichbar.') : elsewhere ? t('Die Anmeldung funktioniert nur unter {address}.',{address:state.origin}) : usePasskey ? t('Melde dich mit PIN, Finger oder Gesicht an.') : state.password ? t('Melde dich mit deinem Passwort an.') : t('Dieser Browser unterstützt keine Passkeys.');
  if (elsewhere && /^https?:\/\//.test(state.origin)) $('lockLink').href = state.origin;
  $(usePasskey ? 'unlockButton' : 'unlockPassword').focus();
}
$('lockRetry').onclick = () => location.reload();
$('unlockForm').onsubmit = async event => {
  event.preventDefault(); $('lockError').hidden = true; $('unlockSubmit').disabled = true;
  try { await authRequest('password-login',{password:$('unlockPassword').value}); location.reload(); }
  catch (error) { $('lockError').textContent = error.message; $('lockError').hidden = false; $('unlockSubmit').disabled = false; $('unlockPassword').select(); }
};
$('unlockButton').onclick = async () => {
  $('lockError').hidden = true; $('unlockButton').disabled = true;
  try { await signIn(); location.reload(); }
  catch (error) { $('lockError').textContent = error.message; $('lockError').hidden = false; $('unlockButton').disabled = false; }
};
for (const type of ['pointerdown','pointermove','keydown','wheel']) document.addEventListener(type,() => { lastActivity = Date.now(); },{passive:true,capture:true});

// All untrusted device names and imported text are inserted with textContent.
document.querySelectorAll('[data-icon]').forEach(node => node.append(icon(node.dataset.icon)));
document.querySelectorAll('[data-view]').forEach(button => { button.onclick = () => switchView(button.dataset.view); });
document.querySelectorAll('[data-close]').forEach(button => { button.onclick = () => $(button.dataset.close).close(); });
document.querySelectorAll('dialog').forEach(dialog => dialog.addEventListener('click',event => { if (event.target === dialog) { const rect = dialog.getBoundingClientRect(); if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close(); } }));
$('addButton').onclick = () => openEditor();
$('tagToggle').onclick = () => { showTags = !(showTags || activeTag); if (!showTags) activeTag = ''; renderAll(); };
$('settingsButton').onclick = $('mobileSettings').onclick = () => { $('settingsDialog').showModal(); refreshLogin(); };
$('scanButton').onclick = startScan;
$('logButton').onclick = openLog;
$('logDialog').addEventListener('close',markLogSeen);
$('search').oninput = renderContent;
$('search').onkeydown = event => {
  if (event.isComposing) return;
  if (event.key === 'Enter' && $('search').value.trim()) { event.preventDefault(); if (!event.repeat) $('content').querySelector('.command,.tile-link,.service-link')?.click(); }
  if (event.key === 'Escape' && $('search').value) { event.preventDefault(); $('search').value = ''; renderContent(); }
};
$('linkGroup').oninput = () => { refreshSubgroups(); renderSymbol(); };
$('linkName').oninput = renderSymbol;
$('symbolGrid').append(...Object.entries(SYMBOLS).map(([name,label]) => {
  const button = iconButton(name,t(label),() => { symbol = 'icon:' + name; $('linkEmoji').value = ''; renderSymbol(); });
  button.dataset.symbol = name; return button;
}));
$('symbolButton').onclick = () => toggleSymbols($('symbolPicker').hidden);
$('linkEmoji').oninput = event => {
  const text = $('linkEmoji').value.trim();
  // Only one character fits; a new one replaces the old one.
  const last = globalThis.Intl?.Segmenter ? [...new Intl.Segmenter('de').segment(text)].at(-1)?.segment || '' : text;
  const emoji = last.length > 15 ? '' : last;
  if (!event.isComposing) $('linkEmoji').value = emoji;
  symbol = !emoji ? '🔗' : emojiIcon(emoji) ? '=' + emoji : emoji;
  renderSymbol();
};
$('showIgnored').onchange = renderAll;
for (const mode of ['grid','list']) $(mode + 'View').onclick = () => { layout = mode; try { localStorage.setItem('homelab-layout',mode); } catch {} renderAll(); };
$('linkForm').onsubmit = event => {
  event.preventDefault();
  try {
    const entry = normalizeLink({id:$('linkId').value || newId(),name:$('linkName').value,url:$('linkUrl').value,group:groupValue($('linkGroup').value,editedGroup),subgroup:$('linkSubgroup').value,emoji:symbol,description:$('linkDescription').value,tags:$('linkTags').value,favorite:$('linkFavorite').checked,output:Number($('linkOutput').value),alias:links.find(item => item.id === $('linkId').value)?.alias});
    const duplicate = links.find(item => item.id !== entry.id && item.url === entry.url);
    if (duplicate) throw new Error(t('Diese Adresse ist bereits als „{name}“ gespeichert.',{name:duplicate.name}));
    const index = links.findIndex(item => item.id === entry.id);
    const name = $('linkIntranet').value.trim().toLowerCase();
    const rename = intranetDomain && (name !== intranetName(entry) || (name && links[index]?.url !== entry.url));
    if (index >= 0) links[index] = entry; else links.push(entry);
    const persisted = save(); $('editDialog').close();
    if (rename) {
      toast(name ? t('Name wird in Node64 angelegt …') : t('Name wird in Node64 entfernt …'));
      setIntranetName(entry.id,name).then(() => toast(name ? t('{name} öffnet jetzt über {address}.',{name:entry.name,address:name + (name.endsWith('.' + intranetDomain) ? '' : '.' + intranetDomain)}) : t('{name} gespeichert.',{name:entry.name})),error => toast(t('Name im Intranet nicht geändert: {error}',{error:error.message}),true));
    } else if (persisted) toast(t('{name} gespeichert.',{name:entry.name}));
  } catch (error) { $('formError').textContent = error.message; $('formError').hidden = false; }
};
$('deleteButton').onclick = async () => {
  const item = links.find(link => link.id === $('linkId').value);
  if (item && confirm(t('„{name}“ aus deiner Sammlung entfernen?',{name:item.name}))) {
    // Remove the gateway entries first; without the service nobody could find them again.
    if (item.alias && intranetDomain) { $('editDialog').close(); try { await setIntranetName(item.id,''); } catch (error) { toast(t('Nicht entfernt: {error}',{error:error.message}),true); return; } }
    links = links.filter(link => link.id !== item.id); const persisted = save(); $('editDialog').close(); if (persisted) toast(t('{name} entfernt.',{name:item.name})); }
};
$('exportButton').onclick = () => {
  const url = URL.createObjectURL(new Blob([JSON.stringify(links,null,2)],{type:'application/json'}));
  const anchor = el('a'); anchor.href = url; anchor.download = 'homelab-links.json'; anchor.click(); setTimeout(() => URL.revokeObjectURL(url),2000);
  toast(t('Deine Sammlung wird exportiert.'));
};
$('importButton').onclick = () => $('importFile').click();
$('importFile').onchange = async event => {
  const file = event.target.files?.[0]; event.target.value = ''; if (!file) return;
  try {
    if (file.size > 2 * 1024 * 1024) throw new Error(t('Die Datei ist zu groß (maximal 2 MB).'));
    const data = JSON.parse(await file.text());
    if (!Array.isArray(data) || data.length > 2000) throw new Error(t('Bitte eine JSON-Liste mit maximal 2000 Diensten importieren.'));
    const entries = data.map(normalizeLink).map(item => ({...item,id:newId()}));
    if (!confirm(t('Deine aktuelle Sammlung durch {count} importierte Dienste ersetzen?',{count:entries.length}))) return;
    links = entries; activeGroup = 'Alle'; activeSubgroup = ''; activeTag = '';
    const persisted = save(); $('settingsDialog').close(); if (persisted) toast(t('{count} Dienste importiert.',{count:entries.length}));
  } catch (error) { toast(t('Import fehlgeschlagen: {error}',{error:error.message}),true); }
};
$('resetUsage').onclick = () => { usage = {}; renderAll(); push({resetUsage:true}).then(ok => { if (ok) renderAll(); }); toast(t('Klicks zurückgesetzt. Deine Sterne bleiben.')); };
$('restoreIgnored').onclick = () => { ignored.clear(); save(); toast(t('Alle Funde werden wieder angezeigt.')); };
$('resetButton').onclick = () => { if (confirm(t('Deine Sammlung durch die Standardliste ersetzen? Exportiere sie vorher, wenn du sie behalten möchtest.'))) { links = DEFAULT_LINKS.map(normalizeLink); activeGroup = 'Alle'; activeSubgroup = ''; activeTag = ''; const persisted = save(); $('settingsDialog').close(); if (persisted) toast(t('Standardliste geladen.')); } };
document.addEventListener('keydown',event => { if (event.key === '/' && !event.ctrlKey && !event.metaKey && !document.querySelector('dialog[open]') && !['INPUT','TEXTAREA'].includes(document.activeElement.tagName)) { event.preventDefault(); $('search').focus(); } });
// Arrow keys move from the search field through the tiles; Enter opens.
document.addEventListener('keydown',event => {
  if (!['ArrowDown','ArrowUp'].includes(event.key) || event.altKey || event.ctrlKey || event.metaKey || document.querySelector('dialog[open]')) return;
  const tiles = [...$('content').querySelectorAll('.command,.tile-link,.service-link')];
  const active = document.activeElement;
  const index = tiles.indexOf(active);
  if (!tiles.length || (index < 0 && active !== $('search'))) return;
  event.preventDefault();
  if (index < 0) { if (event.key === 'ArrowDown') tiles[0].focus(); return; }
  const from = active.getBoundingClientRect();
  const down = event.key === 'ArrowDown';
  const rows = tiles.map(tile => ({tile,rect:tile.getBoundingClientRect()})).filter(({rect}) => down ? rect.top > from.top + 5 : rect.top < from.top - 5);
  if (!rows.length) { if (!down) $('search').focus(); return; }
  const target = down ? Math.min(...rows.map(({rect}) => rect.top)) : Math.max(...rows.map(({rect}) => rect.top));
  rows.filter(({rect}) => Math.abs(rect.top - target) < 5).sort((a,b) => Math.abs(a.rect.left - from.left) - Math.abs(b.rect.left - from.left))[0].tile.focus();
});
const dropTargetAt = event => (event.target instanceof Element ? event.target : event.target?.parentElement)?.closest('[data-drop]');
for (const type of ['dragenter','dragover']) document.addEventListener(type,event => {
  if (!dragged) return;
  const target = dropTargetAt(event); markDropTarget(target);
  if (target) { event.preventDefault(); event.dataTransfer.dropEffect = target.dataset.drop === 'group' ? 'move' : 'copy'; }
});
document.addEventListener('drop',event => {
  if (!dragged) return;
  event.preventDefault(); // Otherwise Firefox may open the dropped link.
  const target = dropTargetAt(event); const {item,isNew} = dragged;
  endDrag();
  if (!target) return;
  const {drop,value} = target.dataset;
  if (drop === 'new-tag') askNewTag(item,isNew);
  else fileService(item,isNew,drop === 'group' ? {group:value} : {tags:[value]});
});
document.addEventListener('dragend',endDrag);
$('tagForm').onsubmit = event => {
  event.preventDefault();
  const known = allTags(links);
  const tags = tagsFor({tags:$('tagName').value + ','}).map(tag => known.find(name => name.toLocaleLowerCase('de') === tag.toLocaleLowerCase('de')) || tag);
  if (!tags.length) { $('tagError').textContent = t('Bitte einen Tag eingeben.'); $('tagError').hidden = false; return; }
  $('tagDialog').close(); showTags = true;
  fileService(tagTarget.item,tagTarget.isNew,{tags});
};
document.addEventListener('visibilitychange',() => { if (document.hidden) keepVisit(); else { startVisit(); if (reorderPending) { reorderPending = false; renderAll(); } pollDiscovery(); } });
window.addEventListener('storage',event => { if (event.key === STORAGE_KEY) pollDiscovery(); if (event.key === ACCENT_KEY) applyAccent(); if (event.key === THEME_KEY) applyTheme(); if (event.key === TILES_KEY) applyTileSize(); });
async function initialize() {
  let expected = false;
  try { expected = localStorage.getItem(LOGIN_KEY) === '1'; } catch {}
  try { login = await requestJson('/api/auth',{explain:true}); }
  catch (error) {
    if (error.status === 403) { showLock(null); $('lockText').textContent = error.message; return; } // Opened under a name the server does not know.
    if (expected) { showLock(null); return; }
  } // Unknown state: stay locked if a login was active.
  if (login.enabled && !login.allowed) { showLock(login); return; }
  rememberLogin(); delete document.documentElement.dataset.locked; renderLogin();
  try {
    const config = await requestJson('/api/config');
    if (Array.isArray(config.defaultLinks)) DEFAULT_LINKS = config.defaultLinks;
    intranetDomain = config.intranetDomain || '';
  } catch {
    try { const data = await requestJson('/discovered.json'); if (Array.isArray(data)) DEFAULT_LINKS = data; } catch {}
  }
  DEFAULT_LINKS = DEFAULT_LINKS.flatMap(item => { try { return [normalizeLink(item)]; } catch { return []; } });
  load(); startVisit(); renderAll(); pollDiscovery();
  // Start typing immediately; on touch devices this would open the keyboard.
  if (matchMedia('(hover:hover) and (pointer:fine)').matches && !document.querySelector('dialog[open]')) $('search').focus({preventScroll:true});
}
initialize();
