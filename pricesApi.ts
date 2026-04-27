/**
 * Lebanese Prices API Client
 * Drop this file into your Lovable project as: src/lib/pricesApi.ts
 *
 * Replace BASE_URL with your deployed API URL (Railway / Render / etc.)
 */

const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

// ─── Types ────────────────────────────────────────────────────────────────────

export interface PredictRequest {
  product: string;
  exchange_rate: number;
  month?: number;
  year?: number;
  prev_price_lbp?: number;
  prev_price_usd?: number;
}

export interface PredictResponse {
  product: string;
  predicted_price_lbp: number;
  predicted_price_usd: number;
  prev_price_lbp: number;
  prev_price_usd: number;
  inflation_lbp: number;
  inflation_usd: number;
  exchange_rate: number;
  month: number;
  year: number;
}

export interface HistoryPoint {
  Date: string;
  price_lbp: number;
  price_usd: number;
  exchange_rate: number;
  monthly_inflation_lbp: number;
  monthly_inflation_usd: number;
  yearly_inflation_lbp: number;
  yearly_inflation_usd: number;
}

export interface InflationPoint {
  Date: string;
  inflation: number;
}

export interface BulkPrediction {
  product: string;
  predicted_price_lbp: number;
  predicted_price_usd: number;
  prev_price_lbp: number;
  prev_price_usd: number;
  inflation_lbp: number;
  inflation_usd: number;
}

// ─── Helper ───────────────────────────────────────────────────────────────────

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `API error ${res.status}`);
  }
  return res.json();
}

// ─── API Functions ─────────────────────────────────────────────────────────────

/** Fetch full list of products */
export async function getProducts(): Promise<string[]> {
  const data = await apiFetch<{ products: string[]; count: number }>("/products");
  return data.products;
}

/** Get latest recorded price for one product */
export async function getLatestPrice(product: string) {
  return apiFetch<{
    product: string;
    price_lbp: number;
    price_usd: number;
    exchange_rate: number;
  }>(`/latest?product=${encodeURIComponent(product)}`);
}

/** Get latest prices for ALL products */
export async function getAllLatestPrices() {
  return apiFetch<{
    data: Array<{ product: string; price_lbp: number; price_usd: number; exchange_rate: number }>;
  }>("/latest");
}

/** Predict next price for a single product */
export async function predictPrice(req: PredictRequest): Promise<PredictResponse> {
  return apiFetch<PredictResponse>("/predict", {
    method: "POST",
    body: JSON.stringify(req),
  });
}

/** Predict next prices for multiple products at once */
export async function predictBulk(
  products: string[],
  exchange_rate: number,
  month?: number,
  year?: number
): Promise<{ exchange_rate: number; month: number; year: number; predictions: BulkPrediction[] }> {
  return apiFetch("/predict/bulk", {
    method: "POST",
    body: JSON.stringify({ products, exchange_rate, month, year }),
  });
}

/** Historical price series for a product */
export async function getHistory(
  product: string,
  startDate?: string,
  endDate?: string
): Promise<{ product: string; count: number; data: HistoryPoint[] }> {
  let url = `/history?product=${encodeURIComponent(product)}`;
  if (startDate) url += `&start_date=${startDate}`;
  if (endDate) url += `&end_date=${endDate}`;
  return apiFetch(url);
}

/** Inflation trend data */
export async function getInflation(
  product: string,
  period: "weekly" | "monthly" | "yearly" = "monthly",
  currency: "LBP" | "USD" = "LBP"
): Promise<{ product: string; period: string; currency: string; data: InflationPoint[] }> {
  return apiFetch(
    `/inflation/summary?product=${encodeURIComponent(product)}&period=${period}&currency=${currency}`
  );
}

/** Model accuracy metrics */
export async function getMetrics() {
  return apiFetch("/metrics");
}
