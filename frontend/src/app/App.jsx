import { createBrowserRouter } from "react-router";
import { RouterProvider } from "react-router/dom";

import AppProviders from "./AppProviders";
import HomePage from "./HomePage";
import { createQueryClient } from "./queryClient";

const queryClient = createQueryClient();

const router = createBrowserRouter([{ path: "/", element: <HomePage /> }]);

export default function App() {
  return (
    <AppProviders queryClient={queryClient}>
      <RouterProvider router={router} />
    </AppProviders>
  );
}
