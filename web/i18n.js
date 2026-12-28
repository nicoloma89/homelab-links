'use strict';
// Switches the language. The translations are in languages/<code>.json, the list of languages in languages/list.js.
// The German text is the key; a text missing in a language appears in English, and one missing there too in German.
const LANGUAGE_KEY = 'homelab-language-v1';
const languageChoice = (() => { try { const value = localStorage.getItem(LANGUAGE_KEY); return Object.hasOwn(LANGUAGES,value) ? value : 'auto'; } catch { return 'auto'; } })();
const language = languageChoice === 'auto' ? browserLanguage() : languageChoice;
const LOCALE = language === 'de' ? 'de-DE' : sameLanguage(navigator.language,language) ? navigator.language : language === 'en' ? 'en-GB' : language;
const translation = {texts:{},server:{},suggestions:{}};
let serverPatterns = [];

function sameLanguage(a,b) { return String(a || '').toLowerCase().split('-')[0] === b.toLowerCase().split('-')[0]; }
// The exact variant first (pt-BR), then any variant of the same language, otherwise English.
function browserLanguage() {
  const wanted = navigator.language || '', codes = Object.keys(LANGUAGES);
  return codes.find(code => code.toLowerCase() === wanted.toLowerCase()) || codes.find(code => sameLanguage(wanted,code)) || 'en';
}
async function loadTranslation(code) {
  try {
    const response = await fetch(`/languages/${code}.json`,{signal:AbortSignal.timeout(8000)});
    return response.ok ? await response.json() : {};
  } catch { return {}; }
}
// Starts right away, while the rest of the page is still loading.
const translationFiles = language === 'de' ? [] : [...new Set(['en',language])].map(loadTranslation);

function fill(text, values) { return text.replace(/\{(\w+)\}/g,(match,key) => Object.hasOwn(values,key) ? values[key] : match); }
function translated(part, text) { return Object.hasOwn(translation[part],text) ? translation[part][text] : text; }
function t(text, values={}) { return fill(translated('texts',text),values); }
function translateMessage(message) {
  if (!message) return message;
  if (Object.hasOwn(translation.server,message)) return translation.server[message];
  for (const [pattern,text] of serverPatterns) { const found = pattern.exec(message); if (found) return fill(text,found.slice(1)); }
  return message;
}
// Names and tags the scanner suggests are translated before saving; what you saved is never changed.
function suggestedName(name) { return translated('suggestions',name); }
function translateSuggestion(service) {
  if (language === 'de' || !service || typeof service !== 'object') return service;
  return {...service,name:suggestedName(service.name),tags:typeof service.tags === 'string' ? service.tags.split(', ').map(suggestedName).join(', ') : service.tags};
}
// Runs before any names from the network are on the page.
function translatePage() {
  document.documentElement.lang = language;
  document.title = t(document.title);
  const texts = document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
  while (texts.nextNode()) { const node = texts.currentNode, text = node.nodeValue.trim(); if (Object.hasOwn(translation.texts,text)) node.nodeValue = node.nodeValue.replace(text,() => t(text)); }
  for (const node of document.body.querySelectorAll('[aria-label],[title],[placeholder]')) for (const name of ['aria-label','title','placeholder']) if (node.hasAttribute(name)) node.setAttribute(name,t(node.getAttribute(name)));
}
// The scripts of the page use t() from their first line on, so they start only once the translation is there.
async function startPage(...scripts) {
  // The later file wins; untranslated (empty) texts keep the English one.
  for (const file of await Promise.all(translationFiles)) for (const part of Object.keys(translation)) for (const [text,value] of Object.entries(file[part] || {})) if (value) translation[part][text] = value;
  serverPatterns = Object.entries(translation.server).filter(([text]) => text.includes('{0}')).map(([text,value]) => [new RegExp('^' + text.split(/\{\d\}/).map(part => part.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).join('(.*)') + '$','s'),value]);
  if (Object.keys(translation.texts).length) translatePage();
  delete document.documentElement.dataset.translating;
  for (const src of scripts) { const script = document.createElement('script'); script.src = src; script.async = false; document.body.append(script); }
}
if (language !== 'de') {
  document.documentElement.dataset.translating = ''; // Hides the German texts until then.
  // Only these two manifests exist; the name of the installed app is English in all other languages.
  document.querySelector('link[rel=manifest]').href = '/manifest.en.webmanifest';
}
