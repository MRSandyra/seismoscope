---
name: SeismoScope
description: A dark geographic workspace for exploring recorded earthquake time, location, and depth.
colors:
  background: "#0B1420"
  header: "#0E1C2A"
  panel: "#102332"
  canvas: "#0C1B29"
  border: "#294052"
  text: "#EDF3F8"
  muted: "#AABAC8"
  accent: "#2EC4B6"
  accent-ink: "#071923"
  control: "#132B3B"
  control-hover: "#1D3B4D"
  control-hover-border: "#638590"
  control-active: "#173D45"
  control-active-border: "#41958E"
  active-text: "#62E0D2"
  selected-row: "#16343E"
  focus: "#73F1E3"
  link: "#6EE4D8"
  depth-negative: "#EB8FA1"
  depth-shallow: "#F2C14E"
  depth-deep: "#9D8DF1"
  depth-unknown: "#A5AFBA"
  badge-background: "#28283D"
  badge-border: "#5B6477"
  badge-text: "#D4C7FF"
  notice-background: "#282C30"
  notice-border: "#6B654E"
  notice-text: "#F5E4B2"
typography:
  headline:
    fontFamily: 'system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif'
    fontSize: "24px"
    fontWeight: 700
    letterSpacing: "-0.025em"
  title:
    fontFamily: 'system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif'
    fontSize: "15px"
    fontWeight: 700
  body:
    fontFamily: 'system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif'
    fontSize: "14px"
    fontWeight: 400
  label:
    fontFamily: 'system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif'
    fontSize: "12px"
    fontWeight: 400
  control:
    fontFamily: 'system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif'
    fontSize: "12px"
    fontWeight: 600
  measurement:
    fontFamily: 'system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif'
    fontSize: "30px"
    fontWeight: 600
    letterSpacing: "-0.03em"
rounded:
  badge: "4px"
  control: "6px"
  filter: "8px"
  panel: "9px"
  dot: "50%"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  panel: "20px"
  xl: "24px"
  xxl: "32px"
components:
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.accent-ink}"
    rounded: "{rounded.control}"
    padding: "10px 12px"
  button-secondary:
    backgroundColor: "{colors.control}"
    textColor: "{colors.text}"
    rounded: "{rounded.control}"
    padding: "10px 12px"
  button-secondary-hover:
    backgroundColor: "{colors.control-hover}"
    textColor: "{colors.text}"
    rounded: "{rounded.control}"
    padding: "10px 12px"
  button-secondary-active:
    backgroundColor: "{colors.control-active}"
    textColor: "{colors.active-text}"
    rounded: "{rounded.control}"
    padding: "10px 12px"
  input:
    backgroundColor: "{colors.control}"
    textColor: "{colors.text}"
    rounded: "{rounded.control}"
    padding: "10px 12px"
  visualization-navigation:
    backgroundColor: "transparent"
    textColor: "{colors.muted}"
    typography: "{typography.control}"
    rounded: "{rounded.control}"
    padding: "8px 12px"
  mode-badge:
    backgroundColor: "{colors.badge-background}"
    textColor: "{colors.badge-text}"
    rounded: "{rounded.badge}"
    padding: "4px 8px"
  detail-card:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.text}"
    rounded: "{rounded.panel}"
    padding: "20px"
  event-row-selected:
    backgroundColor: "{colors.selected-row}"
    textColor: "{colors.active-text}"
    padding: "14px 18px"
  notice:
    backgroundColor: "{colors.notice-background}"
    textColor: "{colors.notice-text}"
    padding: "12px 16px"
---

# Design System: SeismoScope

## Overview

**Creative North Star: "Geographic workspace"**

The implemented interface follows the user-adopted dark theme: geographic data leads, compact controls support exploration, and restrained panels keep measurements and source context legible. Local system type and a fixed depth palette give the workspace its character.

This is an operational, information-dense interface. Use the existing tonal hierarchy and direct labels when adding screens. Surface composition belongs in `.impeccable/surfaces/workspace.md`; this document records the shared visual language extracted from the implemented CSS and components.

**Key Characteristics:**

- Navy ground with flat, bordered panels.
- System typography with prominent measurements and tabular numeric data.
- Teal interaction states alongside five consistent depth categories.
- Visible keyboard focus and responsive controls.
- Data-derived geographic marks, without decorative motion or external fonts.

