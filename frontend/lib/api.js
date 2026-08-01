const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request(path, options) {
  let res;
  try {
    res = await fetch(`${API_URL}${path}`, {
      headers: { "Content-Type": "application/json" },
      ...options,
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
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listPaperPortfolios() {
  return request("/api/paper");
}

export function getPaperPortfolio(id) {
  return request(`/api/paper/${id}`);
}

export function stepPaperPortfolio(id) {
  return request(`/api/paper/${id}/step`, { method: "POST" });
}

export { ApiError };
