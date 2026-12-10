# Verification

Code that builds can still look broken, so capture and inspect screenshots of every route.

## Capture screenshots with headless Chrome

Start the dev server (for example `npm run dev` in `client/`), and the backend too if the views fetch data, then:

```bash
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT=<scratch-or-workspace-dir>/screens; mkdir -p "$OUT"
for route in / /inventory /orders; do          # every route from the router
  name=$(echo "$route" | tr '/' '_'); [ "$name" = "_" ] && name=_home
  "$CHROME" --headless=new --disable-gpu --hide-scrollbars --virtual-time-budget=6000 \
    --window-size=1440,1000 --screenshot="$OUT/desktop$name.png" "http://localhost:3000$route"
  "$CHROME" --headless=new --disable-gpu --hide-scrollbars --virtual-time-budget=6000 \
    --window-size=390,844  --screenshot="$OUT/mobile$name.png"  "http://localhost:3000$route"
done
```

`--virtual-time-budget` gives async data time to load before the capture. Open each PNG with the Read tool and look at it. If Chrome is not installed, say so and fall back to a build check plus a description of what could not be verified; do not claim the layout was checked.

Headless screenshots cannot open the mobile drawer or click through interactions. For those, reason from the code (the toggle, the `open` class, the Escape handler) and say that they were not exercised in a browser.

## Checklist

Layout
- Sidebar is on the left, full height, content starts to its right with no overlap and no gap.
- No top navigation bar remains; the top bar holds only page-level controls.
- Active route is highlighted in the sidebar for each screenshot.
- At 390px the sidebar is hidden and a menu button is visible; content fills the width with no horizontal scroll.

Consistency
- Cards share radius, border, and padding; gaps between them are uniform.
- Tables have the same header treatment, aligned numeric columns, and no overflow clipping.
- Buttons, badges, inputs look like one family; status colors are used only for status.

Integrity
- Every route renders content (not blank, not stuck loading because of a broken import).
- Browser console and build output show no new errors or warnings.
- Labels use the app's i18n keys; no hard-coded strings were introduced.
- No emoji or new dependency was added; project rules in CLAUDE.md are respected.

## Before and after

If feasible, capture the same routes before editing (same commands, `before_` prefix) so the summary can state concrete differences instead of impressions.
