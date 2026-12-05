# Design system — "สมุดโน้ตเพลง" (Music notebook)

The app looks like a music notebook on a desk: cream dotted paper, a blue pen, a graphite pencil, washi tape, sticky notes and a paper clip.
Every UI state is drawn with music notation (staff, notes, rests) or stationery (pencil, eraser, rubber stamp).
This style starts from `docs/design_reference/` (same layout, colours and mood characters) and adds the notebook and music details.

Source files:
- Tokens and components: `static/css/style.css` (sections 1–6)
- Doodles (inline SVG): `templates/partials/_doodles.html`
- Shared pieces (icons, music card, empty state): `templates/partials/_macros.html`

## 1. Tokens

Colours are written **only** in `:root`. Everything after it uses `var(--…)`.
Mood colours are not in CSS. Templates pass them as `--mood` from the `Mood` enum (one source of truth).

| Group | Tokens |
|---|---|
| Surfaces | `--desk` (kraft desk), `--paper`, `--card`, `--track` |
| Ink & text | `--ink` (blue pen), `--ink-hover`, `--text`, `--muted`, `--pencil` (graphite lines), `--faint` (disabled only) |
| Lines | `--rule`, `--dash`, `--margin` (red margin line), `--hole-line`, `--dot-grid` |
| Stationery | `--blush`, `--tape`, `--sticky`, `--sky`, `--mint`, `--sticky-ink-yellow/-blush/-sky/-mint` |
| Feedback | `--danger`, `--danger-line`, `--stamp` (green "saved" stamp) |

Contrast on `--paper`: `--text` 12.7:1, `--ink` 8.5:1, `--muted` 5.1:1. Also `--danger` on `--blush` 5.6:1 and `--stamp` on `--card` 7.5:1. All pass AA (4.5:1).
`--faint` is about 2.7:1, so it is used **only** for disabled things (future calendar days, disabled buttons).

### Scales

| Scale | Values |
|---|---|
| Font size | `--fs-xs` 12 · `--fs-sm` 13 · `--fs-base` 15 · `--fs-md` 17 · `--fs-lg` 20 · `--fs-xl` 24 · `--fs-2xl` 30 · `--fs-3xl` 40 · `--fs-display` 48 |
| Radius | `--r-xs` 4 (sticky notes, tape) · `--r-sm` 8 · `--r-md` 12 · `--r-lg` 18 · `--r-xl` 24 · `--r-pill` · `--r-sketch` / `--r-sketch-2` (uneven, "hand-drawn" cards) |
| Spacing | `--s-1` 4 · `--s-2` 8 · `--s-3` 12 · `--s-4` 16 · `--s-5` 24 · `--s-6` 32 · `--s-7` 40 · `--gutter` 20 (mobile page edge) |
| Motion | `--dur-fast` 120ms (hover, press) · `--dur` 180ms (appear, shake) · `--dur-slow` 320ms (pencil draw, stamp) · `--ease-out` · `--ease-spring` |
| Layers | `--z-tape` 1 · `--z-nav` 20 · `--z-toast` 40 · `--z-skip` 50 |

Fonts: **Itim** (`--font-hand`) for headings, mood names and handwriting, and **IBM Plex Sans Thai Looped** (`--font-ui`) for body text and controls.
Itim has no bold, so never set a weight on it.

## 2. Surfaces

- **Paper**: a dotted grid (`radial-gradient`) on `--paper`. On desktop, the page sits on a kraft desk with fibres, plus binder holes and a red margin line.
- **Hand-drawn card**: `border-radius: var(--r-sketch)`, plus a second, slightly rotated pencil line (`::before`). Used on summary, selected-day, panel, box, music, about, confirm and form cards.
- **Pencil underline** under every page `h1` (an SVG mask, coloured `--margin`).
- **Staff dividers** (`staff()`) between big sections, such as stats and about.

## 3. States

| State | Drawing | Where | Motion (off with reduced motion) |
|---|---|---|---|
| Hover | light pencil hatching / lighter fill | mood option, skipped day, buttons, tabs | 120ms fade or lift |
| Pressed | — | every button, day and nav item | `scale(.97)` 120ms |
| Focus | 2px **dashed** blue-pen outline, offset 3px | everything focusable | none |
| Selected | **pencil circle** drawn around it, tinted with the mood colour, note hops up | mood picker, calendar day | stroke draws in 320ms |
| Loading | **notes hopping on a staff**: "กำลังฟังเพลง…" / "กำลังจด…" | music preview, save button (`aria-busy`, disabled) | 900ms loop |
| Empty | **rest on a staff** + mood character + one action | `empty_state(variant)`: month, music, journal, missing (404), future | none |
| Error | **smudged note** + message under the field, red border, `aria-invalid`, `aria-describedby` | mood, journal, each music link; summary box at the top | 180ms shake |
| Success | **rubber stamp** "บันทึกแล้ว ♪" toast, × to close, hides after 4s | after save / delete | stamp press 320ms |
| Disabled | faded pencil sketch: dashed `--faint` border, `aria-disabled` | add-music at 3/3 ("เปิดครบ 3 ช่องแล้ว"), future days | none |
| Destructive confirm | **eraser** drawing, dashed danger border | delete page | appear 180ms |
| Streak | one **note per day** on a staff (max 7), a rest when it is 0 | Today sidebar | notes pop in one by one |
| Badge earned | coloured **die-cut sticker** (white edge, tilted) on the sticker board; a sticker line in the toast | Today (`_stickers.html`) | sticker pops in the toast; toast stays 6s |
| Signed out | **notebook cover**: label with dashed `--margin` border, staff, taped card; no tabs / nav | `/login`, `/register` (`auth.html`) | none |
| Account | email + dashed "ออกจากระบบ" pill at the right of the tab bar (desktop); account row at the end of the moods page (mobile) | `base.html`, `about.html` | press 120ms |
| Badge not yet | dashed empty outline + `2/7` and a thin progress bar | Today | none |

## 4. Accessibility checklist

- Skip link "ข้ามไปเนื้อหา" on every page
- Touch targets are at least 44px. The mood row is the only horizontal scroll on mobile.
- Errors are not shown by colour alone: there is always an icon and text, linked by `aria-describedby`.
- `prefers-reduced-motion: reduce` turns all animation and transition time to ~0. The loading notes stop moving but stay visible.
- Login/register inputs have `autocomplete` (`username`/`email`, `current-password`/`new-password`) so password managers work; the eye button has `aria-pressed` and a Thai label.
- Doodles are `aria-hidden`. The text beside them carries the meaning.

## 5. How to keep it consistent

1. Use a new colour, size, radius or duration only by adding a token in `:root` first.
2. A new empty or message state uses `empty_state(variant, text, action)`. Don't write a new layout for it.
3. A new form error should return `(field, message)` from `_friendly_error` in `app.py`, so it shows next to its field.
4. Check:
   ```bash
   # no raw hex outside :root
   awk '/^:root/{f=1} f&&/^}/{f=0;next} !f' static/css/style.css | grep -nE '#[0-9A-Fa-f]{3,8}\b'
   # only scale values
   grep -oE 'font-size: [^;]+|border-radius: [^;]+' static/css/style.css | sort | uniq -c
   ```
