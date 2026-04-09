# macOS Human Interface Guidelines + Liquid Glass Design Language

## Overview

Apple's macOS Human Interface Guidelines (HIG) establish design standards for creating native, intuitive applications for the macOS platform. This document combines traditional macOS HIG specifications with macOS Tahoe 26's integration of the new Liquid Glass design language, introduced at WWDC 2025.

**Liquid Glass** brings translucency, depth, and fluid responsiveness to the Mac desktop, enabling developers to create interfaces with glass-like materials that adapt to content and user interactions while maintaining the precision and efficiency macOS users expect.

---

## Color System

### Semantic Colors

macOS uses semantic colors that respect system appearance (Light, Dark, and Auto modes).

#### Standard Action Colors

| Color | Hex | RGB | Usage |
|-------|-----|-----|-------|
| Blue | #007AFF | 0, 122, 255 | Primary actions, links, focus |
| Purple | #AF52DE | 175, 82, 222 | Secondary actions, highlights |
| Indigo | #5856D6 | 88, 86, 214 | Navigation, selection states |
| Cyan | #5AC8FA | 90, 200, 250 | Information, notifications |
| Teal | #5AC8F5 | 90, 200, 245 | Communication, data |

#### Status Colors

| Color | Hex | RGB | Usage |
|-------|-----|-----|-------|
| Green | #34C759 | 52, 199, 89 | Success, confirmations |
| Red | #FF3B30 | 255, 59, 48 | Errors, destructive actions |
| Orange | #FF9500 | 255, 149, 0 | Warnings, pending states |
| Yellow | #FFCC00 | 255, 204, 0 | Caution, alerts |

#### Neutral System Colors (Light Mode)

| Color | Hex | RGB | Usage |
|-------|-----|-----|-------|
| Label | #000000 | 0, 0, 0 | Primary text |
| Secondary Label | #8E8E93 | 142, 142, 147 | Secondary text |
| Tertiary Label | #AEAEB2 | 174, 174, 178 | Tertiary text, placeholders |
| Background | #FFFFFF | 255, 255, 255 | Window backgrounds |
| Secondary Background | #F5F5F7 | 245, 245, 247 | Secondary backgrounds |
| Separator | #C7C7CC | 199, 199, 204 | Lines, dividers |

#### Neutral System Colors (Dark Mode)

| Color | Hex | RGB | Usage |
|-------|-----|-----|-------|
| Label | #FFFFFF | 255, 255, 255 | Primary text |
| Secondary Label | #EBEBF5 | 235, 235, 245 | Secondary text |
| Background | #1D1D1F | 29, 29, 31 | Window backgrounds |
| Secondary Background | #2A2A2C | 42, 42, 44 | Containers |

### Liquid Glass Color Integration

- **Light Mode**: `rgba(255, 255, 255, 0.65)` — semi-transparent white
- **Dark Mode**: `rgba(28, 28, 30, 0.72)` — semi-transparent near-black
- **Tinted variant**: Semantic color at 8–12% opacity as overlay
- **Clear mode** (transparent menu bar): `background: transparent; backdrop-filter: blur(12px);`

---

## Typography System

### Font Family

macOS uses **San Francisco (SF)** as the primary system font.

```css
font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'SF Pro Text', 'Helvetica Neue', system-ui, sans-serif;
```

### macOS Typography Scale

| Style | Size | Weight | Line Height | Usage |
|-------|------|--------|-------------|-------|
| Large Title | 26pt | Regular (400) | 32pt | Window titles |
| Title 1 | 24pt | Regular (400) | 30pt | Major section headings |
| Title 2 | 20pt | Regular (400) | 26pt | Section headings |
| Headline | 17pt | Semibold (600) | 22pt | List/column headers |
| Body | 13pt | Regular (400) | 18pt | Main body text |
| Callout | 12pt | Regular (400) | 16pt | Callout text |
| Subheadline | 11pt | Regular (400) | 16pt | Secondary labels |
| Footnote | 10pt | Regular (400) | 13pt | Fine print |
| Caption | 9pt | Regular (400) | 12pt | Minimal labels |

---

## Spacing & Layout System

### 8pt Grid Baseline

macOS adopts the same 8pt grid system as iOS for ecosystem consistency.

#### Standard Spacing Scale
`4pt, 8pt, 12pt, 16pt, 20pt, 24pt, 32pt, 40pt, 48pt, 64pt`

### Window & Component Margins

| Component | Padding / Spacing |
|-----------|------------------|
| Window margin (horizontal) | 16–20pt |
| Window margin (vertical) | 16pt |
| Button | 8–12pt horizontal, 4–6pt vertical |
| Text field | 8pt horizontal, 6pt vertical |
| Container | 16pt |
| List item | 8pt horizontal, 4pt vertical |
| Section break | 20–24pt |

### Toolbar & Window Chrome

| Component | Height |
|-----------|--------|
| Standard toolbar | 46pt |
| Compact toolbar | 34pt |
| Menu bar (standard) | 24pt |
| Menu bar (with notch) | 37pt |
| Window traffic lights spacing | 12pt from corner |

