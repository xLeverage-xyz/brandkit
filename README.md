# xLeverage brand kit

Version 5, November 2026. xleverage.xyz

xLeverage is where people trade thesis markets. You believe running will keep growing for a decade, but you don't want to pick stocks. We and our market makers turn that belief into one index, built by published thesis market rules and explained in full, and you go long or short on it.

Motto: **Trade the thesis.**

## The idea

Trading, rendered as art. Every piece shows something a trader recognises (a perpetual, a ticker, a block, a store of value, the globe that never closes), rendered in 3D and printed in a tri-tone dither of ink, green, mint and white. The layouts borrow from the trading terminal: hairline frames, corner ticks, small mono labels, a running ticker of theses. The logo's brackets become a frame that holds the art, the way a thesis holds its basket.

## Logo

**[x]Leverage.** The [x] mark stands in for the x of the name. Brackets are the basket that holds a thesis; the x is the multiplier.

The mark is drawn on a 100-unit square. Brackets: stroke 11, arms 26, height 84. The x: two arms of stroke 11, cut flush to a square from 30 to 70, so every edge in the mark is horizontal, vertical or 45 degrees.

| File | Use |
| --- | --- |
| `xl-logo-mint.svg` | The default: mint [x], white Leverage, on ink. |
| `xl-logo-white.svg` | All white, on ink or on art. |
| `xl-logo-ink.svg` | All ink, on mint and on paper. |
| `xl-logo-all-mint.svg` | All mint, on ink, for signage and merch. |
| `xl-mark-*.svg` | The [x] alone in mint, green, white or ink: small spaces, favicons. |
| `xl-app-tile.svg` | Ink [x] on a mint rounded tile: avatars and the app icon. `xl-app-tile-ink.svg` is the reverse. |

Construction: "Leverage" is Archivo at weight 580 and width 112 (SemiExpanded), tracking -2 %, converted to outlines. That weight gives the letters the same stem as the [x], so the mark reads as part of the word. The brackets are 1.16 times the cap height, centred on the caps, and the gap after the right bracket is 0.12 cap heights. Never retype the logo or set "xLeverage" in type as a logo.

Avatars: the mark fills about half the circle (`xl-avatar-400.png`, `xl-avatar-ink-400.png`); never upload the bare mark file as a profile photo, or the circle crop will clip it.

Rules: clear space is the cap height on every side. Minimum sizes: logo 96 px wide, mark 16 px. Mint or white on ink, ink on mint or paper. Never put mint on white, never rotate, outline or dither the logo, and never separate the [x] from "Leverage" by more than the construction gap.

`explorations/` shows the mark directions and the wordmark weight study.

## Mottos

**Trade the thesis.** The primary line: on the cover, the site, the banner.

Support lines, for campaigns and posts:

- Have a view on the world? Turn it into a position.
- Conviction, leveraged.
- Every belief has a market.
- Long ideas. Short noise.
- Markets for what you believe.
- One thesis. One trade.

Never promise returns. No "earn", "profit", "guaranteed" or "passive income": a trading venue sells clarity and conviction, not outcomes, and financial promotion rules treat earnings claims seriously.

## Color

| Token | Hex | Job |
| --- | --- | --- |
| `ink` | #04070A | The ground of the product and most art. |
| `mint` | #97FCB9 | The brand: logo, dither ink, primary buttons, mint grounds. |
| `green` | #50D27B | Positive change, long, charts, a second dither ink. |
| `white` | #FFFFFF | Text on ink. |
| `paper` | #E9FBEF | Light ground for documents and light mode. |
| `surface` | #0B1115 | Raised panels on ink. |
| `line` | #1B242B | Borders and dividers. |
| `muted` | #7E8C86 | Secondary text on ink. |
| `short` | #FF6B6B | Negative change and short. Market data only, never in art or branding. |

Mint is the only bright color in the brand. Green means "up"; use it for data, not decoration.

## Type

- **Archivo** for everything set in type. Headlines at width 112 (SemiExpanded), weight 560, tracking -3 %: the same voice as the logo. Text at width 100, weight 400. Sentence case.
- **Geist Mono** for tickers, prices in tables, labels and anything that comes from the market. Labels are uppercase, 12 px, muted: `THE THESIS`, `CONSTITUENTS`.

In CSS: `font-family: Archivo; font-stretch: 112%; font-weight: 560;` for headlines.

Scale (px / line height / tracking): display 104/1.0/-3 %, h1 60/1.05/-3 %, h2 42/1.1/-2.5 %, h3 28/1.2/-2 %, lead 22/1.4/-1 %, body 16/1.5/0, label 12/1.4 mono uppercase.

## Dither

Every dot in the brand comes from one 64 by 64 blue-noise mask (`code/xl-bluenoise-64.png`), so art, patterns and anything dithered in the product share one grain.