## Colors

Dark blue neutrals carry the workspace; teal identifies interaction, while the fixed depth palette preserves category meaning. The frontmatter is the normative palette.

### Primary

- **Exploration Teal** (`accent`): replay play control, scrubber, checkboxes, caret, brand mark, and intermediate-depth marks. Interactive and data uses share this established color.
- **Bright Teal State** (`active-text`, `focus`, `link`): distinct tokens for active control text, visible focus, and underlined source links.

### Secondary

- **Negative Rose** (`depth-negative`): depth below zero.
- **Shallow Gold** (`depth-shallow`): depth from zero to below 70 km.
- **Deep Violet** (`depth-deep`): depth at or above 300 km.
- **Unknown Gray** (`depth-unknown`): missing depth.
- **Snapshot Violet** (`badge-*`): the compact mode badge.
- **Notice Amber** (`notice-*`): explanatory, error, fallback, and refresh notices.

### Neutral

- **Navy Ground** (`background`): application background and unselected event rows.
- **Header Navy** (`header`): the compact application header.
- **Panel Navy** (`panel`): details, visual toolbar, replay, filters, and list heading.
- **Canvas Navy** (`canvas`): geographic drawing area and 2D map.
- **Structural Blue** (`border`): panel boundaries and internal divisions.
- **Pale Text** (`text`) and **Muted Blue Gray** (`muted`): primary content and supporting labels.
- **Control Blue** (`control`, `control-hover`, `control-hover-border`): normal and hovered secondary controls.
- **Active Teal Navy** (`control-active`, `control-active-border`): generic active control fill and stroke.
- **Selected Row Navy** (`selected-row`): selected event background, darker than the generic active fill so depth-colored labels remain legible.
- **Teal Ink** (`accent-ink`): dark text on the filled play control.

**The Depth Meaning Rule.** Keep the five bins identical in markers, the legend, detail indicators, and event magnitudes: below zero, zero to below 70 km, 70 to below 300 km, at least 300 km, and unavailable. Intermediate depth uses `accent`.

**The Selected Row Rule.** Selected event rows use `selected-row`; preserve the depth color of their magnitude and the separate selected-state label color.

## Typography

All roles use the frontmatter system font stack. There is no external font or distinct monospace family. Times, event identifiers, and measurements use `font-variant-numeric: tabular-nums`.

- **Headline:** the main heading uses `headline`; on narrow screens it reduces to 20 px.
- **Title:** panel titles use `title`; tertiary headings use 14 px.
- **Body:** the root uses `body`; paragraphs have a line height of 1.6. Dense detail values use 12 px and a line height of 1.5.
- **Label:** form labels and supporting copy use `label`; the label-to-field gap is 6 px. Metadata and compact chart/replay captions also use observed 10–11 px sizes.
- **Measurement:** magnitude and depth use `measurement`. Units use 14 px regular muted text. Place names use 19 px, weight 600, line height 1.35, and slightly tightened tracking.
- **Brand:** the desktop wordmark is 23 px with a bold first part and regular second part; it reduces to 21 px on narrow screens.

**The Numeric Stability Rule.** Preserve tabular figures for changing time and measurements so selection and replay do not shift the surrounding layout.

## Layout

Use a compact application header and bounded workspace. The desktop header is 76 px tall with 32 px horizontal padding. Main content has a maximum width of 1800 px, centered with padding of 26 px 32 px 16 px. The existing workspace has a flexible geographic column, a 340 px details column, and a 20 px gap. Common panel padding is 20 px; the reusable spacing steps are recorded in frontmatter.

The canvas is 440 px tall by default and 480 px from 1400 px viewport width. At 1100 px and below, horizontal main/header padding becomes 20 px, the details column becomes 300 px, and the canvas becomes 380 px. Toolbars wrap, replay headings stack, and redundant range endpoint times hide.

At 760 px and below, the workspace stacks, panels fill the available width, main padding becomes 20 px 14 px, the header wraps, and the canvas becomes 350 px. Replay controls wrap with the scrubber on a full row; filters become one column; footer content stacks. The event list scroll area is capped at 330 px on desktop and 300 px on narrow screens. The layout supports the required 390 px viewport.

## Elevation & Depth

