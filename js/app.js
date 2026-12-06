/* Hitachi Province map
 * - Base artwork: pre-rendered tiles in map/tiles (zoomable, crisp to 4x)
 * - Districts:    vector layer from map/districts.json, colourable by the admin
 * - Pins:         drawn with the asset pack (assets/map-assets-sprite.svg)
 * - Data:         roleplay_map_export.json  (pins + district colours)
 */
(() => {
  'use strict';

  // ------------------------------------------------------------------ settings
  const DATA_FILE      = 'roleplay_map_export.json';
  const DISTRICTS_FILE = 'map/districts.json';
  const SPRITE_FILE    = 'assets/map-assets-sprite.svg';
  const TYPES_FILE     = 'assets/asset-types.json';
  const TILE_URL       = 'map/tiles/{z}/{x}/{y}.webp';
  const LABELS_FILE    = 'map/labels.svg';
  const ADMIN_PASSWORD = 'iksdehitachi';      // NOTE: visible to anyone who reads this file
  const DRAFT_KEY      = 'hitachi-map-draft-v3';

  // Saving straight to GitHub. For a site at <owner>.github.io the repo is worked out automatically.
  const GITHUB_KEY     = 'hitachi-map-github';
  const GITHUB_DEFAULT = (() => {
    const host = location.hostname;
    if (host.endsWith('.github.io')) {
      const owner = host.split('.')[0];
      const first = location.pathname.split('/').filter(Boolean)[0];
      // user site (owner.github.io) vs project site (owner.github.io/repo/)
      const repo = first && !first.includes('.') ? first : host;
      return { repo: `${owner}/${repo}`, branch: 'main' };
    }
    return { repo: 'hitachiprovince/hitachiprovince.github.io', branch: 'main' };
  })();

  // Map geometry. Coordinates are the same as the old site: lng = x, lat = 1572 - y.
  const MAP_W = 1095, MAP_H = 1572, MARGIN = 56;   // MARGIN = paper frame around the map
  const MAP_BOUNDS    = L.latLngBounds([0, 0], [MAP_H, MAP_W]);
  const CANVAS_BOUNDS = L.latLngBounds([-MARGIN, -MARGIN], [MAP_H + MARGIN, MAP_W + MARGIN]);
  const CRS = L.extend({}, L.CRS.Simple, {
    transformation: new L.Transformation(1, MARGIN, -1, MAP_H + MARGIN),
  });

  const CATEGORIES = [
    ['settlements', 'Settlements'], ['military', 'Military'], ['rebels', 'Rebels'],
    ['nature', 'Nature'], ['water', 'Water'], ['text', 'Text only'],
  ];
  const SWATCHES = ['#b5452c', '#3f5e86', '#6d7a3c', '#c79a3a', '#6b4a7a', '#2e2418',
                    '#d07a4a', '#5f8fa0', '#9fae6c', '#8a6a4a', '#a3485e', '#ffffff'];

  // ------------------------------------------------------------------ state
  const state = {
    types: {},            // id -> {id, category, vb}
    pins: [],             // {latlng:{lat,lng}, name, type, text, _marker}
    colors: {},           // districtId -> colour
    districtIds: new Set(),
    isAdmin: false,
    mode: 'none',         // 'none' | 'add' | 'color'
    eraser: false,
    editing: null,        // pin being edited, or {new:true, latlng}
    published: null,      // last loaded published data (for "discard draft")
    baseline: '',         // JSON of the last saved/published state (for "unsaved changes")
    saving: false,
  };

  const $ = id => document.getElementById(id);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const pretty = id => id === 'label' ? 'Text label' : id.replace(/-/g, ' ').replace(/^./, c => c.toUpperCase());

  // ------------------------------------------------------------------ map
  const map = L.map('map', {
    crs: CRS,
    zoomControl: false,
    attributionControl: false,
    zoomSnap: 0.25,
    zoomDelta: 0.5,
    wheelPxPerZoomLevel: 90,
    minZoom: -3,
    maxZoom: 3,
    maxBoundsViscosity: 0.85,
    bounceAtZoomLimits: false,
  });
  const container = map.getContainer();

  // Draw each tile 1px larger so no hairline gaps appear between tiles at in-between zoom levels.
  const SeamlessTiles = L.TileLayer.extend({
    _initTile(tile) {
      L.TileLayer.prototype._initTile.call(this, tile);
      const s = this.getTileSize();
      tile.style.width = (s.x + 1) + 'px';
      tile.style.height = (s.y + 1) + 'px';
    },
    // On high-density (retina / phone) screens load one zoom level sharper.
    _clampZoom(zoom) {
      const bias = (window.devicePixelRatio || 1) >= 1.5 ? 1 : 0;
      return L.TileLayer.prototype._clampZoom.call(this, zoom + bias);
    },
  });
  new SeamlessTiles(TILE_URL, {
    tileSize: 256, minZoom: -3, maxZoom: 3, minNativeZoom: -2, maxNativeZoom: 2,
    noWrap: true, bounds: CANVAS_BOUNDS, keepBuffer: 4,
  }).addTo(map);

  L.control.zoom({ position: 'bottomright' }).addTo(map);

  // extra buttons: fit whole map, toggle labels
  const ViewControl = L.Control.extend({
    options: { position: 'bottomright' },
    onAdd() {
      const bar = L.DomUtil.create('div', 'leaflet-bar');
      const home = L.DomUtil.create('a', 'map-btn', bar);
      home.href = '#'; home.title = 'Show whole map'; home.innerHTML = '⌂';
      const lbl = L.DomUtil.create('a', 'map-btn', bar);
      lbl.href = '#'; lbl.title = 'Show / hide names'; lbl.innerHTML = 'Aa';
      L.DomEvent.disableClickPropagation(bar);
      L.DomEvent.on(home, 'click', e => { L.DomEvent.preventDefault(e); fitAll(); });
      L.DomEvent.on(lbl, 'click', e => {
        L.DomEvent.preventDefault(e);
        container.classList.toggle('hide-labels');
        lbl.classList.toggle('off', container.classList.contains('hide-labels'));
      });
      return bar;
    },
  });
  map.addControl(new ViewControl());

  function fitAll(animate = true) {
    map.fitBounds(CANVAS_BOUNDS, { padding: [8, 8], animate });
  }
  function updateZoomLimits() {
    map.setMinZoom(map.getBoundsZoom(CANVAS_BOUNDS) - 0.5);
  }
  map.setMaxBounds(CANVAS_BOUNDS.pad(0.2));

  // Pins keep the same on-screen size at every zoom level (change PIN_SIZE to make all pins bigger/smaller).
  const PIN_SIZE = 0.8;
  function updatePinScale() {
    container.style.setProperty('--k', String(PIN_SIZE));
  }

  // Printed names (province boxes, seas, lake) fade out once you zoom in past the overview.
  const LABELS_HIDE_AFTER = 0.75;   // zoom levels above "whole map" view
  function updateLabelVisibility() {
    const overview = map.getBoundsZoom(CANVAS_BOUNDS);
    container.classList.toggle('zoomed-in', map.getZoom() > overview + LABELS_HIDE_AFTER);
  }
  map.on('zoomend', updateLabelVisibility);
  window.addEventListener('resize', () => { updateZoomLimits(); updateLabelVisibility(); });

  // ------------------------------------------------------------------ districts layer
  const SVG_NS = 'http://www.w3.org/2000/svg';
  const districtSvg = document.createElementNS(SVG_NS, 'svg');
  districtSvg.setAttribute('viewBox', `0 0 ${MAP_W} ${MAP_H}`);
  districtSvg.setAttribute('preserveAspectRatio', 'none');

  function buildDistricts(list) {
    for (const d of list) {
      const p = document.createElementNS(SVG_NS, 'path');
      p.setAttribute('d', d.d);
      p.setAttribute('id', d.id);
      p.setAttribute('class', 'district');
      p.dataset.province = d.province;
      districtSvg.appendChild(p);
      state.districtIds.add(d.id);
    }
    L.svgOverlay(districtSvg, MAP_BOUNDS, { interactive: false, className: 'district-layer' }).addTo(map);
  }

  function buildLabels(svgText) {
    if (!svgText) return;
    const svg = new DOMParser().parseFromString(svgText, 'image/svg+xml').documentElement;
    svg.setAttribute('preserveAspectRatio', 'none');
    L.svgOverlay(document.importNode(svg, true), MAP_BOUNDS, { interactive: false, className: 'label-layer' }).addTo(map);
  }

  function applyColors() {
    districtSvg.querySelectorAll('.district').forEach(p => {
      p.style.fill = state.colors[p.id] || '';
    });
  }

  // ------------------------------------------------------------------ pins
  function iconFor(pin) {
    const name = esc(pin.name);
    if (pin.type === 'label') {
      return L.divIcon({ className: 'pin pin-text', iconSize: [0, 0], html: `<div class="pin-label">${name}</div>` });
    }
    const t = state.types[pin.type] || state.types.castle;
    const [x, y, w, h] = t.vb;
    return L.divIcon({
      className: 'pin',
      iconSize: [0, 0],
      html:
        `<div class="pin-art" style="--x:${x};--y:${y};--w:${w};--h:${h}">` +
        `<svg viewBox="${x} ${y} ${w} ${h}" aria-hidden="true"><use href="#${t.id}"/></svg></div>` +
        (name ? `<div class="pin-label" style="--b:${y + h}">${name}</div>` : ''),
    });
  }

  function popupHtml(pin) {
    const text = esc(pin.text).replace(/\n/g, '<br>');
    const idx = state.pins.indexOf(pin);
    return `<div class="popup-title">${esc(pin.name) || '<i>Unnamed</i>'}</div>` +
      `<div class="popup-type">${esc(pretty(pin.type))}</div>` +
      (text ? `<div class="popup-text">${text}</div>` : '') +
      (state.isAdmin ? `<div class="popup-admin"><button data-act="edit" data-i="${idx}">✏ Edit</button>` +
        `<button data-act="delete" data-i="${idx}" class="danger">🗑 Delete</button></div>` : '');
  }

  function popupOffset(pin) {
    if (pin.type === 'label') return L.point(0, -8);
    const t = state.types[pin.type] || state.types.castle;
    const k = parseFloat(container.style.getPropertyValue('--k')) || 1;
    return L.point(0, t.vb[1] * k + 4);
  }

  function addMarker(pin) {
    const m = L.marker(pin.latlng, { icon: iconFor(pin), draggable: true, riseOnHover: true, keyboard: false });
    m.bindPopup(() => popupHtml(pin), { className: 'parchment-popup', maxWidth: 320, autoPanPadding: [30, 30] });
    m.on('popupopen', e => { e.popup.options.offset = popupOffset(pin); e.popup.update(); });
    m.on('dragend', () => {
      const ll = m.getLatLng();
      pin.latlng = { lat: ll.lat, lng: ll.lng };
      saveDraft();
    });
    m.addTo(map);
    if (!state.isAdmin) m.dragging.disable();
    pin._marker = m;
  }

  function refreshMarker(pin) {
    pin._marker.setIcon(iconFor(pin));
    if (!state.isAdmin) pin._marker.dragging.disable();
  }

  function clearPins() {
    state.pins.forEach(p => p._marker && map.removeLayer(p._marker));
    state.pins = [];
  }

  // ------------------------------------------------------------------ data in / out
  function guessType(text) {
    const t = text.toLowerCase();
    if (t.includes('castle')) return 'castle';
    if (t.includes('shrine') || t.includes('jinja')) return 'shrine';
    if (t.includes('temple') || /-ji\b/.test(t) || t.includes('kokubun') || t.includes('kokobun')) return 'temple';
    if (t.includes('mount') || t.includes('-san')) return 'sacred-peak';
    if (t.includes('port') || t.includes('harbor') || t.includes('harbour')) return 'harbor';
    if (t.includes('village')) return 'village';
    return 'town';
  }

  // Accepts both the old (v2: {latlng, text}) and new (v3) formats.
  function normalize(data) {
    data = data || {};
    const pins = (data.pins || []).filter(p => p && p.latlng).map(p => {
      const isOld = p.name === undefined;
      const name = isOld ? String(p.text ?? '') : String(p.name ?? '');
      let type = p.type;
      if (type !== 'label' && !state.types[type]) type = guessType(name);
      return {
        latlng: { lat: +p.latlng.lat, lng: +p.latlng.lng },
        name, type,
        text: isOld ? '' : String(p.text ?? ''),
      };
    });
    const colors = {};
    for (const [id, c] of Object.entries(data.colors || {})) if (state.districtIds.has(id)) colors[id] = c;
    return { pins, colors };
  }

  function serialize() {
    return {
      version: '3.0',
      pins: state.pins.map(p => ({ latlng: { lat: +p.latlng.lat, lng: +p.latlng.lng }, name: p.name, type: p.type, text: p.text })),
      colors: { ...state.colors },
    };
  }

  function loadData(data) {
    const { pins, colors } = normalize(data);
    clearPins();
    state.colors = colors;
    applyColors();
    pins.forEach(p => { state.pins.push(p); addMarker(p); });
  }

  // ------------------------------------------------------------------ draft (admin, this browser only)
  function saveDraft(committed = false) {
    if (!state.isAdmin) return;
    try { localStorage.setItem(DRAFT_KEY, JSON.stringify({ savedAt: Date.now(), committed, data: serialize() })); } catch (e) { /* storage unavailable */ }
    updateSaveStatus();
  }
  function readDraft() {
    try { return JSON.parse(localStorage.getItem(DRAFT_KEY) || 'null'); } catch (e) { return null; }
  }
  function clearDraft() { try { localStorage.removeItem(DRAFT_KEY); } catch (e) { /* ignore */ } }

  const isDirty = () => JSON.stringify(serialize()) !== state.baseline;
  function updateSaveStatus(msg, cls) {
    const el = $('saveStatus');
    if (!el) return;
    if (msg) { el.textContent = msg; el.className = 'save-status ' + (cls || ''); return; }
    if (state.saving) return;
    const dirty = isDirty();
    el.textContent = dirty ? '● Unsaved changes' : (state.lastSaved ? `✓ Saved ${state.lastSaved}` : 'No changes');
    el.className = 'save-status ' + (dirty ? 'dirty' : (state.lastSaved ? 'ok' : ''));
  }

  // ------------------------------------------------------------------ GitHub saving
  function ghConfig() {
    let saved = {};
    try { saved = JSON.parse(localStorage.getItem(GITHUB_KEY) || sessionStorage.getItem(GITHUB_KEY) || '{}'); } catch (e) { /* ignore */ }
    return { ...GITHUB_DEFAULT, ...saved };
  }
  function ghStore(cfg, remember) {
    try {
      localStorage.removeItem(GITHUB_KEY); sessionStorage.removeItem(GITHUB_KEY);
      (remember ? localStorage : sessionStorage).setItem(GITHUB_KEY, JSON.stringify(cfg));
    } catch (e) { /* ignore */ }
  }
  async function gh(cfg, method, path, body) {
    const r = await fetch(`https://api.github.com/repos/${cfg.repo}${path}`, {
      method,
      cache: 'no-store',
      headers: {
        Accept: 'application/vnd.github+json',
        Authorization: `Bearer ${cfg.token}`,
        'X-GitHub-Api-Version': '2022-11-28',
        ...(body ? { 'Content-Type': 'application/json' } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
    });
    let json = null;
    try { json = await r.json(); } catch (e) { /* empty body */ }
    return { status: r.status, ok: r.ok, json };
  }
  function ghError(res) {
    const m = res.json && res.json.message ? ` (${res.json.message})` : '';
    if (res.status === 401) return 'The GitHub token is wrong or has expired.';
    if (res.status === 403) return 'The token is not allowed to write to this repository. Give it "Contents: Read and write".' + m;
    if (res.status === 404) return 'Repository or branch not found, or the token has no access to it.' + m;
    return `GitHub said ${res.status}${m}`;
  }
  const toBase64 = str => {
    const bytes = new TextEncoder().encode(str);
    let bin = '';
    for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
    return btoa(bin);
  };

  async function saveToGitHub() {
    if (!state.isAdmin || state.saving) return;
    const cfg = ghConfig();
    if (!cfg.token) { openGithubDialog('Connect to GitHub first, then press Save again.'); return; }
    if (!isDirty()) { toast('Nothing to save'); return; }
    state.saving = true;
    $('saveBtn').disabled = true;
    updateSaveStatus('Saving to GitHub…', 'busy');
    const data = serialize();
    const text = JSON.stringify(data, null, 2) + '\n';
    const path = `/contents/${encodeURIComponent(DATA_FILE)}`;
    try {
      let res;
      for (let attempt = 0; attempt < 2; attempt++) {
        // latest version id of the file (needed to update it; also handles someone else saving meanwhile)
        const cur = await gh(cfg, 'GET', `${path}?ref=${encodeURIComponent(cfg.branch)}`);
        if (!cur.ok && cur.status !== 404) throw new Error(ghError(cur));
        res = await gh(cfg, 'PUT', path, {
          message: `Map update: ${data.pins.length} pins, ${Object.keys(data.colors).length} coloured districts`,
          content: toBase64(text),
          branch: cfg.branch,
          ...(cur.ok && cur.json && cur.json.sha ? { sha: cur.json.sha } : {}),
        });
        if (res.ok || (res.status !== 409 && res.status !== 422)) break;   // 409/422 = file changed in between: retry once
      }
      if (!res.ok) throw new Error(ghError(res));
      state.baseline = JSON.stringify(data);
      state.published = data;
      state.lastSaved = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
      saveDraft(true);     // keep a copy until GitHub Pages has published it
      toast('Saved ✓  The live site updates in about a minute.');
    } catch (err) {
      updateSaveStatus('✗ ' + err.message, 'dirty');
      alert('Saving failed:\n' + err.message + '\n\nYour changes are still kept in this browser.');
      if (/token/i.test(err.message)) openGithubDialog();
      return;
    } finally {
      state.saving = false;
      $('saveBtn').disabled = false;
    }
    updateSaveStatus();
  }

  function openGithubDialog(note) {
    const cfg = ghConfig();
    $('ghRepo').value = cfg.repo;
    $('ghBranch').value = cfg.branch;
    $('ghRepoName').textContent = cfg.repo;
    $('ghToken').value = '';
    $('ghToken').placeholder = cfg.token ? 'Token saved ✓ (paste a new one to replace it)' : 'github_pat_…';
    $('ghResult').textContent = note || (cfg.token ? 'This browser is connected.' : '');
    $('ghResult').className = 'dialog-text' + (cfg.token && !note ? ' ok' : '');
    $('githubDialog').showModal();
  }

  // ------------------------------------------------------------------ UI helpers
  let toastTimer;
  function toast(msg) {
    const t = $('toast'); t.textContent = msg; t.hidden = false;
    clearTimeout(toastTimer); toastTimer = setTimeout(() => { t.hidden = true; }, 2600);
  }
  function hint(msg) { const h = $('hint'); h.textContent = msg || ''; h.hidden = !msg; }

  function setMode(mode) {
    state.mode = mode;
    container.classList.toggle('mode-color', mode === 'color');
    container.style.cursor = mode === 'add' ? 'crosshair' : '';
    $('addPinBtn').classList.toggle('active', mode === 'add');
    $('colorBtn').classList.toggle('active', mode === 'color');
    $('colorTools').hidden = mode !== 'color';
    hint(mode === 'add' ? 'Click the map where the new pin should go (Esc to cancel)'
      : mode === 'color' ? (state.eraser ? 'Click districts to remove their colour' : 'Click districts to colour them') : '');
  }

  // ------------------------------------------------------------------ admin
  function enableAdmin() {
    if (state.isAdmin) return;
    const pw = prompt('Enter admin password:');
    if (pw === null) return;
    if (pw !== ADMIN_PASSWORD) { alert('Incorrect password'); return; }
    state.isAdmin = true;
    container.classList.add('admin');
    $('adminPanel').hidden = false;
    state.pins.forEach(p => p._marker.dragging.enable());

    const draft = readDraft();
    const current = JSON.stringify(serialize());
    if (draft && JSON.stringify(draft.data) === current) {
      clearDraft();                               // already published
    } else if (draft && draft.committed && Date.now() - draft.savedAt < 15 * 60 * 1000) {
      // saved to GitHub moments ago; Pages hasn't published it yet, so show the saved version
      loadData(draft.data);
      state.pins.forEach(p => p._marker.dragging.enable());
      state.baseline = JSON.stringify(serialize());
      toast('Showing your last save — GitHub is still publishing it');
    } else if (draft) {
      const when = new Date(draft.savedAt).toLocaleString();
      if (confirm(`You have unsaved changes from ${when}.\nRestore them?`)) {
        loadData(draft.data);
        state.pins.forEach(p => p._marker.dragging.enable());
        toast('Unsaved changes restored');
      } else {
        clearDraft();
      }
    }
    updateSaveStatus();
    toast('Admin mode enabled');
  }

  function disableAdmin() {
    state.isAdmin = false;
    setMode('none');
    container.classList.remove('admin');
    $('adminPanel').hidden = true;
    state.pins.forEach(p => p._marker.dragging.disable());
    map.closePopup();
    if (location.hash === '#admin') history.replaceState(null, '', location.pathname + location.search);
  }

  // type "admin" anywhere (not in a text field) — same as the old site
  let keys = '';
  window.addEventListener('keydown', e => {
    if (state.isAdmin && (e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
      e.preventDefault();
      if (!document.querySelector('dialog[open]')) saveToGitHub();
      return;
    }
    if (e.target.closest && e.target.closest('input, textarea, dialog')) return;
    if (e.key === 'Escape' && state.mode !== 'none') { setMode('none'); return; }
    if (e.key.length !== 1) return;
    keys = (keys + e.key.toLowerCase()).slice(-10);
    if (keys.endsWith('admin')) { keys = ''; enableAdmin(); }
  });
  // phones: open the site with #admin at the end of the address
  function checkHash() { if (location.hash === '#admin') enableAdmin(); }
  window.addEventListener('hashchange', checkHash);

  // ------------------------------------------------------------------ admin panel wiring
  $('addPinBtn').onclick = () => setMode(state.mode === 'add' ? 'none' : 'add');
  $('colorBtn').onclick = () => setMode(state.mode === 'color' ? 'none' : 'color');
  $('exitAdminBtn').onclick = disableAdmin;

  const sw = $('swatches');
  SWATCHES.forEach(c => {
    const b = document.createElement('button');
    b.className = 'swatch'; b.style.background = c; b.title = c; b.type = 'button';
    b.onclick = () => { $('colorPicker').value = c; setEraser(false); markSwatch(); };
    sw.appendChild(b);
  });
  function markSwatch() {
    [...sw.children].forEach(b => b.classList.toggle('active', !state.eraser && b.title === $('colorPicker').value));
  }
  function setEraser(on) {
    state.eraser = on;
    $('eraserBtn').classList.toggle('active', on);
    markSwatch();
    if (state.mode === 'color') setMode('color');
  }
  $('eraserBtn').onclick = () => setEraser(!state.eraser);
  $('colorPicker').oninput = () => { setEraser(false); markSwatch(); };
  markSwatch();

  $('saveBtn').onclick = saveToGitHub;
  $('githubBtn').onclick = () => openGithubDialog();
  $('ghCancelBtn').onclick = () => $('githubDialog').close();
  $('ghForgetBtn').onclick = () => {
    const cfg = ghConfig(); delete cfg.token;
    ghStore(cfg, true);
    $('ghResult').textContent = 'Token removed from this browser.'; $('ghResult').className = 'dialog-text';
    $('ghToken').placeholder = 'github_pat_…';
  };
  $('githubForm').onsubmit = async e => {
    e.preventDefault();
    const old = ghConfig();
    const cfg = {
      repo: $('ghRepo').value.trim().replace(/^https?:\/\/github\.com\//, '').replace(/\/+$/, '') || GITHUB_DEFAULT.repo,
      branch: $('ghBranch').value.trim() || 'main',
      token: $('ghToken').value.trim() || old.token,
    };
    const out = $('ghResult');
    if (!cfg.token) { out.textContent = 'Paste a token first.'; out.className = 'dialog-text err'; return; }
    out.textContent = 'Checking…'; out.className = 'dialog-text';
    try {
      const repo = await gh(cfg, 'GET', '');
      if (!repo.ok) throw new Error(ghError(repo));
      const br = await gh(cfg, 'GET', `/branches/${encodeURIComponent(cfg.branch)}`);
      if (!br.ok) throw new Error(`Branch "${cfg.branch}" not found.`);
      if (repo.json && repo.json.permissions && repo.json.permissions.push === false) throw new Error('This GitHub account cannot write to the repository.');
      ghStore(cfg, $('ghRemember').checked);
      out.textContent = `Connected to ${cfg.repo} (${cfg.branch}). You can now Save.`;
      out.className = 'dialog-text ok';
      $('ghToken').value = '';
      $('ghToken').placeholder = 'Token saved ✓ (paste a new one to replace it)';
    } catch (err) {
      out.textContent = err.message || 'Could not reach GitHub.'; out.className = 'dialog-text err';
    }
  };

  // warn before leaving with unsaved admin changes
  window.addEventListener('beforeunload', e => {
    if (state.isAdmin && isDirty()) { e.preventDefault(); e.returnValue = ''; }
  });

  $('exportBtn').onclick = () => {
    const blob = new Blob([JSON.stringify(serialize(), null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = DATA_FILE;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    toast(`Downloaded ${DATA_FILE} — upload it to the repo to publish`);
  };

  $('importBtn').onclick = () => $('importFile').click();
  $('importFile').onchange = async e => {
    const file = e.target.files[0]; e.target.value = '';
    if (!file) return;
    try {
      loadData(JSON.parse(await file.text()));
      state.pins.forEach(p => p._marker.dragging.enable());
      saveDraft();
      toast(`Loaded ${file.name}`);
    } catch (err) {
      alert('That file could not be read as map data.\n' + err.message);
    }
  };

  $('discardBtn').onclick = () => {
    if (!confirm('Throw away your unsaved changes and go back to the published map?')) return;
    clearDraft();
    loadData(state.published);
    state.pins.forEach(p => p._marker.dragging.enable());
    updateSaveStatus();
    toast('Changes discarded');
  };

  // ------------------------------------------------------------------ map clicks
  map.on('click', e => {
    if (!state.isAdmin) return;
    if (state.mode === 'add') {
      setMode('none');
      openEditor({ new: true, latlng: { lat: e.latlng.lat, lng: e.latlng.lng } });
    } else if (state.mode === 'color') {
      const el = e.originalEvent && e.originalEvent.target;
      const path = el && el.closest && el.closest('.district');
      if (!path) return;
      if (state.eraser) delete state.colors[path.id];
      else state.colors[path.id] = $('colorPicker').value;
      applyColors();
      saveDraft();
    }
  });

  // popup buttons (edit / delete)
  container.addEventListener('click', e => {
    const b = e.target.closest('[data-act]');
    if (!b || !state.isAdmin) return;
    const pin = state.pins[+b.dataset.i];
    if (!pin) return;
    map.closePopup();
    if (b.dataset.act === 'edit') openEditor(pin);
    if (b.dataset.act === 'delete') deletePin(pin);
  });

  function deletePin(pin) {
    if (!confirm(`Delete "${pin.name || 'this pin'}"?`)) return;
    map.removeLayer(pin._marker);
    state.pins = state.pins.filter(p => p !== pin);
    saveDraft();
  }

  // ------------------------------------------------------------------ pin editor dialog
  function buildTypeGrid() {
    const grid = $('typeGrid');
    grid.innerHTML = '';
    for (const [cat, label] of CATEGORIES) {
      const items = cat === 'text' ? [{ id: 'label' }] : Object.values(state.types).filter(t => t.category === cat);
      if (!items.length) continue;
      const h = document.createElement('div'); h.className = 'type-cat'; h.textContent = label;
      const row = document.createElement('div'); row.className = 'type-row';
      for (const t of items) {
        const opt = document.createElement('label');
        opt.className = 'type-opt';
        const art = t.id === 'label'
          ? '<span class="txt-sample">Aa</span>'
          : `<svg viewBox="${t.vb.join(' ')}"><use href="#${t.id}"/></svg>`;
        opt.innerHTML = `<input type="radio" name="pinType" value="${t.id}">${art}<span>${esc(pretty(t.id))}</span>`;
        row.appendChild(opt);
      }
      grid.append(h, row);
    }
  }

  function openEditor(target) {
    state.editing = target;
    const isNew = !!target.new;
    $('pinDialogTitle').textContent = isNew ? 'New pin' : 'Edit pin';
    $('pinName').value = isNew ? '' : target.name;
    $('pinText').value = isNew ? '' : target.text;
    const type = isNew ? (state.lastType || 'castle') : target.type;
    const radio = document.querySelector(`input[name=pinType][value="${CSS.escape(type)}"]`);
    if (radio) radio.checked = true;
    $('pinDeleteBtn').hidden = isNew;
    $('pinDialog').showModal();
    setTimeout(() => $('pinName').focus(), 30);
  }

  $('pinForm').onsubmit = e => {
    e.preventDefault();
    const target = state.editing;
    if (!target) return;
    const checked = document.querySelector('input[name=pinType]:checked');
    const type = checked ? checked.value : 'castle';
    const name = $('pinName').value.trim();
    const text = $('pinText').value.trim();
    if (type === 'label' && !name) { alert('A text label needs a name.'); return; }
    state.lastType = type;
    if (target.new) {
      const pin = { latlng: target.latlng, name, type, text };
      state.pins.push(pin);
      addMarker(pin);
      pin._marker.dragging.enable();
    } else {
      Object.assign(target, { name, type, text });
      refreshMarker(target);
      target._marker.dragging.enable();
    }
    state.editing = null;
    $('pinDialog').close();
    saveDraft();
  };
  $('pinCancelBtn').onclick = () => { state.editing = null; $('pinDialog').close(); };
  $('pinDeleteBtn').onclick = () => {
    const pin = state.editing;
    $('pinDialog').close();
    state.editing = null;
    if (pin && !pin.new) deletePin(pin);
  };

  // ------------------------------------------------------------------ start-up
  const bust = `?v=${Date.now()}`;          // always fetch the newest published data
  const getJSON = (url, fallback) => fetch(url + bust, { cache: 'no-store' })
    .then(r => (r.ok ? r.json() : fallback)).catch(() => fallback);

  fitAll(false);
  updateZoomLimits();
  updatePinScale();

  Promise.all([
    fetch(SPRITE_FILE).then(r => { if (!r.ok) throw new Error('asset sprite missing'); return r.text(); }),
    getJSON(TYPES_FILE, []),
    getJSON(DISTRICTS_FILE, []),
    getJSON(DATA_FILE, {}),
    fetch(LABELS_FILE).then(r => (r.ok ? r.text() : '')).catch(() => ''),
  ]).then(([sprite, types, districts, data, labels]) => {
    // the sprite holds every asset as <g id="..."> plus the "worn" paper filter
    const holder = document.createElement('div');
    holder.style.cssText = 'position:absolute;width:0;height:0;overflow:hidden';
    holder.innerHTML = sprite;
    document.body.prepend(holder);

    types.forEach(t => { state.types[t.id] = t; });
    buildTypeGrid();
    buildDistricts(districts);
    buildLabels(labels);
    updateLabelVisibility();
    state.published = data;
    loadData(data);
    state.baseline = JSON.stringify(serialize());
    checkHash();
  }).catch(err => {
    console.error(err);
    alert('The map could not be loaded: ' + err.message);
  });
})();
