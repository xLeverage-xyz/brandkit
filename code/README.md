# Code

- `xl-dither.js`: ES module, no dependencies. `dither(source, { width, fg, bg, cell, contrast, brightness, invert, hush })` returns a canvas dithered with the brand mask; defaults to mint on ink. `ditherFade(ctx, x, y, w, h, { fg, from, to, cell })` paints a dithered fade, for example under a chart line.
- `xl-patterns.css`: one class per pattern tile, e.g. `.dither-mint-on-ink-20`, `.dither-fade-down-mint-on-ink`.
- `xl-bluenoise-64.png`: the 64 x 64 blue-noise mask behind every dot in the brand.

Use `dither()` to turn any thesis image (a photo, a render, a Higgsfield generation) into a brand plate in the browser.
