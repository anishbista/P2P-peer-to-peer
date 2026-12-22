# P2P Design tokens

> Shared by Django templates and Flutter theme so web and mobile match.
> Claude reads this before any UI work. Replace the placeholder values.

## Colours
| Token | Value | Use |
|-------|-------|-----|
| primary | #2563EB | main actions |
| surface | #FFFFFF | cards, sheets |
| text | #111827 | body text |
| muted | #6B7280 | secondary text |
| success | #16A34A | completed |
| warning | #D97706 | pending |
| danger | #DC2626 | failed, destructive |

## Spacing
4, 8, 12, 16, 24, 32 (px / logical px). Use only these.

## Typography
| Token | Size | Weight |
|-------|------|--------|
| h1 | 24 | 700 |
| h2 | 20 | 600 |
| body | 16 | 400 |
| caption | 13 | 400 |

## Status names and colours
| Status | Label | Colour |
|--------|-------|--------|
| pending | Pending | warning |
| completed | Completed | success |
| failed | Failed | danger |

## Components
- Button: primary / secondary / danger; 8 radius; 12×16 padding.
- Card: surface, 12 radius, 16 padding.
- Status badge: pill, label + colour from the table above.
- Amount: always with currency code, 2 decimals, right-aligned in lists.
