# AIOutfit - AI-Powered Outfit Recommendations

A Next.js application that provides AI-powered outfit recommendations with both App Router and Pages Router support. Features include daily and travel outfit suggestions, chat functionality, and a clean, accessible UI.

## Features

- 🎯 **Daily & Travel Outfit Recommendations** - Get personalized outfit suggestions
- 💬 **Chat Interface** - Send context about your outfit needs
- 🎨 **Modern UI** - Clean, responsive design with Tailwind CSS
- ♿ **Accessible** - Full keyboard navigation and screen reader support
- 📱 **Mobile-First** - Optimized for all device sizes
- 🔄 **Dual Router Support** - Both App Router and Pages Router compatibility

## Prerequisites

Before you begin, ensure you have the following installed:

- [Node.js](https://nodejs.org/) (version 18.0 or later)
- [npm](https://www.npmjs.com/) (comes with Node.js) or [yarn](https://yarnpkg.com/)

## Installation & Setup

### 1. Clone the Repository

```bash
git clone <your-repository-url>
cd aioutfit
```

### 2. Install Dependencies

```bash
npm install
```

### 3. Run the Development Server

```bash
npm run dev
```

### 4. Open Your Browser

Navigate to [http://localhost:3000](http://localhost:3000) to see the application.

## Project Structure

```
aioutfit/
├── app/                    # App Router (Next.js 13+)
│   ├── layout.tsx         # Root layout
│   └── globals.css        # Global styles
├── pages/                 # Pages Router (traditional Next.js)
│   ├── _app.tsx          # App wrapper
│   ├── index.tsx         # Home page (/)
│   ├── login.tsx         # Login page (/login)
│   ├── daily.tsx         # Daily outfits page (/daily)
│   └── travel.tsx        # Travel outfits page (/travel)
├── components/           # Reusable React components
│   ├── Header.tsx        # Site header with navigation
│   ├── Tabs.tsx          # Accessible tab switcher
│   ├── CircleButton.tsx  # Circular CTA button
│   └── ChatDock.tsx     # Fixed bottom chat input
├── styles/               # Global styles
│   └── globals.css       # Tailwind CSS imports and custom styles
└── public/               # Static assets
```

## Available Scripts

- `npm run dev` - Start development server with Turbopack
- `npm run build` - Build the application for production
- `npm run start` - Start the production server

## Technology Stack

- **Framework**: Next.js 15.5.6 with Turbopack
- **Language**: TypeScript
- **Styling**: Tailwind CSS v4
- **Fonts**: Geist Sans & Geist Mono
- **Routing**: Both App Router and Pages Router

## Development Notes

- The application uses both App Router and Pages Router for maximum flexibility
- All components are built with accessibility in mind
- Tailwind CSS v4 is configured with PostCSS
- The chat functionality includes placeholder functions ready for API integration
- Mobile-first responsive design ensures optimal experience on all devices

## API Integration TODOs

The following functions are ready for API integration:

- `handleGetOutfit()` in `pages/index.tsx` - Connect to outfit recommendation API
- `handleSendChat()` in `pages/index.tsx` - Connect to chat/context API

## Learn More

- [Next.js Documentation](https://nextjs.org/docs)
- [Tailwind CSS Documentation](https://tailwindcss.com/docs)
- [React Accessibility Guidelines](https://reactjs.org/docs/accessibility.html)
