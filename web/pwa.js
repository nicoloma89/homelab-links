'use strict';
(() => {
  let deferredPrompt = earlyInstallPrompt; // Chrome may offer the installation before this script runs.
  let installed = false;
  const standalone = matchMedia('(display-mode: standalone)');
  const buttons = ['installAppButton','installTopButton'].map(id => document.getElementById(id));
  const hint = document.getElementById('pwaHint');
  function updateInstallUI() {
    const alreadyInstalled = installed || standalone.matches || navigator.standalone === true;
    const canInstall = !alreadyInstalled && window.isSecureContext && (typeof navigator.install === 'function' || deferredPrompt !== null);
    buttons.forEach(button => { button.hidden = !canInstall; });
    if (alreadyInstalled) hint.textContent = t('home.lab läuft bereits als App.');
    else if (!window.isSecureContext) hint.textContent = t('Für die App-Installation diese Startseite über eine vertrauenswürdige HTTPS-Adresse öffnen. Deine Sammlung kannst du bis dahin hier im Browser nutzen.');
    else if (canInstall) hint.textContent = t('Installiere home.lab mit eigenem Icon und ohne Browserleiste auf deinem Startbildschirm.');
    else hint.textContent = t('In Chrome: Menü ⋮ öffnen und „App installieren“ oder „Zum Startbildschirm hinzufügen“ wählen, sobald Chrome die Installation anbietet.');
  }
  async function installApp() {
    buttons.forEach(button => { button.disabled = true; });
    try {
      if (typeof navigator.install === 'function') {
        await navigator.install();
      } else if (deferredPrompt) {
        const prompt = deferredPrompt;
        deferredPrompt = null;
        updateInstallUI();
        await prompt.prompt();
        await prompt.userChoice;
      }
    } catch {
      hint.textContent = t('Die Installation wurde nicht abgeschlossen. Du kannst sie später erneut über das Chrome-Menü starten.');
    } finally {
      buttons.forEach(button => { button.disabled = false; });
      updateInstallUI();
    }
  }
  window.addEventListener('beforeinstallprompt', event => {
    event.preventDefault(); deferredPrompt = event; updateInstallUI();
  });
  window.addEventListener('appinstalled', () => {
    installed = true; deferredPrompt = null; updateInstallUI();
  });
  standalone.addEventListener('change', updateInstallUI);
  buttons.forEach(button => { button.onclick = installApp; });
  function updateConnection() { document.getElementById('connectivityBanner').hidden = navigator.onLine; }
  window.addEventListener('online',updateConnection);
  window.addEventListener('offline',updateConnection);
  updateConnection(); updateInstallUI();
  if (window.isSecureContext && 'serviceWorker' in navigator) {
    const register = () => {
      navigator.serviceWorker.register('/sw.js',{scope:'/',updateViaCache:'none'}).catch(error => {
        // SecurityError: the browser does not trust the certificate, as with the built-in self-signed one.
        hint.textContent = error.name === 'SecurityError' ? t('App-Installation und Offline-Start brauchen ein Zertifikat, dem dein Browser vertraut. Das eingebaute ist selbst signiert.') : t('Die Offline-Funktion konnte nicht eingerichtet werden. Bitte lade die Seite bei bestehender Verbindung neu.');
      });
    };
    if (document.readyState === 'complete') register(); else window.addEventListener('load',register);
  }
})();
