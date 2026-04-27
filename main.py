"""
Lebanese Price Prediction API
FastAPI backend — connect to Lovable frontend
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import pandas as pd
import numpy as np
import joblib
import json
import os
from datetime import datetime, date

# ── App setup ────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Lebanese Prices API",
    description="Price prediction & historical data API for Lebanese market basket",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],           # In production: restrict to your Lovable domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Load models & data on startup ─────────────────────────────────────────────
BASE_DIR = os.path.dirname(__file__)
MODELS_DIR = os.path.join(BASE_DIR, "models")

model_lbp = joblib.load(os.path.join(MODELS_DIR, "model_Price_LBP.pkl"))
model_usd = joblib.load(os.path.join(MODELS_DIR, "model_Price_USD.pkl"))

with open(os.path.join(MODELS_DIR, "feature_columns.json")) as f:
    FEATURE_COLS = json.load(f)

with open(os.path.join(MODELS_DIR, "products.json")) as f:
    PRODUCTS = json.load(f)

with open(os.path.join(MODELS_DIR, "latest_prices.json")) as f:
    LATEST_PRICES = json.load(f)

df_hist = pd.read_csv(os.path.join(MODELS_DIR, "cleaned_data.csv"), parse_dates=["Date"])

PROD_COLS = [c for c in FEATURE_COLS if c.startswith("Prod_")]
BASE_FEATURES = ["Previous_Price_LBP", "Previous_Price_USD", "Exchange Rate (USD to LBP)", "ER_Change", "Month_Num", "Year_Num"]


# ── Helper ────────────────────────────────────────────────────────────────────
def build_input_vector(product: str, prev_lbp: float, prev_usd: float,
                        er: float, er_change: float, month: int, year: int) -> pd.DataFrame:
    """Build the feature vector matching training columns exactly."""
    row = {
        "Previous_Price_LBP": prev_lbp,
        "Previous_Price_USD": prev_usd,
        "Exchange Rate (USD to LBP)": er,
        "ER_Change": er_change,
        "Month_Num": month,
        "Year_Num": year,
    }
    # One-hot product columns
    for col in PROD_COLS:
        prod_name = col.replace("Prod_", "")
        row[col] = 1 if prod_name == product else 0

    df = pd.DataFrame([row])
    df = df[FEATURE_COLS]   # enforce exact column order
    return df


def calc_inflation(new_price: float, old_price: float) -> float:
    if old_price == 0:
        return 0.0
    return round((new_price - old_price) / old_price * 100, 4)


# ── Schemas ───────────────────────────────────────────────────────────────────
class PredictRequest(BaseModel):
    product: str
    exchange_rate: float
    month: Optional[int] = None          # defaults to current month
    year: Optional[int] = None           # defaults to current year
    prev_price_lbp: Optional[float] = None   # auto-filled from latest data
    prev_price_usd: Optional[float] = None

class PredictResponse(BaseModel):
    product: str
    predicted_price_lbp: float
    predicted_price_usd: float
    prev_price_lbp: float
    prev_price_usd: float
    inflation_lbp: float
    inflation_usd: float
    exchange_rate: float
    month: int
    year: int

class BulkPredictRequest(BaseModel):
    products: List[str]
    exchange_rate: float
    month: Optional[int] = None
    year: Optional[int] = None


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/", tags=["Info"])
def root():
    return {"status": "ok", "message": "Lebanese Prices API v2.0", "products": len(PRODUCTS)}


@app.get("/products", tags=["Meta"])
def get_products():
    """Return full list of available products."""
    return {"products": PRODUCTS, "count": len(PRODUCTS)}


@app.get("/latest", tags=["Data"])
def get_latest_prices(product: Optional[str] = Query(None)):
    """Return the most recent recorded price for one or all products."""
    if product:
        if product not in LATEST_PRICES:
            raise HTTPException(404, f"Product '{product}' not found")
        data = LATEST_PRICES[product]
        return {
            "product": product,
            "price_lbp": data["price_lbp"],
            "price_usd": data["price_usd"],
            "exchange_rate": data["er"],
        }
    return {
        "data": [
            {"product": p, "price_lbp": v["price_lbp"], "price_usd": v["price_usd"], "exchange_rate": v["er"]}
            for p, v in LATEST_PRICES.items()
        ]
    }


@app.get("/history", tags=["Data"])
def get_history(
    product: str = Query(..., description="Exact product name"),
    start_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
    end_date: Optional[str] = Query(None, description="YYYY-MM-DD"),
):
    """Return historical price series for a product."""
    if product not in PRODUCTS:
        raise HTTPException(404, f"Product '{product}' not found")

    mask = df_hist["Product Name"] == product
    sub = df_hist[mask].copy()

    if start_date:
        sub = sub[sub["Date"] >= pd.to_datetime(start_date)]
    if end_date:
        sub = sub[sub["Date"] <= pd.to_datetime(end_date)]

    sub = sub.sort_values("Date")
    records = sub[["Date", "Price LBP", "Price USD", "Exchange Rate (USD to LBP)",
                    "Monthly Inflation LBP", "Monthly Inflation USD",
                    "Yearly Inflation LBP", "Yearly Inflation USD"]].copy()
    records["Date"] = records["Date"].dt.strftime("%Y-%m-%d")
    records = records.rename(columns={
        "Price LBP": "price_lbp",
        "Price USD": "price_usd",
        "Exchange Rate (USD to LBP)": "exchange_rate",
        "Monthly Inflation LBP": "monthly_inflation_lbp",
        "Monthly Inflation USD": "monthly_inflation_usd",
        "Yearly Inflation LBP": "yearly_inflation_lbp",
        "Yearly Inflation USD": "yearly_inflation_usd",
    })
    return {"product": product, "count": len(records), "data": records.to_dict(orient="records")}


@app.post("/predict", response_model=PredictResponse, tags=["Prediction"])
def predict(req: PredictRequest):
    """Predict next price for a single product."""
    if req.product not in PRODUCTS:
        raise HTTPException(404, f"Product '{req.product}' not found. Check /products for valid names.")

    now = datetime.now()
    month = req.month or now.month
    year = req.year or now.year

    latest = LATEST_PRICES.get(req.product, {})
    prev_lbp = req.prev_price_lbp if req.prev_price_lbp is not None else latest.get("price_lbp", 0)
    prev_usd = req.prev_price_usd if req.prev_price_usd is not None else latest.get("price_usd", 0)
    prev_er  = latest.get("er", req.exchange_rate)
    er_change = (req.exchange_rate - prev_er) / prev_er if prev_er else 0

    X = build_input_vector(req.product, prev_lbp, prev_usd, req.exchange_rate, er_change, month, year)

    pred_lbp = float(model_lbp.predict(X)[0])
    pred_usd = float(model_usd.predict(X)[0])

    return PredictResponse(
        product=req.product,
        predicted_price_lbp=round(pred_lbp, 2),
        predicted_price_usd=round(pred_usd, 4),
        prev_price_lbp=prev_lbp,
        prev_price_usd=prev_usd,
        inflation_lbp=calc_inflation(pred_lbp, prev_lbp),
        inflation_usd=calc_inflation(pred_usd, prev_usd),
        exchange_rate=req.exchange_rate,
        month=month,
        year=year,
    )


@app.post("/predict/bulk", tags=["Prediction"])
def predict_bulk(req: BulkPredictRequest):
    """Predict next prices for a list of products at once."""
    invalid = [p for p in req.products if p not in PRODUCTS]
    if invalid:
        raise HTTPException(404, f"Unknown products: {invalid}")

    now = datetime.now()
    month = req.month or now.month
    year = req.year or now.year

    results = []
    for product in req.products:
        latest = LATEST_PRICES.get(product, {})
        prev_lbp = latest.get("price_lbp", 0)
        prev_usd = latest.get("price_usd", 0)
        prev_er  = latest.get("er", req.exchange_rate)
        er_change = (req.exchange_rate - prev_er) / prev_er if prev_er else 0

        X = build_input_vector(product, prev_lbp, prev_usd, req.exchange_rate, er_change, month, year)
        pred_lbp = float(model_lbp.predict(X)[0])
        pred_usd = float(model_usd.predict(X)[0])

        results.append({
            "product": product,
            "predicted_price_lbp": round(pred_lbp, 2),
            "predicted_price_usd": round(pred_usd, 4),
            "prev_price_lbp": prev_lbp,
            "prev_price_usd": prev_usd,
            "inflation_lbp": calc_inflation(pred_lbp, prev_lbp),
            "inflation_usd": calc_inflation(pred_usd, prev_usd),
        })

    return {"exchange_rate": req.exchange_rate, "month": month, "year": year, "predictions": results}


@app.get("/inflation/summary", tags=["Analytics"])
def inflation_summary(
    product: str = Query(...),
    period: str = Query("monthly", enum=["weekly", "monthly", "yearly"]),
    currency: str = Query("LBP", enum=["LBP", "USD"]),
):
    """Get inflation trend for a product."""
    if product not in PRODUCTS:
        raise HTTPException(404, f"Product '{product}' not found")

    col_map = {
        ("weekly",  "LBP"): "Weekly Inflation LBP",
        ("weekly",  "USD"): "Weekly Inflation USD",
        ("monthly", "LBP"): "Monthly Inflation LBP",
        ("monthly", "USD"): "Monthly Inflation USD",
        ("yearly",  "LBP"): "Yearly Inflation LBP",
        ("yearly",  "USD"): "Yearly Inflation USD",
    }
    inf_col = col_map[(period, currency)]
    sub = df_hist[df_hist["Product Name"] == product][["Date", inf_col]].dropna().sort_values("Date")
    sub["Date"] = sub["Date"].dt.strftime("%Y-%m-%d")
    sub = sub.rename(columns={inf_col: "inflation"})
    return {
        "product": product,
        "period": period,
        "currency": currency,
        "data": sub.to_dict(orient="records"),
    }


@app.get("/metrics", tags=["Meta"])
def model_metrics():
    """Return training metrics for both models."""
    return {
        "Price LBP": {"R2": 0.9969, "MAE": 4984.68, "MAPE": "4.91%"},
        "Price USD": {"R2": 0.9956, "MAE": 0.1126,  "MAPE": "5.03%"},
        "note": "Trained on Lebanese market basket data 2019-2025",
    }
