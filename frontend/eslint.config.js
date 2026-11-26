import js from "@eslint/js";
import prettier from "eslint-config-prettier";
import { defineConfig, globalIgnores } from "eslint/config";
import jsxA11y from "eslint-plugin-jsx-a11y";
import react from "eslint-plugin-react";
import reactHooks from "eslint-plugin-react-hooks";
import reactRefresh from "eslint-plugin-react-refresh";
import globals from "globals";

const STORAGE_MESSAGE = "Nothing may be stored on the device (CONVENTIONS.md §5).";
const FETCH_MESSAGE = "Call the API through the hooks of src/api/queries (CONVENTIONS.md §5).";

const noBrowserStorageGlobals = ["localStorage", "sessionStorage", "indexedDB"].map((name) => ({
  name,
  message: STORAGE_MESSAGE,
}));

const noBrowserStorageProperties = ["window", "globalThis", "self"].flatMap((object) =>
  ["localStorage", "sessionStorage", "indexedDB"].map((property) => ({
    object,
    property,
    message: STORAGE_MESSAGE,
  })),
);

const noDirectFetchProperties = ["window", "globalThis", "self"].map((object) => ({
  object,
  property: "fetch",
  message: FETCH_MESSAGE,
}));

export default defineConfig([
  globalIgnores(["dist", "dev-dist", "coverage", "src/api/generated"]),
  {
    files: ["**/*.{js,jsx}"],
    extends: [js.configs.recommended],
    languageOptions: {
      ecmaVersion: "latest",
      sourceType: "module",
    },
  },
  {
    files: ["*.config.js"],
    languageOptions: { globals: globals.node },
  },
  {
    files: ["src/**/*.{js,jsx}"],
    extends: [
      react.configs.flat.recommended,
      react.configs.flat["jsx-runtime"],
      reactHooks.configs.flat.recommended,
      jsxA11y.flatConfigs.recommended,
      reactRefresh.configs.vite,
    ],
    languageOptions: {
      globals: globals.browser,
      parserOptions: { ecmaFeatures: { jsx: true } },
    },
    settings: { react: { version: "detect" } },
    rules: {
      "no-console": "error",
      // Props are documented with JSDoc; prop-types is deprecated with React 19.
      "react/prop-types": "off",
      "no-restricted-globals": [
        "error",
        ...noBrowserStorageGlobals,
        { name: "fetch", message: FETCH_MESSAGE },
      ],
      "no-restricted-properties": [
        "error",
        ...noBrowserStorageProperties,
        ...noDirectFetchProperties,
      ],
    },
  },
  {
    // The API layer is the only place allowed to use fetch.
    files: ["src/api/**/*.js"],
    rules: {
      "no-restricted-globals": ["error", ...noBrowserStorageGlobals],
      "no-restricted-properties": ["error", ...noBrowserStorageProperties],
    },
  },
  {
    files: ["src/test/**/*.js"],
    rules: { "react-refresh/only-export-components": "off" },
  },
  // Last: turns off every stylistic rule that Prettier handles.
  prettier,
]);
