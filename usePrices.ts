/**
 * React hooks for the Lebanese Prices API
 * Drop into: src/hooks/usePrices.ts
 */
import { useState, useEffect, useCallback } from "react";
import {
  getProducts,
  getLatestPrice,
  getAllLatestPrices,
  predictPrice,
  predictBulk,
  getHistory,
  getInflation,
  PredictResponse,
  HistoryPoint,
  InflationPoint,
  BulkPrediction,
} from "@/lib/pricesApi";

// ── useProducts ───────────────────────────────────────────────────────────────
export function useProducts() {
  const [products, setProducts] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getProducts()
      .then(setProducts)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  return { products, loading, error };
}

// ── usePrediction ─────────────────────────────────────────────────────────────
export function usePrediction() {
  const [result, setResult] = useState<PredictResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const predict = useCallback(
    async (product: string, exchangeRate: number, month?: number, year?: number) => {
      setLoading(true);
      setError(null);
      try {
        const res = await predictPrice({ product, exchange_rate: exchangeRate, month, year });
        setResult(res);
        return res;
      } catch (e: any) {
        setError(e.message);
        return null;
      } finally {
        setLoading(false);
      }
    },
    []
  );

  return { result, predict, loading, error };
}

// ── useBulkPrediction ─────────────────────────────────────────────────────────
export function useBulkPrediction() {
  const [results, setResults] = useState<BulkPrediction[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const predictAll = useCallback(
    async (products: string[], exchangeRate: number) => {
      setLoading(true);
      setError(null);
      try {
        const res = await predictBulk(products, exchangeRate);
        setResults(res.predictions);
        return res.predictions;
      } catch (e: any) {
        setError(e.message);
        return [];
      } finally {
        setLoading(false);
      }
    },
    []
  );

  return { results, predictAll, loading, error };
}

// ── useHistory ────────────────────────────────────────────────────────────────
export function useHistory(product: string | null, startDate?: string, endDate?: string) {
  const [data, setData] = useState<HistoryPoint[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!product) return;
    setLoading(true);
    setError(null);
    getHistory(product, startDate, endDate)
      .then((r) => setData(r.data))
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [product, startDate, endDate]);

  return { data, loading, error };
}

// ── useInflation ──────────────────────────────────────────────────────────────
export function useInflation(
  product: string | null,
  period: "weekly" | "monthly" | "yearly" = "monthly",
  currency: "LBP" | "USD" = "LBP"
) {
  const [data, setData] = useState<InflationPoint[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!product) return;
    setLoading(true);
    setError(null);
    getInflation(product, period, currency)
      .then((r) => setData(r.data))
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [product, period, currency]);

  return { data, loading, error };
}

// ── useLatestPrices ───────────────────────────────────────────────────────────
export function useLatestPrices() {
  const [data, setData] = useState<
    Array<{ product: string; price_lbp: number; price_usd: number; exchange_rate: number }>
  >([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getAllLatestPrices()
      .then((r) => setData(r.data))
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  return { data, loading, error };
}
