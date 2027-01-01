import { createApi, fetchBaseQuery } from '@reduxjs/toolkit/query/react';

// Relative base URL: requests stay on the current origin and the Vite dev
// server (or the Compose frontend proxy) forwards /api to the backend.
export const api = createApi({
  reducerPath: 'api',
  baseQuery: fetchBaseQuery({ baseUrl: '/' }),
  endpoints: () => ({}),
});
