import axios from "axios";

// When REACT_APP_BACKEND_URL is unset/empty (e.g. unified Vercel deployment),
// fall back to same-origin `/api`.
const BACKEND_URL = (process.env.REACT_APP_BACKEND_URL || "").replace(/\/+$/, "");
export const API = `${BACKEND_URL}/api`;

// Shared axios instance — always sends cookies for auth
export const http = axios.create({
  baseURL: API,
  withCredentials: true,
});
