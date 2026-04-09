# iOS Human Interface Guidelines + Liquid Glass Design Language

## Overview

Apple's iOS Human Interface Guidelines (HIG) provide comprehensive design standards for creating consistent, accessible, and intuitive user experiences across iOS, iPadOS, and related platforms. This document combines traditional HIG specifications with iOS 26's revolutionary Liquid Glass design language, introduced at WWDC 2025.

**Liquid Glass** is a translucent material that reflects and refracts surrounding content while dynamically transforming to bring focus to user interactions. It combines the optical qualities of glass with fluid, responsive behavior unique to Apple's platforms.

---

## Color System

### Primary Semantic Colors

iOS uses semantic colors that automatically adapt to Light and Dark modes, ensuring consistency and accessibility across all applications.

#### Standard Action Colors

| Color | Hex | RGB | Usage |
|-------|-----|-----|-------|
| Blue | #007AFF | 0, 122, 255 | Primary actions, links, focus states |
| Purple | #AF52DE | 175, 82, 222 | Secondary actions, highlights |
| Indigo | #5856D6 | 88, 86, 214 | Navigation, selected states |
| Cyan | #5AC8FA | 90, 200, 250 | Information, notifications |

#### Status Colors

| Color | Hex | RGB | Usage |
|-------|-----|-----|-------|
| Green | #34C759 | 52, 199, 89 | Success, confirmations, enabled states |
| Red | #FF3B30 | 255, 59, 48 | Errors, destructive actions, danger |
| Orange | #FF9500 | 255, 149, 0 | Warnings, pending states, caution |
| Yellow | #FFCC00 | 255, 204, 0 | Caution, important notices |

#### Neutral Grays (Light Mode)

| Color | Hex | RGB | Usage |
|-------|-----|-----|-------|
| Primary Label | #000000 | 0, 0, 0 | Main text, primary content |
| Secondary Label | #8E8E93 | 142, 142, 147 | Secondary text, icons |
| Tertiary Label | #AEAEB2 | 174, 174, 178 | Placeholder text, disabled states |
| Quaternary Label | #C7C7CC | 199, 199, 204 | Borders, separators |
| System Background | #FFFFFF | 255, 255, 255 | Primary backgrounds |
| Secondary Background | #F2F2F7 | 242, 242, 247 | Grouped content backgrounds |

#### Neutral Grays (Dark Mode)

| Color | Hex | RGB | Usage |
|-------|-----|-----|-------|
| Primary Label | #FFFFFF | 255, 255, 255 | Main text |
| Secondary Label | #EBEBF5 | 235, 235, 245 | Secondary text |
| Tertiary Label | #BCBCC7 | 188, 188, 199 | Tertiary info |
| System Background | #000000 | 0, 0, 0 | Primary dark background |
| Secondary Background | #1C1C1E | 28, 28, 30 | Cards, containers |

### Liquid Glass Color Integration

Liquid Glass components use tinted overlays on the base semantic color palette:

- **Light Mode Tint**: `rgba(255, 255, 255, 0.15)` base transparency
- **Dark Mode Tint**: `rgba(255, 255, 255, 0.05)` reduced transparency for contrast
- **Semantic Tinting**: Colors automatically tint Liquid Glass surfaces while maintaining glass effect

---

## Typography System

### Font Family

Apple's typography system uses **San Francisco (SF)** fonts, the system-wide typeface designed for maximum readability and clarity.

- **SF Pro Display**: Used for sizes 20pt and above
- **SF Pro Text**: Used for sizes 19pt and below
- **SF Mono**: Monospaced font for code and technical content
- **New York**: Optional serif font for special emphasis

### CSS Font Stack

```css
font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'SF Pro Text', 'Helvetica Neue', system-ui, sans-serif;
```

### Typography Scale

All sizes support **Dynamic Type** for user accessibility.

#### Standard iOS Text Styles

| Style | Size | Weight | Line Height | Usage |
|-------|------|--------|-------------|-------|
| Large Title | 34pt | Regular (400) | 41pt | Page titles, main headings |
| Title 1 | 28pt | Regular (400) | 34pt | Section titles, primary headings |
| Title 2 | 22pt | Regular (400) | 28pt | Subsection titles |
| Title 3 | 20pt | Regular (400) | 25pt | Tertiary headings |
| Headline | 17pt | Semibold (600) | 22pt | List headers, important labels |
| Body | 17pt | Regular (400) | 22pt | Main body text, standard content |
| Callout | 16pt | Regular (400) | 21pt | Callout text |
| Subheadline | 15pt | Regular (400) | 20pt | Secondary labels |
| Footnote | 13pt | Regular (400) | 18pt | Fine print |
| Caption 1 | 12pt | Regular (400) | 16pt | Minor labels, timestamps |
| Caption 2 | 11pt | Regular (400) | 13pt | Smallest labels, metadata |

