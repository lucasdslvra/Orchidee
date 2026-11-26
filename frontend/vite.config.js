import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";
import { VitePWA } from "vite-plugin-pwa";

import { BACKGROUND_COLOR, THEME_COLOR } from "./src/app/theme/colors.js";

// Django dev server, published on the loopback interface by docker-compose.dev.yml.
const API_PROXY_TARGET = process.env.VITE_API_PROXY_TARGET ?? "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: "autoUpdate",
      injectRegister: "auto",
      includeAssets: ["favicon.svg"],
      // Provisional manifest, to be completed with the visual identity (PNG icons).
      manifest: {
        name: "L’Orchidée",
        short_name: "Orchidée",
        description: "Application de l’association L’Orchidée",
        lang: "fr",
        start_url: "/",
        scope: "/",
        display: "standalone",
        theme_color: THEME_COLOR,
        background_color: BACKGROUND_COLOR,
        icons: [{ src: "favicon.svg", sizes: "any", type: "image/svg+xml", purpose: "any" }],
      },
      workbox: {
        // Only the application's own files are precached.
        globPatterns: ["**/*.{js,css,html,svg,webmanifest}"],
        navigateFallback: "/index.html",
        navigateFallbackDenylist: [/^\/api\//, /^\/admin\//, /^\/static\//],
        // No runtime caching at all: API responses are never stored on the device.
        runtimeCaching: [],
      },
    }),
  ],
  server: {
    port: 5173,
    strictPort: true,
    // Same origin for the front end and the API: the session cookie will just work.
    proxy: {
      "/api": { target: API_PROXY_TARGET },
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.js"],
    css: false,
  },
});
