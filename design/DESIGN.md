# Design Direction

P7 is a travel product, not a dashboard. The interface should feel like a well-made map
on a desk in good window light: calm surfaces, precise geometry, one confident accent.

## Visual world

- **Maps + window light.** Paper-like neutrals, hairline borders, soft elevation, and
  generous negative space make place and journey the subject.
- **One accent.** A cool cobalt/sky used for intent, focus, and live position only
  (target ~2% of a screen). Everything else is ink on neutral.
- **Type.** Geist/Inter for UI, JetBrains Mono for data, coordinates, and labels.
- **Icons.** Lucide only, 16 or 18 px, 1.5 stroke.
- **Motion.** Fast and physical. `cubic-bezier(0.22, 1, 0.36, 1)`, 150-220 ms, no bounce.

## Tokens

Defined in [`packages/ui/src/tokens.css`](../packages/ui/src/tokens.css) and mapped into
Tailwind in [`apps/web/app/globals.css`](../apps/web/app/globals.css).

| Token | Purpose |
| --- | --- |
| `--ink-*` | Neutral ramp: backgrounds, surfaces, text, hairlines |
| `--accent`, `--accent-contrast` | Single cool accent and text on it |
| `--radius-control`, `--radius-card` | 8-10 px controls, 12-16 px cards |
| `--duration-*`, `--ease-out` | Motion scale and canonical easing |
| `--space-*` | 4 px spacing scale |

## Rules

- No gradients as decoration, no glows, no emoji labels, no shouty copy.
- One primary action per view; secondary actions are quiet.
- Prefer hairline structure over heavy cards and shadows.
- Show the product: maps, place names, routes, prices, and real content.
- Every screen must survive a redline pass: spacing, color, icons, copy, type,
  layout, details, visuals, motion.

## Attribution

The design process uses [unslop](https://github.com/heydamir/unslop) by
Damir Sokolovsky ([@heydamir](https://x.com/heydamir)), licensed CC BY 4.0.
The skill is vendored at [`.agents/skills/unslop`](../.agents/skills/unslop)
with its license. unslop is a review/design layer, not a UI foundation.