---

## Components & Specifications

### Buttons

#### Button Sizes

| Style | Height | Usage |
|-------|--------|-------|
| Regular | 22pt | Standard buttons |
| Small | 18pt | Compact toolbars |
| Mini | 16pt | Minimal space environments |

#### Button Styles

| Style | Background | Usage |
|-------|-----------|-------|
| Emphasized | Semantic color | Primary action (focused window) |
| Tinted | Semantic color (light) | Secondary action |
| Bordered | 1px semantic color | Tertiary action |
| Plain | Transparent | Text-only |

#### Liquid Glass Button

```css
.macos-liquid-glass-btn {
  background: rgba(255, 255, 255, 0.15);
  backdrop-filter: blur(20px) saturate(180%);
  -webkit-backdrop-filter: blur(20px) saturate(180%);
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 8px;
  box-shadow: 0 1px 12px rgba(0, 0, 0, 0.2);
  padding: 5px 14px;
  font-size: 13px;
  font-weight: 500;
  transition: filter 0.15s, transform 0.1s;
}
.macos-liquid-glass-btn:hover { filter: brightness(1.08); }
.macos-liquid-glass-btn:active { transform: scale(0.97); }
```

### Panels & Popovers

```css
.macos-glass-panel {
  background: rgba(255, 255, 255, 0.82);
  backdrop-filter: blur(40px) saturate(200%);
  -webkit-backdrop-filter: blur(40px) saturate(200%);
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 12px;
  box-shadow:
    0 10px 30px rgba(0, 0, 0, 0.18),
    0 1px 1px rgba(255, 255, 255, 0.5) inset;
  padding: 16px;
}

.dark .macos-glass-panel {
  background: rgba(22, 22, 26, 0.88);
  border: 1px solid rgba(255, 255, 255, 0.08);
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5);
}
```

### Table Views & Lists

| Component | Height | Usage |
|-----------|--------|-------|
| Standard row | 18pt | Default rows |
| Expanded row | 24–28pt | Two-line content |
| Header row | 20pt | Column headers |
| Separator | 1pt | Between rows |

### Sidebar & Navigation

| Property | Value |
|----------|-------|
| Standard width | 200–280pt |
| Compact width | 150–180pt |
| Item height (regular) | 26pt |
| Item height (compact) | 22pt |

#### Liquid Glass Sidebar (macOS Tahoe 26 optional)

```css
.macos-glass-sidebar {
  background: rgba(255, 255, 255, 0.60);
  backdrop-filter: blur(20px) saturate(160%);
  -webkit-backdrop-filter: blur(20px) saturate(160%);
  border-right: 1px solid rgba(0, 0, 0, 0.08);
}
.dark .macos-glass-sidebar {
  background: rgba(20, 20, 22, 0.70);
  border-right: 1px solid rgba(255, 255, 255, 0.06);
}
```

---

## Animation Principles

### Animation Durations

| Interaction | Duration | Easing |
|-------------|----------|--------|
| Fade/opacity | 150ms | ease-in-out |
| Reveal/slide | 300–350ms | ease-out |
| Spring entrance | 350ms | cubic-bezier(0.34, 1.56, 0.64, 1) |
| Window close | 200–250ms | ease-in |
| Drag/reorder | 100–150ms | linear |

### Liquid Glass Animation

```css
/* Spring entrance for panels/modals */
@keyframes springIn {
  0%   { opacity: 0; transform: scale(0.92) translateY(8px); }
  100% { opacity: 1; transform: scale(1) translateY(0); }
}
.animate-spring-in {
  animation: springIn 0.35s cubic-bezier(0.34, 1.56, 0.64, 1);
}

/* Smooth fade for tooltips/popovers */
@keyframes fadeIn {
  0%   { opacity: 0; transform: scale(0.96); }
  100% { opacity: 1; transform: scale(1); }
}
.animate-fade-in {
  animation: fadeIn 0.2s ease-out;
}
```

#### Interactive State Transitions

```css
/* Hover state */
.glass-interactive:hover {
  filter: brightness(1.06);
  transition: filter 0.15s ease;
}

/* Focus state */
.glass-interactive:focus {
  outline: none;
  box-shadow: 0 0 0 3px rgba(0, 122, 255, 0.35);
}

/* Active state */
.glass-interactive:active {
  transform: scale(0.97);
  transition: transform 0.1s ease;
}
```

---

## Liquid Glass Design Language — Full Specification

### Glass Material Composition

#### Light Mode
```css
/* Standard glass */
background: rgba(255, 255, 255, 0.65);
backdrop-filter: blur(20px) saturate(180%);
-webkit-backdrop-filter: blur(20px) saturate(180%);
border: 1px solid rgba(255, 255, 255, 0.4);
box-shadow:
  0 1px 1px rgba(255, 255, 255, 0.6) inset,
  0 4px 24px rgba(0, 0, 0, 0.1);

/* Strong glass (modals) */
background: rgba(255, 255, 255, 0.82);
backdrop-filter: blur(40px) saturate(200%);
border: 1px solid rgba(255, 255, 255, 0.5);
box-shadow: 0 20px 60px rgba(0, 0, 0, 0.18);
```

