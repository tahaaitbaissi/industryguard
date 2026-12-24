# Anti-slop checklist

Review visually, not only by reading code.

## Hard bans

- CSS gradients of any kind (`linear-gradient`, `radial-gradient`, conic).
- Glassmorphism (`backdrop-blur`), neon glow, blurred blobs, decorative illustrations.
- Emoji in navigation, badges, table headers or empty states.
- Purple/blue decorative gradients; accent blue is only a primary action.
- More than one accent color; status colors are the only other strong color.
- Status dots, pills, bordered badges and icon-only state markers: states are plain
  sentence-case text labels in a muted tone.
- Dark "telemetry" chrome, glowing indicators, uppercase letterspaced micro-labels and
  monospace body text: the UI is light, flat and sentence-case.
- Raw hex/rgb/hsl values in `app/frontend/src` outside the token file.
- Lorem ipsum, `John Doe`, `Acme Corp`, `foo/bar` sample copy.
- Entrance animations, hover lifts, parallax, shimmer, animated backgrounds.
- Duplicate date pickers or filter bars inside KPI cards.
- Card-inside-card nesting without a structural reason.

## Review workflow

1. `cd app/frontend && npm run lint:design && npm run build`.
2. Open the app at 1440×900 and 390×844.
3. Check login, overview, alert queue, sites, assets, work orders, empty state and error
   state; open an alert drawer.
4. Confirm grayscale hierarchy still works, status colors are the only strong colors,
   tables stay dense at 40 px rows, and no content overflows.
5. Compare against `DESIGN.md`; fix code or update the design system deliberately.

## Plain internal tool direction (December 2026)

- No monograms, logo blocks or decorative brand marks inside the app shell.
- No icon per navigation item, no avatar circles, no badge walls in the shell.
- White canvas, thin square borders, system font stack, 2 px radii at most.
- Marketing copy and product slogans are banned: labels describe the data or the action.
