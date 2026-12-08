# Anti-slop checklist

The design is reviewed visually, not only by reading code.

## Hard bans

- Gradients of any kind, especially purple/blue “AI” gradients.
- Glassmorphism, glow, neon, blurred blobs, floating cards.
- Emoji or decorative check marks in the interface.
- Lorem ipsum, “John Doe”, “Jane Doe”, “Acme Corp”, “foo/bar” as sample copy.
- Raw hex/rgb/hsl values in `app/frontend/src` outside `docs/design-system/tokens.css`.
- More than one primary accent; action color is near-black.
- Excessive pills; badges are 4 px rectangles, status is a dot + text.
- Entrance animations, hover lifts, parallax, shimmer, animated backgrounds.
- Icons used as decoration; icons only when they clarify an action (e.g. refresh).
- Card-inside-card nesting without a structural reason.

## Review workflow

1. Run `cd app/frontend && npm run lint:design && npm run build`.
2. Open the app at 1440×900 and 390×844.
3. Check the login, dashboard, empty state, error state and a narrow table.
4. Confirm:
   - the page reads without color (grayscale hierarchy still works);
   - severity is the only strong color;
   - headings, body and metadata have distinct sizes;
   - every control has a clear label and focus state;
   - no element overflows horizontally;
   - copy is domain-specific.
5. Compare the rendered result to `DESIGN.md`. If it diverges, fix the code or update the
   design system deliberately — never add a one-off style.
