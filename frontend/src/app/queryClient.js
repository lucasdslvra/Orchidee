import { QueryClient } from "@tanstack/react-query";

/** Creates the TanStack Query client. Responses stay in memory, never persisted. */
export function createQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        retry: 1,
        refetchOnWindowFocus: false,
      },
    },
  });
}
