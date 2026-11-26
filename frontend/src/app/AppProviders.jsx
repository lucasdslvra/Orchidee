import { MantineProvider } from "@mantine/core";
import { QueryClientProvider } from "@tanstack/react-query";

import { createMemoryColorSchemeManager } from "./colorSchemeManager";
import { theme } from "./theme/theme";

const colorSchemeManager = createMemoryColorSchemeManager();

/**
 * @param {object} props
 * @param {import("@tanstack/react-query").QueryClient} props.queryClient
 * @param {import("react").ReactNode} props.children
 */
export default function AppProviders({ queryClient, children }) {
  return (
    <QueryClientProvider client={queryClient}>
      <MantineProvider
        theme={theme}
        defaultColorScheme="light"
        colorSchemeManager={colorSchemeManager}
      >
        {children}
      </MantineProvider>
    </QueryClientProvider>
  );
}
