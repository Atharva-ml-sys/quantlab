import { getAccessToken } from "./supabase";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

/**
 * Call the backend. Pass `auth: true` for endpoints that need a login; public
 * ones skip the token so they never depend on Supabase being reachable.
 */
async function request(path, { auth = false, headers, ...options } = {}) {
  const allHeaders = { "Content-Type": "application/json", ...headers };
  if (auth) {
    let token;
    try {
      token = await getAccessToken();
    } catch {
      throw new ApiError("Could not verify your login. Check your connection and try again.", 0);
    }
    if (!token) throw new ApiError("Login required", 401);
    allHeaders.Authorization = `Bearer ${token}`;
  }

  let res;
  try {
    res = await fetch(`${API_URL}${path}`, {
      ...options,
      headers: allHeaders,
    });
  } catch {
    throw new ApiError("Could not reach the QuantLab backend. Is it running on :8000?", 0);
  }

  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      // no JSON body
    }
    throw new ApiError(detail, res.status);
  }

  return res.json();
}

export function getSymbols() {
  return request("/api/symbols");
}

export function getStrategies() {
  return request("/api/strategies");
}

export function runBacktest(payload) {
  return request("/api/backtest", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function runValidation(payload) {
  return request("/api/validate", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function createPaperPortfolio(payload) {
  return request("/api/paper/create", {
    auth: true,
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listPaperPortfolios() {
  return request("/api/paper", { auth: true });
}

export function getPaperPortfolio(id) {
  return request(`/api/paper/${id}`, { auth: true });
}

export function stepPaperPortfolio(id) {
  return request(`/api/paper/${id}/step`, { method: "POST", auth: true });
}

export { ApiError };