UI depth comes from tonal layering and thin borders. The implemented interface has no box shadows, gradients, blur, or hover lift. Geographic depth is represented by actual plotted coordinates and disclosed vertical exaggeration rather than decorative panel elevation.

There are no decorative transitions or animations. Replay and camera manipulation serve data exploration. The reduced-motion media rule disables CSS animations and transitions and restores automatic scroll behavior.

**The Flat Panel Rule.** Continue the existing flat surface hierarchy; do not add shadows to imply importance.

## Shapes

Controls have gently rounded corners using `rounded.control`; visual and detail panels use `rounded.panel`; filters use `rounded.filter`; the small mode badge uses `rounded.badge`. Borders are 1 px. Dot indicators are circular. The event-list container is rounded and clipped, while its full-width rows are square and divided by thin horizontal lines. The history disclosure is a flat, square, top-divided control.

## Components

### Buttons

Secondary buttons use the control fill and structural border with 10 px 12 px padding and weight 600. Hover changes their fill and border. Generic pressed controls use the active fill, active border, and active text. The filled play control uses teal with dark ink and a minimum width of 76 px; its more specific fill stays teal on hover. Standard buttons, fields, and selects have a minimum height of 44 px. Disabled buttons use 0.5 opacity and a not-allowed cursor.

All keyboard-focusable buttons, fields, selects, and links show a 2 px focus-token outline with a 3 px offset. State changes are immediate.

### Inputs / Fields

Text inputs and selects share the secondary-control material and radius. Labels sit above fields in muted text. Inputs fill their allocated width; the caret is teal. The native replay range and checkboxes use the teal accent. Checkbox marks are 18 px rather than the ordinary control minimum. Error feedback appears in a notice; there is no custom error-border variant.

### Navigation

The visualization navigation is a compact row of 12 px semibold buttons inside a divided toolbar. The buttons retain transparent fills and borders; selected labels use active text. They expose `aria-pressed` and retain the global visible focus treatment. Narrow screens wrap the toolbar and reduce button text to 11 px.

### Chips

The mode badge is a small passive tag with violet text, fill, and border. It uses 11 px uppercase type, 0.07 em tracking, and 4 px 8 px padding. It is not a selectable filter chip.

### Cards / Containers

Detail and visual containers use the panel material, structural border, and panel radius. Detail content has 20 px padding, reduced to 18 px on narrow screens. Two prominent measurements form a two-column grid above divided metadata. The visual panel clips the toolbar, canvas, legend, and replay into one surface.

### Event Rows

Each row is a full-width button with 14 px 18 px padding and a 14 px gap. Magnitude uses 16 px weight 650 and the event's depth color; location uses 12 px, with 10 px muted time/depth metadata below. Selected rows use the dedicated selected-row fill and keep the magnitude's depth color. Selection is also indicated in the geographic views by a white marker outline or wireframe; color alone does not carry the full selection state.

### Geographic Views and Replay

Data marks share the depth palette across globe, volume, map, section, and detail. The 2D map and section retain coordinate/depth labels and text captions. Camera reset is an overlaid secondary control at the lower left. The depth volume includes orientation and exaggeration labels. Replay combines the filled play button, native scrubber, speed select, reset control, and snapshot metadata in the same bordered visual surface.

### Notices

Notices use the amber text, muted dark fill, and thin amber border with 12 px 16 px padding. Keep the actual message and any retry/reset control visible together. WebGL fallback uses this same notice language above the 2D map.

## Do's and Don'ts

### Do:

- **Do** use the frontmatter palette and system font stack for new interface surfaces.
- **Do** preserve all five depth categories and their meaning across every data view.
- **Do** retain the dedicated selected-row fill and depth-colored magnitudes together.
- **Do** keep visible keyboard focus, ordinary control minimum heights, and the narrow-screen stack.
- **Do** use tabular figures for time, event identifiers, and measurements.
- **Do** preserve source labels, explicit unknown values, and selected-state outlines alongside color.

### Don't:

- **Don't** add external fonts, decorative motion, panel shadows, or ornamental earthquake imagery.
- **Don't** substitute generic active-control fill for the selected event-row fill.
- **Don't** reuse the depth palette to imply an unimplemented hazard or prediction scale.
- **Don't** make map-only interaction the only way to select an event.
