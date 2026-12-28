'use strict';
// Server settings in the settings dialog: network search and Node64. Uses the helpers from app.js.
(() => {
  const forms = {search:$('searchForm'),node64:$('node64Form')};
  function message(group, text='', failed=false) {
    const error = $(group + 'Error'), status = $(group + 'Status');
    error.textContent = failed ? text : ''; error.hidden = !failed;
    status.textContent = failed ? '' : text;
  }
  async function request(body) {
    let response;
    const options = body && {method:'POST',headers:{'X-Homelab-Request':'1','Content-Type':'application/json'},body:JSON.stringify(body)};
    try { response = await fetch('/api/settings',{...options,cache:'no-store',signal:AbortSignal.timeout(12000)}); }
    catch { throw new Error(t('Der Server ist nicht erreichbar.')); }
    const data = await response.json().catch(() => ({}));
    if (response.status === 401 && data.locked) lock();
    if (!response.ok) throw Object.assign(new Error(translateMessage(data.error) || t('Der Server hat die Änderung abgelehnt.')),{status:response.status});
    return data;
  }
  function fillSearch({search,changed}) {
    $('searchNetwork').value = search.network;
    $('searchInterval').value = search.interval / 60;
    $('searchDns').value = search.dns.split(',').filter(Boolean).join(', ');
    $('searchPorts').value = search.ports.split(',').join(', ');
    $('searchReset').hidden = !changed.search;
  }
  function fillNode64({node64,changed}) {
    $('node64Url').value = node64.url;
    $('node64Key').value = '';
    $('node64Key').placeholder = node64.hasKey ? t('Gespeichert. Nur zum Ändern ausfüllen.') : 'node64_…';
    $('node64Domain').value = node64.domain || 'lab';
    $('node64Fingerprint').value = node64.fingerprint;
    $('node64Reset').hidden = !changed.node64;
  }
  const fill = {search:fillSearch,node64:fillNode64};
  async function open() {
    message('search'); message('node64');
    try { const data = await request(); fillSearch(data); fillNode64(data); forms.search.hidden = forms.node64.hidden = false; }
    catch { forms.search.hidden = forms.node64.hidden = true; }
  }
  async function change(group, body, done) {
    message(group,group === 'node64' ? t('Verbindung wird geprüft…') : ''); forms[group].inert = true;
    try {
      let data;
      await withProof(async () => { data = await request(body); });
      fill[group](data);
      intranetDomain = data.node64.url ? data.node64.domain || 'lab' : '';
      message(group,done(data));
      pollDiscovery();
    } catch (error) { message(group,error.message,Boolean(error.message)); }
    finally { forms[group].inert = false; }
  }
  const searchDone = () => t('Gespeichert. Geänderte Werte gelten ab sofort.');
  const node64Done = data => data.node64.url ? t('Gespeichert. Node64 ist verbunden.') : t('Gespeichert. Node64 ist aus.');
  forms.search.onsubmit = event => {
    event.preventDefault();
    change('search',{search:{network:$('searchNetwork').value,interval:Math.round(Number($('searchInterval').value) * 60),dns:$('searchDns').value,ports:$('searchPorts').value}},searchDone);
  };
  forms.node64.onsubmit = event => {
    event.preventDefault();
    change('node64',{node64:{url:$('node64Url').value,key:$('node64Key').value,domain:$('node64Domain').value,fingerprint:$('node64Fingerprint').value}},node64Done);
  };
  $('searchReset').onclick = () => { if (confirm(t('Suchnetz, Abstand, DNS-Server und Ports wieder aus der Server-Konfiguration übernehmen?'))) change('search',{reset:'search'},searchDone); };
  $('node64Reset').onclick = () => { if (confirm(t('Den hier eingegebenen Node64-Zugang löschen und die Server-Konfiguration übernehmen?'))) change('node64',{reset:'node64'},() => t('Zurückgesetzt.')); };
  for (const id of ['settingsButton','mobileSettings']) $(id).addEventListener('click',open);
})();
