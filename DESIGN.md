---
version: alpha
name: Driftmap Impact Command Center
description: Precision enterprise change intelligence on a dark operations canvas.
colors:
  canvas: "#08090B"
  panel: "#0F1115"
  surface: "#151820"
  surfaceRaised: "#1B1F2A"
  textPrimary: "#F7F8F8"
  textSecondary: "#A5ABB8"
  textMuted: "#6D7380"
  border: "#2A2F3A"
  borderSubtle: "#1D222B"
  accent: "#8B8CFF"
  accentStrong: "#7170FF"
  success: "#43D17A"
  warning: "#F2B84B"
  danger: "#FF6B7A"
  info: "#54B9FF"
typography:
  display:
    fontFamily: Inter
    fontSize: 3rem
    fontWeight: 600
    lineHeight: 1.02
    letterSpacing: "-0.04em"
  h1:
    fontFamily: Inter
    fontSize: 2rem
    fontWeight: 600
    lineHeight: 1.15
    letterSpacing: "-0.03em"
  h2:
    fontFamily: Inter
    fontSize: 1.25rem
    fontWeight: 600
    lineHeight: 1.3
    letterSpacing: "-0.015em"
  body:
    fontFamily: Inter
    fontSize: 0.9375rem
    fontWeight: 400
    lineHeight: 1.55
    letterSpacing: "-0.005em"
  label:
    fontFamily: Inter
    fontSize: 0.75rem
    fontWeight: 600
    lineHeight: 1.4
    letterSpacing: "0.08em"
  mono:
    fontFamily: JetBrains Mono
    fontSize: 0.75rem
    fontWeight: 500
    lineHeight: 1.5
    letterSpacing: "0em"
rounded:
  sm: 6px
  md: 10px
  lg: 16px
  xl: 22px
  pill: 999px
spacing:
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 32px
  xxl: 48px
components:
  button-primary:
    backgroundColor: "{colors.accentStrong}"
    textColor: "{colors.textPrimary}"
    rounded: "{rounded.md}"
    padding: 12px
  button-primary-hover:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.textPrimary}"
    rounded: "{rounded.md}"
    padding: 12px
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.textSecondary}"
    rounded: "{rounded.md}"
    padding: 10px
  card:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.textPrimary}"
    rounded: "{rounded.lg}"
    padding: 20px
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.textPrimary}"
    rounded: "{rounded.md}"
    padding: 14px
  badge-danger:
    backgroundColor: "{colors.danger}"
    textColor: "{colors.canvas}"
    rounded: "{rounded.pill}"
    padding: 6px
  badge-success:
    backgroundColor: "{colors.success}"
    textColor: "{colors.canvas}"
    rounded: "{rounded.pill}"
    padding: 6px
---

## Overview

DRIFTMAP is an enterprise operations product, not a marketing site. The interface should feel like a calm, precise mission-control surface: dark-native, information-dense, and immediately legible. The visual language combines Linear's disciplined luminance hierarchy with the urgency cues of an incident-management console. Violet is reserved for interaction; red, amber, and green communicate governance outcomes only.

## Colors

- **Canvas** is near-black with a cool undertone. It creates depth without pure-black harshness.
- **Panel and surface** establish hierarchy through luminance, not heavy shadows.
- **Accent violet** appears on primary actions, active tabs, selected graph nodes, and focus rings.
- **Danger, warning, and success** are semantic. Never use them decoratively.
- Text follows three levels: primary for conclusions, secondary for explanation, muted for metadata.
- All primary text/surface combinations must meet WCAG AA contrast.

## Typography

Inter carries the interface with tight display tracking and restrained weights. JetBrains Mono is used for run IDs, timing, costs, dependency paths, and machine-readable metadata. Headlines are compact; body copy has relaxed line height. Uppercase labels use the label token sparingly for section eyebrows and status taxonomy.

## Layout

The desktop shell uses a 256px navigation rail, a flexible analysis workspace, and optional contextual history. Content is aligned to an 8px grid with a 1440px practical maximum. The analysis composer remains above results. Metric cards form a five-column strip on wide screens, two columns on tablets, and one column on mobile. Results use progressive disclosure: decision first, blast radius second, evidence after.

## Elevation & Depth

Surfaces step from canvas to panel to raised surface. Borders are one-pixel cool-gray lines with subtle violet focus rings. Avoid large conventional drop shadows. Use a soft ambient violet glow only behind the primary analysis composer and selected graph nodes.

## Shapes

Functional controls use 10px corners. Major panels use 16px. Status pills are fully rounded. Graph nodes use 12px corners with a thin semantic edge. Avoid excessive capsules and avoid rounded containers nested more than two levels deep.

## Components

- **Navigation rail:** fixed hierarchy, live agent status, recent runs, repository link.
- **Change composer:** large textarea, example scenarios, character count, one dominant Analyze action.
- **Decision banner:** the first result element; semantic color and explicit proceed/block language.
- **Metric cards:** label, value, concise context; never chartjunk.
- **Blast-radius map:** target at center-left, dependencies layered by distance, semantic severity border.
- **Risk cards:** contractual and regulatory evidence with owner, control, and mitigation.
- **Agent trace:** numbered vertical timeline with latency and estimated cost in monospace.
- **Loading state:** five-agent progress sequence, not an indeterminate spinner alone.

## Do's and Don'ts

### Do

- Put the decision gate above all detailed evidence.
- Preserve readable density with 8px rhythm and restrained dividers.
- Make keyboard focus visible with violet rings.
- Use plain operational language: “Blocked,” “Approval required,” “Manual validation required.”
- Keep mobile flows fully functional, with the navigation rail collapsing into a top bar.

### Don't

- Don't use rainbow gradients, glassmorphism everywhere, or decorative 3D art.
- Don't hide risk behind tabs before showing the decision.
- Don't treat zero matches as success.
- Don't use color as the only signal; pair it with text and iconography.
- Don't expose raw JSON as the primary experience.
