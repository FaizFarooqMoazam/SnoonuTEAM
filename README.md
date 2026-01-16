# Mobile-Style Web Application

A responsive web application designed to look and feel like a mobile app, built with React, TypeScript, and Vite.

## Features

- 📱 Mobile-first design with phone frame aesthetic
- 🎨 Modern UI with smooth animations
- 🧭 Bottom navigation bar (like native mobile apps)
- ⚡ Fast development with Vite
- 📘 TypeScript for type safety
- 🎯 React Router for navigation
- 💅 Custom CSS styling (no framework dependency)

## Getting Started

### Installation

```bash
npm install
```

### Development

```bash
npm run dev
```

The app will open at `http://localhost:3000` with a mobile phone frame design.

### Build

```bash
npm run build
```

### Preview Production Build

```bash
npm run preview
```

## Project Structure

```
src/
├── components/
│   ├── MobileContainer.tsx    # Phone frame wrapper
│   ├── BottomNav.tsx          # Bottom navigation
│   ├── Button.tsx             # Button component
│   └── Card.tsx               # Card component
├── screens/
│   ├── HomeScreen.tsx         # Home page
│   ├── ProfileScreen.tsx      # Profile page
│   └── SettingsScreen.tsx     # Settings page
├── styles/
│   ├── global.css             # Global styles
│   ├── MobileContainer.css    # Mobile frame styles
│   ├── BottomNav.css          # Navigation styles
│   ├── Button.css             # Button styles
│   ├── Card.css               # Card styles
│   └── Screens.css            # Screen styles
├── App.tsx                    # Main app component
└── main.tsx                   # Entry point
```

## Customization

### Colors

The app uses a purple gradient theme. To customize, edit the gradient in `src/styles/global.css`:

```css
background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
```

### Mobile Frame Size

Adjust the frame dimensions in `src/styles/MobileContainer.css`:

```css
.mobile-device {
  max-width: 390px;  /* iPhone 12/13/14 width */
  height: 844px;     /* iPhone 12/13/14 height */
}
```

### Adding New Screens

1. Create a new component in `src/screens/`
2. Add a route in `src/App.tsx`
3. Add a navigation item in `src/components/BottomNav.tsx`

## Technologies

- **React 18** - UI library
- **TypeScript** - Type safety
- **Vite** - Build tool
- **React Router** - Navigation
- **CSS3** - Styling
