# 常陸国 · Hitachi Province Map

Zoomable roleplay map in the worn-paper style, with pins drawn from the asset pack.

## Put it online (GitHub Pages)
Upload **everything in this folder** to the `hitachiprovince.github.io` repo (replacing the old
`index.html`; the old `drawing2.svg` is no longer used and can be deleted). Pages serves it as before.

```
index.html                  the page
css/style.css, js/app.js    look and behaviour
roleplay_map_export.json    ← pins + district colours (the file the admin re-uploads)
map/tiles/                  the map artwork as zoom tiles
map/districts.json          district shapes for colouring
map/labels.svg              province boxes + sea names (fade out when zoomed in)
map/map-artwork.svg         the full artwork as one vector file (not loaded by the page)
assets/                     symbol sprite + symbol list for the pin picker
lib/leaflet/                map library (bundled, no CDN needed)
tools/                      only needed to change the artwork itself (see tools/README.md)
```

## Admin
- Desktop: type **admin** anywhere on the map. Phone: open the address with **#admin** at the end
  (`https://hitachiprovince.github.io/#admin`). Password is unchanged.
- **Add pin** → click the map → name, symbol, description → Save.
- Click a pin → **Edit** / **Delete**. **Drag** pins to move them.
- **Colour** → pick a swatch or custom colour → click districts. **Eraser** removes colour.
- **💾 Save to GitHub** (or Ctrl+S) publishes your changes. The live site updates about a minute later.
  Until you save, changes are kept in your browser and survive a reload.
- **↺ Discard** throws away unsaved changes. **Export / Import** are for backups.

### One-time setup for saving (per device)
Saving writes `roleplay_map_export.json` into the repo through GitHub's API, so the browser needs a token:
1. GitHub → Settings → Developer settings → **Fine-grained tokens → Generate new token**
   (https://github.com/settings/personal-access-tokens/new).
2. **Repository access:** *Only select repositories* → `hitachiprovince.github.io`.
3. **Permissions → Repository permissions → Contents:** *Read and write*. Nothing else.
4. Choose an expiry, generate, copy it.
5. On the map in admin mode press **🔑 GitHub**, paste it, **Connect**.

The token is stored only in that browser (untick "Remember" to keep it just for the session). It can only touch
this one repo's files. If it leaks, delete it on GitHub and make a new one. When it expires, Save will tell you
and you paste a new one.

## Viewers
Scroll / pinch to zoom (up to 8×), drag to pan. ⌂ shows the whole map, **Aa** hides/shows pin names.
Hovering a district highlights it. Pins stay the same size at every zoom; the big province name boxes and sea names fade out once you zoom in.
(Tweak in `js/app.js`: `PIN_SIZE` and `LABELS_HIDE_AFTER`.)

## Notes
- The admin password is in `js/app.js` and visible to anyone who opens the source, same as before.
  It keeps casual visitors out of the tools, but it is not real security; nothing can be changed
  on the live site without uploading files to the repo anyway.
- Pin coordinates are the same system as the old site, so old exports import correctly.
  Old district colours (`path174`, …) referred to shapes that no longer exist and are dropped.
