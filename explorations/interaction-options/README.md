# Interaction options (2026-12-01)

Three directions for how the site is entered and explored, drawn as still mockups over the real map with real
numbers, for the owner to choose from or mix. Not a design-freeze version: nothing here is wired up.

- `sheets/0-now.jpg`: the public beta as it is today (opening frame, a click on empty land, zoom to the limit, the
  phone's first screen), and the three rules every direction keeps.
- `sheets/1-album.jpg`: 方案一「册页」, the current look refined; one "album page" layout for province and city.
- `sheets/2-sandbox.jpg`: 方案二「沙盘」, a strategy-game board: territories, fog of war, a city as a character card.
- `sheets/3-journey.jpg`: 方案三「游记」, the painting as the interface: writing on the map, a small note by the city.

The reasoning, the owner's feedback and the open questions are in `docs/plans/2026-12-01-interaction-options.md`.

## How the pictures were made

All scripts are in `tools/`. They run against a local copy of the built website (`tools/build_site.py <dir>`, then any
static server with UTF-8 types on port 8791) whose `index.html` has one extra line exposing the map's internals:

```js
window.__ix = { full, flyTo, selectCity, prefFit, viewOn, layout, renderPanels, S: () => S, APPS: () => APPS };
```

inserted just before `window.__jsatlas = {` (scratch copy only; the prototype itself is unchanged).

1. `node now.js <url> <out>`: frames of the site as it is.
2. `node ix_base.js <url> <dir>/ix/base <geo.json>` and `node ix_base2.js …`: clean map pictures (interface hidden) at
   four camera positions, with the province outlines projected to screen coordinates.
3. `python3 -I ix_mock.py <design-freeze/data> <dir>/ix`: the mock pages (numbers read from the data files).
4. `node ix_render.js <url>/ix <out> m1a … p3`: one picture per frame.
5. `python3 -I ix_sheets.py <dir>/ix` and `node ix_sheetshot.js <url>/ix <out> s0 s1 s2 s3`: the four sheets.
