'use strict';

const $ = id => document.getElementById(id);
const STORAGE_KEY = 'homelab-links-v4';
const IGNORED_KEY = 'homelab-discovery-ignored-v1';
const GROUPS = ['Geschäftlich', 'Privat', 'Netzwerk', 'Infra', 'Smart Home', 'Kameras', 'Sonstiges'];
const LEGACY_GROUP = { Router:'Netzwerk', Proxy:'Netzwerk', 'Proxy (.155)':'Netzwerk', Apps:'Geschäftlich', Docker:'Geschäftlich', 'Server (.156)':'Geschäftlich', Dokumente:'Geschäftlich', Proxmox:'Infra', Storage:'Infra' };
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
  globe:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0 M3 12h18 M12 3c5 5 5 13 0 18-5-5-5-13 0-18',
};
let DEFAULT_LINKS = [];
let links = [];
let ignored = new Set();
const launchView = new URLSearchParams(location.search).get('view');
let view = ['favorites','discover'].includes(launchView) ? launchView : 'dashboard';
let activeGroup = 'Alle';
let activeSubgroup = '';
let activeTag = '';
let layout = 'grid';
let discovery = {services:[], scanning:false, lastScan:null, network:'', interval:300};
let backendAvailable = false;
let fallbackMode = false;
let pollTimer;
let toastTimer;
let hasPolled = false;
let renderSignature = '';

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
  if (!input) throw new Error('Bitte eine Adresse eingeben.');
  if (!/^https?:\/\//i.test(input)) {
    // Host:port is an address, not a URL scheme.
    if (/^[a-z][a-z\d+.-]*:/i.test(input) && !/^[\w.-]+:\d+(?:[/?#]|$)/.test(input)) throw new Error('Nur HTTP- und HTTPS-Adressen sind erlaubt.');
    const host = input.split(/[/:]/)[0];
    const local = /^(localhost|\d{1,3}(?:\.\d{1,3}){3})$/i.test(host) || !host.includes('.') || /\.(local|lan|lab|box)$/i.test(host);
    input = (local ? 'http://' : 'https://') + input;
  }
  let url;
  try { url = new URL(input); } catch { throw new Error('Bitte eine gültige Adresse mit IP oder Hostnamen eingeben.'); }
  if (!['http:','https:'].includes(url.protocol) || !url.hostname || url.username || url.password) throw new Error('Bitte eine HTTP- oder HTTPS-Adresse ohne Zugangsdaten verwenden.');
  return url.href;
}
function originKey(value) { try { return new URL(value).origin; } catch { return ''; } }
function normalizeLink(item) {
  if (!item || typeof item !== 'object' || Array.isArray(item)) throw new Error('Ungültiger Diensteintrag.');
  const name = String(item.name || '').trim().slice(0,80);
  if (!name) throw new Error('Jeder Dienst braucht einen Namen.');
  const group = String(item.group || 'Sonstiges').trim().slice(0,40) || 'Sonstiges';
  return {id:String(item.id || newId()), name, url:normalizeUrl(item.url), group:LEGACY_GROUP[group] || group, subgroup:String(item.subgroup || '').trim().slice(0,60), emoji:String(item.emoji || '🔗').slice(0,16), description:String(item.description || '').slice(0,180), tags:(Array.isArray(item.tags) ? item.tags.join(', ') : String(item.tags || '')).slice(0,180), favorite:item.favorite === true};
}
function toast(message, error=false) {
  clearTimeout(toastTimer);
  $('toast').textContent = message;
  $('toast').className = 'toast' + (error ? ' error' : '');
  $('toast').hidden = false;
  toastTimer = setTimeout(() => { $('toast').hidden = true; }, error ? 8000 : 3600);
}
function writeStorage(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); return true; }
  catch { toast('Speichern im Browser nicht möglich. Bitte die Sammlung als JSON sichern.', true); return false; }
}
function save() { const persisted = writeStorage(STORAGE_KEY, links); renderAll(); return persisted; }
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
  if (!found) {
    links = DEFAULT_LINKS.map(normalizeLink);
    if (links.length) writeStorage(STORAGE_KEY,links);
  }
  try { const data = JSON.parse(localStorage.getItem(IGNORED_KEY) || '[]'); if (Array.isArray(data)) ignored = new Set(data.filter(x => typeof x === 'string')); } catch {}
  try { layout = localStorage.getItem('homelab-layout') === 'list' ? 'list' : 'grid'; } catch {}
}
function groupOrder(a,b) { const i = GROUPS.indexOf(a), j = GROUPS.indexOf(b); return (i < 0 ? 99 : i) - (j < 0 ? 99 : j) || a.localeCompare(b,'de'); }
function groupsFor(items) { return [...new Set(items.map(item => item.group))].sort(groupOrder); }
function groupIcon(group) { return ({'Geschäftlich':'briefcase','Privat':'home','Netzwerk':'network','Infra':'server','Smart Home':'plug','Kameras':'camera'})[group] || 'folder'; }
function matchesSearch(item) {
  const words = $('search').value.toLocaleLowerCase('de').trim().split(/\s+/).filter(Boolean);
  const haystack = [item.name,item.url,item.group,item.subgroup,item.description,item.tags,item.hostname,item.kind].join(' ').toLocaleLowerCase('de');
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
    button.type = 'button'; button.title = 'Nach Tag „' + tag + '“ filtern';
    button.setAttribute('aria-label','Nach Tag ' + tag + ' filtern');
    button.setAttribute('aria-pressed',String(selected));
    button.onclick = () => toggleTag(tag); row.append(button);
  }
  return row;
}
function serviceSymbol(item) {
  const known = {'🐳':'box','📄':'document','🤖':'bot','⚡':'workflow','📶':'network','🛡️':'shield','🔀':'network','🖥️':'server','💾':'server','🗄️':'server','🔌':'plug','📹':'camera','📊':'chart','🌐':'globe','🔗':'globe','🏠':'home','💡':'plug','☁️':'server','💬':'bot'};
  const span = el('span','service-icon ' + tone(item));
  if (known[item.emoji]) span.append(icon(known[item.emoji])); else span.textContent = item.emoji;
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
function pendingServices() { const saved = existingOrigins(); return discovery.services.filter(item => item.online !== false && isUseful(item) && !saved.has(originKey(item.url)) && !ignored.has(originKey(item.url))); }
function shortAddress(url) { try { const parsed = new URL(url); return parsed.host + (parsed.pathname === '/' ? '' : parsed.pathname); } catch { return url; } }
function tone(item) {
  const name = item.name.toLowerCase();
  if (/paperless|paper|dokument/.test(name)) return 'tone-amber';
  if (/portainer|docker|proxmox|pbs/.test(name)) return 'tone-blue';
  if (/n8n|ai|ki/.test(name)) return 'tone-violet';
  if (/cam|frigate/.test(name)) return 'tone-rose';
  return 'tone-green';
}
function statusFor(item) {
  if (!backendAvailable || !discovery.lastScan) return {type:'',text:fallbackMode ? 'Scan-Datei' : 'Nicht geprüft'};
  const service = discovery.services.find(s => originKey(s.url) === originKey(item.url));
  if (!service) {
    const url = new URL(item.url);
    const port = Number(url.port || (url.protocol === 'https:' ? 443 : 80));
    const scanned = discovery.ports?.includes(port) && ipv4InNetwork(url.hostname, discovery.network);
    return {type:scanned ? 'offline' : '',text:scanned ? 'Nicht gefunden' : 'Nicht geprüft'};
  }
  if (!service.online) return {type:'offline',text:'Nicht erreichbar'};
  if (service.httpStatus >= 400) return {type:'error',text:'HTTP ' + service.httpStatus};
  const age = Date.now() - new Date(discovery.lastScan).getTime();
  return age > discovery.interval * 2000 ? {type:'',text:'Zuletzt erreichbar'} : {type:'online',text:'Erreichbar'};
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
  const node = el('span','status ' + info.type);
  node.append(el('span','status-dot'),document.createTextNode(info.text));
  node.title = discovery.lastScan ? 'Letzte Prüfung: ' + new Date(discovery.lastScan).toLocaleString('de-DE') + '. Die Prüfung gilt für Host und Port.' : 'Noch kein bestätigter Netzwerkscan.';
  return node;
}
function buildCard(item) {
  const card = el('article','service-card');
  const anchor = el('a','service-link');
  anchor.href = item.url; anchor.target = '_blank'; anchor.rel = 'noopener noreferrer';
  anchor.title = item.name + '\n' + item.url + (item.description ? '\n' + item.description : '');
  const top = el('div','card-top');
  const title = el('div','card-titles');
  title.append(el('h3','card-name',item.name),el('span','card-type',[item.group,item.subgroup].filter(Boolean).join(' / ')));
  top.append(serviceSymbol(item),title);
  anchor.append(top);
  if (item.description) anchor.append(el('p','card-description',item.description));
  anchor.append(buildAddress(item.url));
  const bottom = el('div','card-bottom');
  bottom.append(statusElement(item));
  anchor.append(bottom);
  const actions = el('div','card-actions');
  const favorite = iconButton('star',item.favorite ? item.name + ' aus Favoriten entfernen' : item.name + ' als Favorit merken',() => { item.favorite = !item.favorite; save(); },'favorite-button' + (item.favorite ? ' is-favorite' : ''));
  favorite.setAttribute('aria-pressed',String(item.favorite));
  actions.append(favorite,iconButton('more',item.name + ' bearbeiten',() => openEditor(item)));
  card.append(anchor,actions);
  if (tagsFor(item).length) card.append(buildTags(item));
  return card;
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
  const titles = {dashboard:'Übersicht',discover:'Entdecken',favorites:'Favoriten'};
  $('breadcrumbView').textContent = titles[view];
  document.querySelectorAll('[data-view]').forEach(button => {
    const active = button.dataset.view === view && activeGroup === 'Alle';
    button.classList.toggle('active',active);
    if (active) button.setAttribute('aria-current','page'); else button.removeAttribute('aria-current');
  });
  const groups = groupsFor(links);
  $('groupNav').replaceChildren();
  for (const group of groups) {
    const button = el('button','nav-item group-nav-button' + (group === activeGroup && !activeSubgroup && view !== 'discover' ? ' active' : ''));
    button.append(icon(groupIcon(group)),el('span','',group),el('span','count',String(links.filter(l => l.group === group).length)));
    button.onclick = () => switchView('dashboard',group);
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
  $('groupList').replaceChildren(...list.map(group => { const option = el('option'); option.value = group; return option; }));
}
function renderFilters() {
  const items = view === 'discover' ? discovery.services : links.filter(item => view !== 'favorites' || item.favorite);
  const availableGroups = ['Alle',...groupsFor(items)];
  if (!availableGroups.includes(activeGroup)) activeGroup = 'Alle';
  $('groupChips').replaceChildren();
  for (const group of availableGroups) {
    const button = el('button','chip' + (group === activeGroup ? ' active' : ''),group);
    button.type = 'button';
    button.setAttribute('aria-pressed',String(group === activeGroup));
    const count = items.filter(item => group === 'Alle' || item.group === group).length;
    button.append(el('span','chip-count',String(count)));
    button.onclick = () => { activeGroup = group; activeSubgroup = ''; activeTag = ''; renderAll(); };
    $('groupChips').append(button);
  }
  const scoped = items.filter(item => activeGroup === 'Alle' || item.group === activeGroup);
  const subgroups = [...new Set(scoped.map(item => item.subgroup).filter(Boolean))].sort((a,b) => a.localeCompare(b,'de'));
  if (activeGroup === 'Alle' || !subgroups.includes(activeSubgroup)) activeSubgroup = '';
  $('subgroupFilters').replaceChildren();
  $('subgroupFilters').hidden = activeGroup === 'Alle' || !subgroups.length;
  if (!$('subgroupFilters').hidden) {
    for (const subgroup of ['',...subgroups]) {
      const button = el('button','chip subgroup-chip' + (subgroup === activeSubgroup ? ' active' : ''),subgroup || 'Alle Untergruppen');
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
  $('tagFilterRow').hidden = !tags.size;
  if (tags.size) {
    const clear = el('button','chip' + (!activeTag ? ' active' : ''),'Alle Tags');
    clear.setAttribute('aria-pressed',String(!activeTag)); clear.onclick = () => { activeTag = ''; renderAll(); };
    $('tagFilters').append(clear);
    for (const {name,count} of [...tags.values()].sort((a,b) => a.name.localeCompare(b.name,'de'))) {
      const button = el('button','chip' + (name.toLocaleLowerCase('de') === activeTag.toLocaleLowerCase('de') ? ' active' : ''),'#' + name);
      button.setAttribute('aria-pressed',String(name.toLocaleLowerCase('de') === activeTag.toLocaleLowerCase('de')));
      button.append(el('span','chip-count',String(count))); button.onclick = () => toggleTag(name);
      $('tagFilters').append(button);
    }
  }
  if (activeTag && !tags.has(activeTag.toLocaleLowerCase('de'))) {
    const clear = el('button','chip active','Filter löschen: #' + activeTag);
    clear.onclick = () => { activeTag = ''; renderAll(); }; $('tagFilters').append(clear); $('tagFilterRow').hidden = false;
  }
  $('ignoredControl').hidden = view !== 'discover';
  $('gridView').disabled = view === 'discover'; $('listView').disabled = view === 'discover';
  $('gridView').classList.toggle('active',layout === 'grid'); $('listView').classList.toggle('active',layout === 'list');
  $('gridView').setAttribute('aria-pressed',String(layout === 'grid')); $('listView').setAttribute('aria-pressed',String(layout === 'list'));
}
function renderSaved() {
  const all = links.filter(item => view !== 'favorites' || item.favorite);
  const list = all.filter(item => matchesFilters(item));
  const found = view === 'dashboard' && $('search').value.trim() ? pendingServices().filter(item => matchesFilters(item)) : [];
  $('resultCount').textContent = String(list.length + found.length);
  $('content').replaceChildren();
  if (!list.length && !found.length) {
    const searching = $('search').value || activeGroup !== 'Alle' || activeTag;
    $('content').append(emptyState(searching ? 'Hier gibt es noch keinen Treffer.' : view === 'favorites' ? 'Deine wichtigsten Dienste zuerst.' : 'Dein Homelab beginnt hier.',searching ? 'Versuche einen anderen Namen, eine IP oder ein Stichwort. Weitere Weboberflächen findest du unter Entdecken.' : view === 'favorites' ? 'Markiere einen Dienst mit dem Stern, um ihn hier schnell wiederzufinden.' : 'Entdecke Weboberflächen im Netzwerk oder lege deinen ersten Dienst an.',searching ? 'search' : view === 'favorites' ? 'star' : 'layers','Netzwerk entdecken',() => switchView('discover')));
    return;
  }
  for (const group of groupsFor(list)) {
    const section = el('section','service-group');
    const groupItems = list.filter(item => item.group === group);
    const heading = el('div','group-heading');
    heading.append(icon(groupIcon(group)),el('h3','',group),el('span','group-total',String(groupItems.length)));
    section.append(heading);
    const subgroups = [...new Set(groupItems.map(item => item.subgroup))].sort((a,b) => a.localeCompare(b,'de'));
    for (const subgroup of subgroups) {
      const subgroupItems = groupItems.filter(item => item.subgroup === subgroup);
      const nested = el('div','service-subgroup');
      if (subgroup || subgroups.length > 1) {
        const label = el('div','subgroup-heading');
        label.append(el('h4','',subgroup || 'Ohne Untergruppe'),el('span','',String(subgroupItems.length)));
        nested.append(label);
      }
      const grid = el('div', layout === 'list' ? 'service-list' : 'service-grid');
      subgroupItems.forEach(item => grid.append(buildCard(item)));
      nested.append(grid); section.append(nested);
    }
    $('content').append(section);
  }
  if (found.length) {
    const section = el('section','service-group');
    const heading = el('div','group-heading');
    heading.append(icon('radar'),el('h3','','Im Netzwerk gefunden'),el('span','group-total',String(found.length)));
    const rows = el('div','discovery-list');
    found.forEach(item => rows.append(buildDiscoveryRow(item)));
    section.append(heading,rows); $('content').append(section);
  }
}
function quickAdd(item) {
  if (existingOrigins().has(originKey(item.url))) return;
  const entry = normalizeLink({...item,id:newId(),favorite:false});
  links.push(entry);
  if (save()) toast(entry.name + ' hinzugefügt. Über ⋯ kannst du Name und Stichwörter anpassen.');
}
function renderDiscovery() {
  const saved = existingOrigins();
  const list = discovery.services.filter(item => item.online !== false && (isUseful(item) || saved.has(originKey(item.url))) && ($('showIgnored').checked || !ignored.has(originKey(item.url))) && matchesFilters(item));
  list.sort((a,b) => Number(saved.has(originKey(a.url))) - Number(saved.has(originKey(b.url))) || a.name.localeCompare(b.name,'de'));
  $('resultCount').textContent = String(list.length);
  $('content').replaceChildren();
  if (!list.length) {
    const searching = $('search').value || activeGroup !== 'Alle' || activeTag;
    $('content').append(emptyState(searching ? 'Keine passenden Weboberflächen.' : discovery.scanning ? 'Wir sehen uns im Netzwerk um.' : !backendAvailable ? 'Die Netzwerksuche ist nicht verbunden.' : 'Noch keine neuen Weboberflächen.',searching ? 'Versuche einen anderen Suchbegriff oder Bereich.' : discovery.scanning ? 'Die Suche prüft IPs und Ports. Die Ergebnisse erscheinen nach Abschluss automatisch hier.' : !backendAvailable ? 'Starte das Projekt mit ./start.sh, damit die automatische Suche verfügbar ist.' : 'Du kannst erneut suchen oder einen Dienst mit seiner Adresse manuell anlegen.','radar',discovery.scanning ? null : 'Dienst manuell hinzufügen',discovery.scanning ? null : () => openEditor()));
    return;
  }
  const rows = el('div','discovery-list');
  list.forEach(item => rows.append(buildDiscoveryRow(item, saved)));
  $('content').append(rows);
}
function buildDiscoveryRow(item, saved=existingOrigins()) {
    const origin = originKey(item.url);
    const row = el('article','discovery-row');
    row.append(serviceSymbol(item));
    const details = el('div','discovery-details');
    const heading = el('div','discovery-name');
    heading.append(el('h3','',item.name),el('span','kind-tag',item.kind || 'Weboberfläche'));
    const meta = el('div','discovery-meta');
    meta.append(el('code','',shortAddress(item.url)));
    if (item.hostname) meta.append(el('span','discovery-hostname',item.hostname));
    meta.append(statusElement(item));
    details.append(heading,meta);
    const actions = el('div','discovery-actions');
    const open = el('a','button secondary','Öffnen');
    open.href = item.url; open.target = '_blank'; open.rel = 'noopener noreferrer'; open.setAttribute('aria-label', item.name + ' öffnen');
    actions.append(open);
    if (saved.has(origin)) {
      const label = el('span','added-label'); label.append(icon('check'),document.createTextNode('Gespeichert')); actions.append(label);
    } else {
      const add = el('button','button primary'); add.append(icon('plus'),document.createTextNode('Hinzufügen')); add.setAttribute('aria-label',item.name + ' hinzufügen'); add.onclick = () => quickAdd(item); actions.append(add);
      const hide = iconButton(ignored.has(origin) ? 'eye' : 'close',item.name + (ignored.has(origin) ? ' wieder anzeigen' : ' ausblenden'),() => { if (ignored.has(origin)) ignored.delete(origin); else ignored.add(origin); writeStorage(IGNORED_KEY,[...ignored]); renderAll(); });
      actions.append(hide);
    }
    row.append(details,actions); return row;
}
function renderContent() { if (view === 'discover') renderDiscovery(); else renderSaved(); }
function renderAll() {
  renderFilters(); renderNavigation();
  const title = view === 'discover' ? 'Im Netzwerk entdeckt' : view === 'favorites' ? 'Deine Favoriten' : 'Dein Homelab';
  $('pageTitle').replaceChildren(document.createTextNode(title),el('span','','.'));
  $('pageSubtitle').textContent = view === 'discover' ? 'Weboberflächen finden. Mit einem Klick merken.' : view === 'favorites' ? 'Die wichtigsten Dienste, einen Klick entfernt.' : 'Weniger IPs merken. Mehr direkt öffnen.';
  const label = view === 'discover' ? 'Gefundene Weboberflächen' : view === 'favorites' ? 'Deine Favoriten' : activeGroup === 'Alle' ? 'Deine Dienste' : [activeGroup,activeSubgroup].filter(Boolean).join(' / ');
  $('sectionTitle').replaceChildren(document.createTextNode(label + ' '),el('span'));
  $('sectionTitle').lastChild.id = 'resultCount';
  $('sectionDescription').textContent = view === 'discover' ? fallbackMode ? 'Aus der Scan-Datei · aktuell nicht live geprüft.' : 'Neue Funde zuerst. Name und IP bleiben sichtbar.' : view === 'favorites' ? 'Alles Wichtige im schnellen Zugriff.' : 'Alles, was du regelmäßig brauchst.';
  renderStatus(); renderContent();
}
function renderStatus() {
  const pending = pendingServices().length;
  const verified = backendAvailable && Boolean(discovery.lastScan);
  const reachable = discovery.services.filter(s => s.online !== false && isUseful(s));
  $('savedCount').textContent = links.length;
  $('groupCount').textContent = groupsFor(links).length + ' Bereiche';
  $('onlineCount').textContent = verified ? reachable.length : '–';
  $('onlineNote').textContent = verified ? new Set(reachable.map(s => s.ip)).size + ' Geräte' : fallbackMode ? 'Scan-Datei' : 'Noch nicht geprüft';
  $('newCount').textContent = verified || fallbackMode ? pending : '–';
  $('discoveryBadge').textContent = pending; $('discoveryBadge').hidden = !pending;
  $('bannerCount').textContent = pending; $('bannerCount').hidden = !pending;
  $('sidebarNetwork').textContent = discovery.network;
  $('discoveryBanner').classList.toggle('scanning',discovery.scanning);
  $('scanButton').disabled = discovery.scanning;
  $('scanButton').classList.toggle('is-spinning',discovery.scanning);
  $('scanProgress').hidden = !discovery.scanning;
  $('scanProgressBar').style.width = Math.max(2,discovery.checked / (discovery.total || 1) * 100) + '%';
  $('scanButtonText').textContent = discovery.scanning ? 'Suche läuft…' : 'Jetzt suchen';
  const interval = Math.round(discovery.interval / 60);
  if (!backendAvailable && hasPolled) {
    $('bannerTitle').textContent = 'Die Netzwerksuche ist nicht verbunden.';
    $('bannerDescription').textContent = fallbackMode ? 'Die letzte Scan-Datei ist verfügbar. Für neue Funde muss der Suchdienst laufen.' : 'Deine gespeicherten Dienste sind verfügbar. Der Suchdienst ist gerade nicht erreichbar.';
    $('scanTimestamp').textContent = 'Scan nicht verfügbar';
    $('footerScan').textContent = 'Netzwerksuche nicht verbunden';
  } else if (discovery.error) {
    $('bannerTitle').textContent = 'Die letzte Suche konnte nicht abgeschlossen werden.';
    $('bannerDescription').textContent = discovery.error;
    $('scanTimestamp').textContent = 'Scan fehlgeschlagen';
    $('footerScan').textContent = 'Erneute Suche wird geplant';
  } else if (discovery.scanning) {
    $('bannerTitle').textContent = 'Dein Netzwerk wird durchsucht.';
    $('bannerDescription').textContent = discovery.network + ' · Wir suchen erreichbare Weboberflächen für deine Sammlung.';
    $('scanTimestamp').textContent = Math.round(discovery.checked / (discovery.total || 1) * 100) + ' % geprüft';
    $('footerScan').textContent = 'Netzwerksuche läuft';
  } else if (verified) {
    $('bannerTitle').textContent = pending ? pending + (pending === 1 ? ' Weboberfläche wartet auf dich.' : ' Weboberflächen warten auf dich.') : 'Dein Netzwerk ist auf dem neuesten Stand.';
    $('bannerDescription').textContent = pending ? 'Ein neuer ESP, eine Kamera oder ein Projekt? Schau dir die Funde an und füge sie direkt hinzu.' : 'Neue Geräte werden regelmäßig gesucht und erscheinen hier als Vorschläge.';
    const when = new Date(discovery.lastScan);
    $('scanTimestamp').textContent = 'Letzter Scan ' + when.toLocaleTimeString('de-DE',{hour:'2-digit',minute:'2-digit'});
    $('scanTimestamp').title = when.toLocaleString('de-DE');
    $('footerScan').textContent = 'Automatische Suche · alle ' + interval + ' Min.';
  }
  $('settingsScan').textContent = backendAvailable ? 'Suchnetz: ' + discovery.network + ' · Alle ' + interval + ' Minuten · ' + (discovery.ports?.length || 0) + ' Web-Ports. Die Suche läuft auf dem Server weiter, auch wenn dieses Dashboard geschlossen ist.' : 'Die automatische Suche ist nicht erreichbar. Bitte den Suchdienst mit ./start.sh starten.';
}
function openEditor(item=null) {
  $('linkForm').reset(); $('formError').hidden = true;
  $('editTitle').textContent = item ? 'Dienst bearbeiten' : 'Dienst hinzufügen';
  $('linkId').value = item?.id || '';
  $('linkName').value = item?.name || '';
  $('linkUrl').value = item?.url || '';
  $('linkGroup').value = item?.group || (activeGroup === 'Alle' ? 'Sonstiges' : activeGroup);
  $('linkSubgroup').value = item?.subgroup || activeSubgroup;
  refreshSubgroups();
  $('linkEmoji').value = item?.emoji || '🔗';
  $('linkDescription').value = item?.description || '';
  $('linkTags').value = item?.tags || '';
  $('linkFavorite').checked = Boolean(item?.favorite);
  $('deleteButton').hidden = !item;
  $('editDialog').showModal();
  $('linkName').focus();
}
function refreshSubgroups() {
  const group = $('linkGroup').value.trim();
  const values = [...new Set(links.filter(item => item.group === group && item.subgroup).map(item => item.subgroup))].sort((a,b) => a.localeCompare(b,'de'));
  $('subgroupList').replaceChildren(...values.map(value => { const option = el('option'); option.value = value; return option; }));
}
async function requestJson(path, options={}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(),6000);
  try {
    const response = await fetch(path,{...options,cache:'no-store',signal:controller.signal});
    if (!response.ok) throw new Error('HTTP ' + response.status);
    return await response.json();
  } finally { clearTimeout(timer); }
}
function acceptDiscovery(data) {
  if (!data || !Array.isArray(data.services) || typeof data.network !== 'string') throw new Error('Ungültige Suchantwort.');
  const services = [];
  for (const service of data.services) { try { services.push({...service,...normalizeLink(service)}); } catch {} }
  discovery = {...data,services,interval:Number(data.interval) || 300};
  backendAvailable = true; fallbackMode = false;
}
async function pollDiscovery() {
  clearTimeout(pollTimer);
  try { acceptDiscovery(await requestJson('/api/discovery')); }
  catch {
    backendAvailable = false; discovery.scanning = false;
    if (!hasPolled) {
      try {
        const data = await requestJson('/discovered.json');
        if (Array.isArray(data)) {
          discovery.services = data.flatMap(item => { try { return [{...item,...normalizeLink(item),online:true}]; } catch { return []; } });
          fallbackMode = true;
        }
      } catch {}
    }
  }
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
  } catch { toast('Die Suche ist nicht erreichbar. Bitte den Suchdienst auf dem Server starten.',true); $('scanButton').disabled = false; }
}

// All untrusted device names and imported text are inserted with textContent.
document.querySelectorAll('[data-icon]').forEach(node => node.append(icon(node.dataset.icon)));
document.querySelectorAll('[data-view]').forEach(button => { button.onclick = () => switchView(button.dataset.view); });
document.querySelectorAll('[data-close]').forEach(button => { button.onclick = () => $(button.dataset.close).close(); });
document.querySelectorAll('dialog').forEach(dialog => dialog.addEventListener('click',event => { if (event.target === dialog) { const rect = dialog.getBoundingClientRect(); if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close(); } }));
$('addButton').onclick = () => openEditor();
$('reviewButton').onclick = $('newStatButton').onclick = () => switchView('discover');
$('settingsButton').onclick = $('mobileSettings').onclick = () => $('settingsDialog').showModal();
$('scanButton').onclick = startScan;
$('search').oninput = renderContent;
$('linkGroup').oninput = refreshSubgroups;
$('showIgnored').onchange = renderContent;
for (const mode of ['grid','list']) $(mode + 'View').onclick = () => { layout = mode; try { localStorage.setItem('homelab-layout',mode); } catch {} renderAll(); };
$('linkForm').onsubmit = event => {
  event.preventDefault();
  try {
    const entry = normalizeLink({id:$('linkId').value || newId(),name:$('linkName').value,url:$('linkUrl').value,group:$('linkGroup').value,subgroup:$('linkSubgroup').value,emoji:$('linkEmoji').value,description:$('linkDescription').value,tags:$('linkTags').value,favorite:$('linkFavorite').checked});
    const duplicate = links.find(item => item.id !== entry.id && item.url === entry.url);
    if (duplicate) throw new Error('Diese Adresse ist bereits als „' + duplicate.name + '“ gespeichert.');
    const index = links.findIndex(item => item.id === entry.id);
    if (index >= 0) links[index] = entry; else links.push(entry);
    const persisted = save(); $('editDialog').close(); if (persisted) toast(entry.name + ' gespeichert.');
  } catch (error) { $('formError').textContent = error.message; $('formError').hidden = false; }
};
$('deleteButton').onclick = () => {
  const item = links.find(link => link.id === $('linkId').value);
  if (item && confirm('„' + item.name + '“ aus deiner Sammlung entfernen?')) { links = links.filter(link => link.id !== item.id); const persisted = save(); $('editDialog').close(); if (persisted) toast(item.name + ' entfernt.'); }
};
$('exportButton').onclick = () => {
  const url = URL.createObjectURL(new Blob([JSON.stringify(links,null,2)],{type:'application/json'}));
  const anchor = el('a'); anchor.href = url; anchor.download = 'homelab-links.json'; anchor.click(); setTimeout(() => URL.revokeObjectURL(url),2000);
  toast('Deine Sammlung wird exportiert.');
};
$('importButton').onclick = () => $('importFile').click();
$('importFile').onchange = async event => {
  const file = event.target.files?.[0]; event.target.value = ''; if (!file) return;
  try {
    if (file.size > 2 * 1024 * 1024) throw new Error('Die Datei ist zu groß (maximal 2 MB).');
    const data = JSON.parse(await file.text());
    if (!Array.isArray(data) || data.length > 2000) throw new Error('Bitte eine JSON-Liste mit maximal 2000 Diensten importieren.');
    const entries = data.map(normalizeLink).map(item => ({...item,id:newId()}));
    if (!confirm('Deine aktuelle Sammlung durch ' + entries.length + ' importierte Dienste ersetzen?')) return;
    links = entries; activeGroup = 'Alle'; activeSubgroup = ''; activeTag = '';
    const persisted = save(); $('settingsDialog').close(); if (persisted) toast(entries.length + ' Dienste importiert.');
  } catch (error) { toast('Import fehlgeschlagen: ' + error.message,true); }
};
$('restoreIgnored').onclick = () => { ignored.clear(); const persisted = writeStorage(IGNORED_KEY,[]); renderAll(); if (persisted) toast('Alle Funde werden wieder angezeigt.'); };
$('resetButton').onclick = () => { if (confirm('Deine Sammlung durch die Standardliste ersetzen? Exportiere sie vorher, wenn du sie behalten möchtest.')) { links = DEFAULT_LINKS.map(normalizeLink); activeGroup = 'Alle'; activeSubgroup = ''; activeTag = ''; const persisted = save(); $('settingsDialog').close(); if (persisted) toast('Standardliste geladen.'); } };
document.addEventListener('keydown',event => { if (event.key === '/' && !event.ctrlKey && !event.metaKey && !document.querySelector('dialog[open]') && !['INPUT','TEXTAREA'].includes(document.activeElement.tagName)) { event.preventDefault(); $('search').focus(); } });
document.addEventListener('visibilitychange',() => { if (!document.hidden) pollDiscovery(); });
window.addEventListener('storage',event => { if ([STORAGE_KEY,IGNORED_KEY].includes(event.key)) { load(); renderAll(); } });
$('dateLabel').textContent = new Date().toLocaleDateString('de-DE',{weekday:'long',day:'numeric',month:'long'}).toLocaleUpperCase('de');
async function initialize() {
  try {
    const config = await requestJson('/api/config');
    if (Array.isArray(config.defaultLinks)) DEFAULT_LINKS = config.defaultLinks;
  } catch {
    try { const data = await requestJson('/discovered.json'); if (Array.isArray(data)) DEFAULT_LINKS = data; } catch {}
  }
  DEFAULT_LINKS = DEFAULT_LINKS.flatMap(item => { try { return [normalizeLink(item)]; } catch { return []; } });
  load(); renderAll(); pollDiscovery();
}
initialize();
