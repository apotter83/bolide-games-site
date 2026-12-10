# bolide.games

Static site for Bolide Games. Five pages and a 404 (home, `clan-crossing`, `dodgeball-vr`, `press`, `privacy`), one stylesheet, no script, no build step. Cloudflare Pages deploys `main` and serves `foo.html` as `/foo`, so never give a folder a page's name (the press downloads live in `press-kit/`, not `press/`).

- **Changed `style.css`?** Bump the `?v=` on its `<link>` in every page (check.py insists they match). Browsers keep the stylesheet for 4 hours, so without it phones show new pages with old styles.
- **New image or file:** wait for the Pages deploy to finish before opening its URL. A request that arrives earlier gets cached by the edge as whatever was there (that's how the first Play badge got stuck as a web page; it was renamed rather than purged). `404.html` makes unknown URLs a real 404 rather than the home page.
- **Menu:** the header (with the Games dropdown, a `<details>`) and the footer are copied into every page; change them in all five. The current page's link carries `aria-current="page"`.
- **App Store goes live:** add Apple's official badge beside the Google Play one on `clan-crossing.html` (and home), change "iPhone · coming soon", and delete the App Store rule at the end of `tools/check.py`, which blocks it until then.
- **Dodgeball VR content** comes from the Dodgeball VR project: no price, release date, age rating, shields, personal names, tester links, or comparisons with other games until announced.

- **Add a game:** copy the `<article class="game">` block in `index.html`; put a 16:9 capture in `img/` at 1600 and 800 wide (webp).
- **Swap a Dodgeball VR screenshot:** replace `img/dodgeball-vr-match-*.webp` (the action shot) or `img/dodgeball-vr-vs-*.webp` (the VS screen) or `img/dodgeball-vr-park-*.webp` (The Park), each at 1600 and 800 wide, 16:9. Quest captures are 3840x2160, already 16:9, so they only need resizing. Update the `alt` text to describe the new shot.
- **New brand finals:** `python3 tools/trim-brand.py "/path/to/logo_files/files"` rewrites `img/*.svg` from the designer's artboards (any size), plus `favicon.svg` and `apple-touch-icon.png`. The originals are never edited. Measuring is done by Chrome, not ImageMagick, which renders these files wrong. `img/og.png` (the share image, 1200x630) is the one asset the script does not rebuild: since 2026-12-08 it's the Clan Crossing trailer poster, scaled and cropped.
- **New trailer cut:** re-encode to fit Pages' 25 MiB file limit (bitrate ≈ 190 Mbit ÷ seconds: 4000k fit v17's 44 s, 3500k fits v19's 53 s, 3600k v21's 51 s; `ffmpeg -i cut.mp4 -c:v libx264 -preset slow -b:v 3500k -fps_mode passthrough -pass 1 -an -f null /dev/null`, then the same with `-pass 2 -c:a copy -movflags +faststart video/dodgeball-vr-trailer-vNN.mp4`), give it a NEW name, and point the `<source>` in `index.html` at it. A new name needs no purge. Poster: `img/dodgeball-vr-trailer-poster.webp`, a full-res frame of the cut.
- **After replacing an image:** purge it at Cloudflare (zone → Caching → Configuration → Custom Purge → URL). Filenames are stable, so the edge can otherwise keep serving the old bytes.
- **Fonts:** self-hosted (SIL OFL); `tools/fetch-fonts.sh` re-pulls them.
- **Check:** `python3 tools/check.py` — alt text, no third-party requests, required anchors, nothing pointing at what does not exist.
- **www → apex:** a Cloudflare zone Redirect Rule (Rules → Redirect Rules, the "Redirect from WWW to root" template). Pages' `_redirects` file does not fire for a cross-host source, so there is none here.
- **Preview:** `python3 -m http.server 8765` then http://localhost:8765/ (locally the pages need `.html`, e.g. `/press.html`; Pages serves them without it).
