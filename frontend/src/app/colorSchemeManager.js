/**
 * Keeps the light/dark choice in memory only. Mantine's default manager writes it
 * to localStorage, and nothing may be stored on the device (CONVENTIONS.md §5).
 *
 * @returns {import("@mantine/core").MantineColorSchemeManager}
 */
export function createMemoryColorSchemeManager() {
  /** @type {import("@mantine/core").MantineColorScheme | null} */
  let current = null;

  return {
    get: (defaultValue) => current ?? defaultValue,
    set: (value) => {
      current = value;
    },
    subscribe: () => {},
    unsubscribe: () => {},
    clear: () => {
      current = null;
    },
  };
}
