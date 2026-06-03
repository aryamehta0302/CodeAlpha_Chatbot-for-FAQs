---
name: RAG-ScaleX
colors:
  surface: '#141313'
  surface-dim: '#141313'
  surface-bright: '#3a3939'
  surface-container-lowest: '#0e0e0e'
  surface-container-low: '#1c1b1b'
  surface-container: '#201f1f'
  surface-container-high: '#2b2a2a'
  surface-container-highest: '#353434'
  on-surface: '#e5e2e1'
  on-surface-variant: '#c8c5ca'
  inverse-surface: '#e5e2e1'
  inverse-on-surface: '#313030'
  outline: '#919095'
  outline-variant: '#47464a'
  surface-tint: '#c8c6c8'
  primary: '#c8c6c8'
  on-primary: '#313032'
  primary-container: '#09090b'
  on-primary-container: '#7a787b'
  inverse-primary: '#5f5e60'
  secondary: '#c8c6c9'
  on-secondary: '#303033'
  secondary-container: '#47464a'
  on-secondary-container: '#b6b4b8'
  tertiary: '#cec4c4'
  on-tertiary: '#352f2f'
  tertiary-container: '#0c0808'
  on-tertiary-container: '#7f7777'
  error: '#ffb4ab'
  on-error: '#690005'
  error-container: '#93000a'
  on-error-container: '#ffdad6'
  primary-fixed: '#e5e1e4'
  primary-fixed-dim: '#c8c6c8'
  on-primary-fixed: '#1c1b1d'
  on-primary-fixed-variant: '#474649'
  secondary-fixed: '#e4e1e5'
  secondary-fixed-dim: '#c8c6c9'
  on-secondary-fixed: '#1b1b1e'
  on-secondary-fixed-variant: '#47464a'
  tertiary-fixed: '#ebe0df'
  tertiary-fixed-dim: '#cec4c4'
  on-tertiary-fixed: '#1f1a1a'
  on-tertiary-fixed-variant: '#4c4545'
  background: '#141313'
  on-background: '#e5e2e1'
  surface-variant: '#353434'
typography:
  display-lg:
    fontFamily: Geist
    fontSize: 48px
    fontWeight: '600'
    lineHeight: 56px
    letterSpacing: -0.02em
  headline-sm:
    fontFamily: Geist
    fontSize: 24px
    fontWeight: '500'
    lineHeight: 32px
    letterSpacing: -0.01em
  headline-sm-mobile:
    fontFamily: Geist
    fontSize: 20px
    fontWeight: '500'
    lineHeight: 28px
  body-md:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  body-sm:
    fontFamily: Inter
    fontSize: 13px
    fontWeight: '400'
    lineHeight: 18px
  mono-code:
    fontFamily: JetBrains Mono
    fontSize: 13px
    fontWeight: '450'
    lineHeight: 20px
  label-caps:
    fontFamily: Inter
    fontSize: 11px
    fontWeight: '600'
    lineHeight: 16px
    letterSpacing: 0.05em
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  base: 4px
  xs: 0.25rem
  sm: 0.5rem
  md: 1rem
  lg: 1.5rem
  xl: 2.5rem
  container-margin: 2rem
  gutter: 1rem
---

## Brand & Style
The design system for this platform prioritizes technical authority, operational clarity, and high-performance density. It is built for engineers and data scientists who require a focused environment to orchestrate complex RAG (Retrieval-Augmented Generation) workflows. 

The aesthetic is **Strict Minimalism**. It draws inspiration from modern developer tooling, utilizing a deep charcoal canvas with a "wireframe-plus" philosophy. Visual interest is derived not from decoration, but from the precision of typography, the rhythm of the grid, and the intentional use of structural borders. The emotional response should be one of control, reliability, and sophisticated utility.

## Colors
The palette is rooted in a monochromatic scale to minimize cognitive load, punctuated by a single Indigo accent for primary actions.

- **Base Surfaces:** The primary background is a deep black (#09090b). Secondary surfaces like sidebars use a slightly lighter zinc (#18181b).
- **Borders:** Structural integrity is maintained through low-contrast borders (#27272a). This replaces shadows as the primary means of separation.
- **Accents:** Indigo (#6366f1) is used exclusively for interactive states and primary call-to-actions.
- **Status:** Functional colors (Success, Error, Warning, Info) utilize high-chroma but small-footprint applications to ensure they signal effectively without breaking the dark aesthetic.

## Typography
The typography system uses a tiered approach to distinguish between navigation, content, and data.

- **Geist** is used for headlines to provide a modern, technical edge with its geometric precision.
- **Inter** handles the bulk of the interface for its peerless readability at small scales and neutral character.
- **JetBrains Mono** is reserved for technical data, JSON outputs, and vector dimensions to emphasize the platform's RAG-centric nature.

**Hierarchy Note:** Keep body text at 14px for standard density. For data-heavy tables, drop to 13px with tight line-heights.

## Layout & Spacing
This design system utilizes a **Fixed Grid** model for main dashboards and a **Fluid Content Area** for documentation and logs.

- **Grid:** 12-column system with a 1200px max-width for primary views.
- **Density:** High. Use `sm` (8px) and `md` (16px) spacing for most internal component padding.
- **Sidebars:** Fixed at 240px or 280px depending on nesting depth.
- **Breakpoints:**
  - **Mobile (<768px):** Single column, 1rem margins.
  - **Tablet (768px - 1024px):** 1.5rem margins, collapsible sidebars.
  - **Desktop (>1024px):** 12-column grid, permanent navigation.

## Elevation & Depth
In this design system, depth is achieved through **Tonal Layering** rather than traditional shadows.

1. **Level 0 (Base):** #09090b - The global background.
2. **Level 1 (Sidebar/In-set):** #18181b - Used for secondary navigation or sidebars.
3. **Level 2 (Cards/Dialogs):** #18181b with a #27272a border - Primary content containers.
4. **Level 3 (Popovers/Tooltips):** #18181b with a subtle 1px border and a very soft, high-blur black shadow (0 10px 15px -3px rgba(0,0,0,0.5)).

Interactions use subtle background shifts (e.g., a button becoming slightly lighter on hover) rather than physical lift.

## Shapes
The shape language is disciplined and professional. 

- **Primary Radius:** 6px (Standard components like inputs and buttons).
- **Secondary Radius:** 8px (Large cards or modular containers).
- **Interactive States:** Hovering over list items or menu options should use a 4px radius highlight.

Avoid full pill-shaped buttons except for very specific "New Project" actions if a high-contrast visual cue is required.

## Components

### Buttons
- **Primary:** Solid #6366f1 background, white text. No gradient. 6px radius.
- **Secondary:** Transparent background, #27272a border, white text. Background shifts to #1e1e20 on hover.
- **Ghost:** Transparent background, gray text. Background shifts to #18181b on hover.

### Inputs
- **Base:** #09090b background, 1px #27272a border. Focus state: Border changes to #6366f1 with no outer glow.
- **Monospace Input:** Used for RAG query debugging or prompt engineering fields.

### Cards
- **Structure:** 1px solid #27272a border. No shadow. 8px radius. Header and footer separated by internal 1px dividers.

### Chips & Badges
- **Status Chips:** Small, 12px height text. Use a low-opacity version of the status color as a background (e.g., Success: 10% emerald background, 100% emerald text).

### Data Tables
- **Header:** #18181b background, uppercase 11px label font.
- **Rows:** Border-bottom 1px #1e1e1e. No alternating row colors; use hover highlights for row tracking.