#### Dark Mode
```css
/* Standard glass */
background: rgba(28, 28, 30, 0.72);
backdrop-filter: blur(25px) saturate(180%);
-webkit-backdrop-filter: blur(25px) saturate(180%);
border: 1px solid rgba(255, 255, 255, 0.1);
box-shadow:
  0 1px 1px rgba(255, 255, 255, 0.08) inset,
  0 4px 24px rgba(0, 0, 0, 0.4);

/* Strong glass (modals) */
background: rgba(22, 22, 26, 0.88);
backdrop-filter: blur(40px) saturate(200%);
border: 1px solid rgba(255, 255, 255, 0.08);
box-shadow: 0 20px 60px rgba(0, 0, 0, 0.6);
```

### Blur Levels by Component

| Component | Blur | Saturation |
|-----------|------|-----------|
| Sidebars | 20px | 160% |
| Toolbars | 20px | 180% |
| Cards/containers | 20px | 180% |
| Popovers | 20px | 180% |
| Panels/sheets | 40px | 200% |
| Modals (full focus) | 40px | 200% |
| Menu bar | 20px | 180% |

### Background Gradients

```css
/* Light mode — Apple wallpaper inspired */
background: linear-gradient(135deg, #f0f4ff 0%, #faf0ff 50%, #f4fff0 100%);

/* Dark mode */
background: linear-gradient(135deg, #0f1017 0%, #13101a 50%, #0f1a10 100%);

/* Neutral option (no color cast) */
/* Light */ background: linear-gradient(135deg, #f5f5f7 0%, #ebebed 100%);
/* Dark  */ background: linear-gradient(135deg, #1d1d1f 0%, #2a2a2c 100%);
```

### Personalization Options (macOS Tahoe 26)

1. **Tinted looks**: Semantic color tinting on glass elements
2. **Clear aesthetic**: Reduced blur, transparent menu bar
   ```css
   .clear-menu-bar {
     background: transparent;
     backdrop-filter: blur(12px);
   }
   ```
3. **Light/Dark**: Automatic glass adaptation
4. **Custom wallpaper integration**: Glass adapts to background

---

## Inputs & Forms

### Apple-style Input (macOS scale)

```css
.macos-input {
  background: rgba(255, 255, 255, 0.8);
  border: 1px solid rgba(0, 0, 0, 0.12);
  border-radius: 6px;
  padding: 5px 10px;
  font-size: 13px;
  font-family: -apple-system, system-ui, sans-serif;
  transition: border-color 0.15s, box-shadow 0.15s;
}
.macos-input:focus {
  outline: none;
  border-color: #007AFF;
  box-shadow: 0 0 0 3px rgba(0, 122, 255, 0.18);
}

.dark .macos-input {
  background: rgba(255, 255, 255, 0.07);
  border: 1px solid rgba(255, 255, 255, 0.12);
  color: #f5f5f7;
}
.dark .macos-input:focus {
  border-color: #007AFF;
  box-shadow: 0 0 0 3px rgba(0, 122, 255, 0.25);
}
```

---

## Accessibility & Appearance

### Color Contrast Standards
- **Text**: Minimum 4.5:1 (WCAG AA)
- **Large text**: Minimum 3:1
- **UI components**: Minimum 3:1 for visible boundaries
- **Glass surfaces**: Ensure body text ≥4.5:1 against the blurred background

### Reduced Motion
```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
```

### Appearance Mode Support
- **Light**: Standard backgrounds, 65% white opacity glass
- **Dark**: Inverted text, 72% near-black opacity glass
- **High Contrast**: Increased opacity (0.9+), stronger borders

---

## Scrollbar (macOS native style)

```css
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb {
  background: rgba(0, 0, 0, 0.15);
  border-radius: 3px;
}
::-webkit-scrollbar-thumb:hover {
  background: rgba(0, 0, 0, 0.25);
}
.dark ::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.15);
}
```

---

## Window & Toolbar Best Practices

### Toolbar Design
- Icon size: 16×16pt (standard), 14×14pt (compact)
- Item padding: 8pt horizontal
- Spacing between items: 4–8pt
- Use `backdrop-filter` for sticky toolbars

### Menu Bar
- Standard height: 24pt; with notch: 37pt
- Optional Liquid Glass: transparent with 20px blur
- Items: horizontally centered, 20pt baseline

---

## Sources
- [Apple Human Interface Guidelines](https://developer.apple.com/design/human-interface-guidelines/)
- [Apple Design Resources](https://developer.apple.com/design/resources/)
- [AppKit Documentation](https://developer.apple.com/documentation/appkit/)
- [Apple Newsroom — Liquid Glass](https://www.apple.com/newsroom/2025/06/apple-introduces-a-delightful-and-elegant-new-software-design/)
- WWDC 2025 — "Liquid Glass" and "Designing for macOS Tahoe" sessions
- [CSS-Tricks — Getting Clarity on Apple's Liquid Glass](https://css-tricks.com/getting-clarity-on-apples-liquid-glass/)
