import createClient from "openapi-fetch";

/**
 * API client typed from the OpenAPI schema (src/api/generated/schema.d.ts).
 * Same origin as the front end: the session cookie is sent automatically, and no
 * token is ever kept in code or browser storage.
 *
 * @type {import("openapi-fetch").Client<import("./generated/schema").paths>}
 */
export const apiClient = createClient({
  baseUrl: window.location.origin,
  credentials: "same-origin",
});