1. **Tri-tone.** Art is dithered across four tones: ink, green, mint and white (`dither_levels` in `tools/dither.py`). Between two neighbouring tones the mask decides, so light glows instead of flattening. On mint grounds the order reverses: mint, green, ink.
2. **1 px dots at 1x**, the grain of a fine print. Scale only by whole numbers, with `image-rendering: pixelated`.
3. **Subjects traders recognise.** Perpetuals, tickers, blocks, coins, the globe, price history. Rendered with real light and depth, never flat icons.
4. **Words stay clean.** Thin the dots behind type (`hush`). Text never sits on grain. The logo is never dithered.

### Genesis series

In `assets/Art`, each at 3840 x 2160 in four editions: tri-tone (the default), mint on ink, white on ink, and ink on mint. Sources: `tools/art3.py` (pieces 02 to 07), `tools/art2.py` (01, 08).

| No. | Title | What it is |
| --- | --- | --- |
| 01 | Above the clouds | The hero: a lever on a sea of clouds; a small block lifts a giant token that eclipses the sun. |
| 02 | Perpetual | An infinity ribbon with one full twist, a price chart running its whole length. A market that never expires. |
| 03 | Ticker tunnel | A tunnel lined with live-style quotes, rushing toward a light. |
| 04 | Global markets | A dotted globe with trade routes arcing between hubs. Open everywhere, all the time. |
| 05 | Market memory | Sixty-four price histories as ridgelines under a rising sun. |
| 06 | The block | A cube of 343 blocks, its corner still assembling. |
| 07 | Store of value | A skyline of coin stacks at sunrise. |
| 08 | Liquidity | Streamlines of flow around a token. Best ink on mint. |

### Design system

- **Terminal frame:** a 1 px border inset 18 to 28 px, with 2 px corner ticks (`frame()` in `tools/build.py`).
- **Labels:** Geist Mono, uppercase, 13 to 15 px, tracking +8 %, mint at 85 %: `THESIS MARKETS`, `GENESIS 02/08`, `xleverage.xyz`.
- **Thesis ticker:** a strip of thesis names, each led by `[x]`. Never prices: invented numbers on public assets would mislead.
- **Bracket frame:** the [ and ] of the logo, scaled up to hold a piece of art. The most ownable layout in the system; keep the profile-photo area clear on X.
- **Captions:** `GENESIS 02/08`, a short decorative ID (a hash of the title, not a transaction), title, one line.

### Thesis plates

Every thesis market gets a plate (`assets/Plates`): track for running shoes, seascape for water and shipping, mountains for metals and mining, eclipse for the space economy, clouds for AI and compute, planet for climate. New thesis, new plate: render a scene in `tools/`, or dither any image with `code/xl-dither.js`.

### Patterns

In `assets/Patterns`: seamless 64 px density tiles (5 to 90 % in mint, ink on mint and ink on paper; selected steps in green, white, long and short), fades and dissolves (repeat-x), a radial glow, and two data examples: a price chart with a dithered fill, and an order-book depth chart. In the product, dither fills, never borders or text; keep it at 20 % or less behind anything people read; buttons stay solid.

## Templates

In `assets/Templates`, at 1x and @2x (avatars at 400 and 1000):

- **X banners** 1500 x 500, logo always lower right (the profile photo covers the lower left):
  `perpetual` (terminal frame and ticker), `clouds-motto` and `globe-motto` (motto upper left), `tunnel-brackets` and `liquidity-brackets-light` (the bracket frame), and art-led `block` and `ridgeline`.
- **Avatars:** the mark on mint and on ink, circle-safe.
- **Genesis posters** 1080 x 1350: all eight, plus light editions of 02 Perpetual and 08 Liquidity.
- **Posts** 1080 x 1080: new thesis (bracket frame), motto ("Conviction, leveraged."), light motto ("Long ideas. Short noise.").
- **Deck:** cover, section (on mint) and a "how it works" content slide.
- **Link preview, web hero, stories** (ticker tunnel, above the clouds).
- **Product:** thesis market page 1600 x 1000.

## Voice

- Plain and confident. Short sentences, numbers over adjectives.
- Explain everything: every thesis states what it believes, what it holds, how it is weighted and when it rebalances.
- Never promise returns. Say "trade", "go long", "go short", "thesis", "index". Avoid "guaranteed", "risk-free", "moon".

## Files

- `assets/Logos`, `assets/Favicons`, `assets/Art` (Genesis), `assets/Plates` (thesis plates), `assets/Patterns`, `assets/Templates`.
- `tokens.css`, `tokens.json`.
- `code/`: the JS dither library, CSS pattern classes and the mask.
- `tools/build.py` regenerates the kit (Python with numpy, scipy, Pillow, fontTools and Playwright). `tools/renders/` caches the renders; delete it to re-render (Above the clouds takes about four minutes).
- `fonts/`: Archivo and Geist Mono (SIL OFL 1.1).
- `xLeverage Brand Board.html` and `xl-brand-board.png`: the identity on one page.
