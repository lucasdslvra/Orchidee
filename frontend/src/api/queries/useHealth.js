import { useQuery } from "@tanstack/react-query";

import { apiClient } from "../client";

export const healthKeys = {
  all: /** @type {const} */ (["health"]),
};

/** Fetches the API health status. */
export function useHealth() {
  return useQuery({
    queryKey: healthKeys.all,
    queryFn: async ({ signal }) => {
      const { data, response } = await apiClient.GET("/api/v1/health/", { signal });
      if (!response.ok || !data) {
        throw new Error(`Health check failed with HTTP ${response.status}`);
      }
      return data;
    },
  });
}