---

## Spacing & Layout System

### 8pt Grid Baseline

iOS uses an **8pt grid system** as the foundation for all spacing measurements.

#### Standard Spacing Scale
`4pt, 8pt, 12pt, 16pt, 20pt, 24pt, 32pt, 40pt, 48pt, 64pt`

### Component Padding

| Component | Padding |
|-----------|---------|
| Button (horizontal) | 16pt minimum |
| Button (vertical) | 12pt minimum |
| Card/Container | 16pt |
| List Item | 16pt sides, 12pt top/bottom |
| Modal | 20pt |
| Navigation Bar | 16pt horizontal |

---

## Components & Specifications

### Buttons

#### Minimum Touch Target
**44×44 pt** (Apple's accessibility standard)

#### Button Styles

| Style | Background | Border | Height | Usage |
|-------|-----------|--------|--------|-------|
| Filled | Semantic color | None | 50pt | Primary actions |
| Tinted | Semantic color (10% opacity) | None | 50pt | Secondary actions |
| Bordered | Transparent | Semantic color (1px) | 50pt | Tertiary actions |
| Plain | Transparent | None | 44pt | Text-only actions |

#### Liquid Glass Button Specifications

```css
.liquid-glass-button {
  background: rgba(255, 255, 255, 0.15);
  backdrop-filter: blur(20px) saturate(180%);
  -webkit-backdrop-filter: blur(20px) saturate(180%);
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 12px;
  box-shadow: 0px 1px 12px rgba(0, 0, 0, 0.25);
  padding: 12px 20px;
  font-weight: 600;
  transition: filter 0.15s ease, transform 0.1s ease;
}
.liquid-glass-button:hover { filter: brightness(1.1); }
.liquid-glass-button:active { transform: scale(0.97); }
```

### Cards

#### Card Styling

| Property | Value |
|----------|-------|
| Corner radius | 16pt |
| Padding | 16pt |
| Shadow (light) | `0 4px 20px rgba(0,0,0,0.08)` |
| Shadow (dark) | `0 4px 20px rgba(0,0,0,0.3)` |

#### Liquid Glass Card Specifications

```css
.liquid-glass-card {
  background: rgba(255, 255, 255, 0.65);
  backdrop-filter: blur(20px) saturate(180%);
  -webkit-backdrop-filter: blur(20px) saturate(180%);
  border: 1px solid rgba(255, 255, 255, 0.4);
  border-radius: 16px;
  box-shadow: 0 1px 1px rgba(255,255,255,0.6) inset, 0 4px 24px rgba(0,0,0,0.1);
}

/* Dark mode */
.dark .liquid-glass-card {
  background: rgba(28, 28, 30, 0.72);
  border: 1px solid rgba(255, 255, 255, 0.1);
  box-shadow: 0 1px 1px rgba(255,255,255,0.08) inset, 0 4px 24px rgba(0,0,0,0.4);
}
```

### Navigation Bars

#### Navigation Bar Height
- **Standard**: 44pt (iPhone)
- **With large title**: 96pt

#### Liquid Glass Navigation Bar

```css
.liquid-glass-navbar {
  background: rgba(255, 255, 255, 0.72);
  backdrop-filter: blur(20px) saturate(180%);
  -webkit-backdrop-filter: blur(20px) saturate(180%);
  border-bottom: 1px solid rgba(255, 255, 255, 0.3);
}

.dark .liquid-glass-navbar {
  background: rgba(28, 28, 30, 0.80);
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}
```

### Modals & Sheets

#### Modal Specifications

```css
.liquid-glass-modal {
  background: rgba(255, 255, 255, 0.82);
  backdrop-filter: blur(40px) saturate(200%);
  -webkit-backdrop-filter: blur(40px) saturate(200%);
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 24px;
  box-shadow: 0 20px 60px rgba(0,0,0,0.18);
}

.dark .liquid-glass-modal {
  background: rgba(22, 22, 26, 0.88);
  border: 1px solid rgba(255, 255, 255, 0.08);
  box-shadow: 0 20px 60px rgba(0,0,0,0.6);
}
```

---

## Animation Principles

### Animation Durations

| Interaction | Duration | Easing |
|-------------|----------|--------|
| Short (fade, scale) | 150–200ms | ease-in-out |
| Standard (slide, reveal) | 300–350ms | ease-out |
| Spring entrance | 350ms | cubic-bezier(0.34, 1.56, 0.64, 1) |
| Dismissal | 200–250ms | ease-in |

### Liquid Glass Animation Behaviors

#### Spring Entrance (modals, panels)
```css
@keyframes springIn {
  0%   { opacity: 0; transform: scale(0.92) translateY(8px); }
  100% { opacity: 1; transform: scale(1) translateY(0); }
}
.animate-spring-in {
  animation: springIn 0.35s cubic-bezier(0.34, 1.56, 0.64, 1);
}
```

#### Fade Up (cards, list items)
```css
@keyframes fadeUp {
  0%   { opacity: 0; transform: translateY(12px); }
  100% { opacity: 1; transform: translateY(0); }
}
.animate-fade-up {
  animation: fadeUp 0.3s ease-out;
}
```

#### Card Hover Lift
```css
.card-lift {
  transition: transform 0.2s cubic-bezier(0.34, 1.56, 0.64, 1), box-shadow 0.2s ease;
}
.card-lift:hover {
  transform: translateY(-2px) scale(1.01);
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.12);
}
```

#### Interactive Scale (tap feedback)
```css
.interactive {
  transition: transform 0.1s ease;
}
.interactive:active {
  transform: scale(0.97);
}
```

### Accessible Animation
```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
```

---

## Liquid Glass Design Language — Full Specification

### Glass Material Composition

#### Translucency Properties

**Light Mode:**
```css
background: rgba(255, 255, 255, 0.65);
backdrop-filter: blur(20px) saturate(180%);
-webkit-backdrop-filter: blur(20px) saturate(180%);
border: 1px solid rgba(255, 255, 255, 0.4);
box-shadow:
  0 1px 1px rgba(255, 255, 255, 0.6) inset,
  0 4px 24px rgba(0, 0, 0, 0.1);
```

**Dark Mode:**
```css
background: rgba(28, 28, 30, 0.72);
backdrop-filter: blur(25px) saturate(180%);
-webkit-backdrop-filter: blur(25px) saturate(180%);
border: 1px solid rgba(255, 255, 255, 0.1);
box-shadow:
  0 1px 1px rgba(255, 255, 255, 0.08) inset,
  0 4px 24px rgba(0, 0, 0, 0.4);
```

**Strong Glass (modals, overlays):**
```css
background: rgba(255, 255, 255, 0.82);
backdrop-filter: blur(40px) saturate(200%);
-webkit-backdrop-filter: blur(40px) saturate(200%);
border: 1px solid rgba(255, 255, 255, 0.5);
box-shadow: 0 20px 60px rgba(0, 0, 0, 0.18);
```

### Blur Levels by Component

| Component | Blur | Saturation |
|-----------|------|-----------|
| Cards | 20px | 180% |
| Navigation bars | 20px | 180% |
| Popovers/dropdowns | 20px | 180% |
| Modals/sheets | 40px | 200% |
| Floating buttons | 18px | 160% |

### Background Gradients (Apple-style)

**Light mode wallpaper-inspired:**
```css
background: linear-gradient(135deg, #f0f4ff 0%, #faf0ff 50%, #f4fff0 100%);
```

**Dark mode:**
```css
background: linear-gradient(135deg, #0f1017 0%, #13101a 50%, #0f1a10 100%);
```

---

## Inputs & Forms

### Apple-style Input

```css
.apple-input {
  background: rgba(255, 255, 255, 0.7);
  border: 1px solid rgba(0, 0, 0, 0.12);
  border-radius: 10px;
  padding: 10px 14px;
  font-size: 15px;
  transition: border-color 0.15s, box-shadow 0.15s;
}
.apple-input:focus {
  outline: none;
  border-color: #007AFF;
  box-shadow: 0 0 0 3px rgba(0, 122, 255, 0.18);
}

/* Dark mode */
.dark .apple-input {
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.12);
  color: #f5f5f7;
}
.dark .apple-input:focus {
  border-color: #007AFF;
  box-shadow: 0 0 0 3px rgba(0, 122, 255, 0.25);
}
```

---

## Scrollbar (macOS/Safari style)

```css
::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}
::-webkit-scrollbar-track {
  background: transparent;
}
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
.dark ::-webkit-scrollbar-thumb:hover {
  background: rgba(255, 255, 255, 0.25);
}
```

---

## Accessibility

### Color Contrast Requirements
- **Normal text**: Minimum 4.5:1 contrast ratio (WCAG AA)
- **Large text** (18pt+ or 14pt+ bold): Minimum 3:1 ratio
- **UI components**: Minimum 3:1 for visible boundaries

### Dark Mode Adaptations
- Increase blur strength: 20px → 25px
- Reduce opacity: 0.65 → 0.72 (for dark backgrounds)
- Ensure text remains ≥4.5:1 contrast against glass surfaces

---

## Sources
- [Apple Human Interface Guidelines](https://developer.apple.com/design/human-interface-guidelines/)
- [Apple Newsroom — Liquid Glass announcement](https://www.apple.com/newsroom/2025/06/apple-introduces-a-delightful-and-elegant-new-software-design/)
- WWDC 2025 — "Liquid Glass" session
- [CSS-Tricks — Getting Clarity on Apple's Liquid Glass](https://css-tricks.com/getting-clarity-on-apples-liquid-glass/)
