# Lebanese Prices API — Lovable Integration Guide

## Model Performance
| Model | R² | MAE | MAPE |
|-------|------|-----|------|
| Price LBP | **0.997** | 4,984 LBP | 4.91% |
| Price USD | **0.996** | 0.11 USD | 5.03% |

Trained on 59 products, 2019–2025 (~21,000 records).

---

## Project Structure

```
lebanon-prices-api/
├── main.py                  ← FastAPI app (all endpoints)
├── requirements.txt
├── Dockerfile
├── models/
│   ├── model_Price_LBP.pkl  ← Random Forest for LBP price
│   ├── model_Price_USD.pkl  ← Random Forest for USD price
│   ├── feature_columns.json ← Exact feature order for inference
│   ├── products.json        ← All 59 product names
│   ├── latest_prices.json   ← Latest known price per product
│   └── cleaned_data.csv     ← Full historical data
└── (for Lovable)
    ├── pricesApi.ts         → copy to: src/lib/pricesApi.ts
    └── usePrices.ts         → copy to: src/hooks/usePrices.ts
```

---

## Step 1 — Deploy the API

### Option A: Railway (Recommended — free tier)
1. Go to [railway.app](https://railway.app) → New Project → Deploy from GitHub
2. Push this folder to a GitHub repo
3. Railway auto-detects Dockerfile and deploys
4. Copy the public URL (e.g. `https://your-app.up.railway.app`)

### Option B: Render
1. Go to [render.com](https://render.com) → New Web Service
2. Connect your GitHub repo
3. Build Command: `pip install -r requirements.txt`
4. Start Command: `uvicorn main:app --host 0.0.0.0 --port $PORT`

### Option C: Run locally for testing
```bash
pip install -r requirements.txt
uvicorn main:app --reload
# Open http://localhost:8000/docs for Swagger UI
```

---

## Step 2 — Configure Lovable

### Add environment variable
In Lovable → Project Settings → Environment Variables:
```
VITE_API_URL=https://your-deployed-api-url.com
```

### Copy client files
1. Copy `pricesApi.ts` → `src/lib/pricesApi.ts`
2. Copy `usePrices.ts` → `src/hooks/usePrices.ts`

---

## Step 3 — Use in Lovable Components

### Price Prediction Widget
```tsx
import { usePrediction, useProducts } from "@/hooks/usePrices";
import { useState } from "react";

export function PredictWidget() {
  const { products } = useProducts();
  const { predict, result, loading } = usePrediction();
  const [product, setProduct] = useState("");
  const [er, setEr] = useState(89500); // current USD/LBP rate

  return (
    <div>
      <select value={product} onChange={e => setProduct(e.target.value)}>
        <option value="">Select product...</option>
        {products.map(p => <option key={p} value={p}>{p}</option>)}
      </select>

      <input
        type="number"
        value={er}
        onChange={e => setEr(Number(e.target.value))}
        placeholder="Exchange Rate (USD to LBP)"
      />

      <button onClick={() => predict(product, er)} disabled={!product || loading}>
        {loading ? "Predicting..." : "Predict Price"}
      </button>

      {result && (
        <div>
          <p>Predicted LBP: {result.predicted_price_lbp.toLocaleString()}</p>
          <p>Predicted USD: ${result.predicted_price_usd.toFixed(2)}</p>
          <p>Inflation LBP: {result.inflation_lbp.toFixed(2)}%</p>
          <p>Inflation USD: {result.inflation_usd.toFixed(2)}%</p>
        </div>
      )}
    </div>
  );
}
```

### Price History Chart
```tsx
import { useHistory } from "@/hooks/usePrices";
import { LineChart, Line, XAxis, YAxis, Tooltip } from "recharts";

export function HistoryChart({ product }: { product: string }) {
  const { data, loading } = useHistory(product, "2022-01-01");

  if (loading) return <p>Loading...</p>;

  return (
    <LineChart width={600} height={300} data={data}>
      <XAxis dataKey="Date" />
      <YAxis />
      <Tooltip />
      <Line type="monotone" dataKey="price_lbp" stroke="#e63946" name="Price LBP" />
    </LineChart>
  );
}
```

### Bulk Basket Prediction
```tsx
import { useBulkPrediction } from "@/hooks/usePrices";

export function BasketPredictor() {
  const { predictAll, results, loading } = useBulkPrediction();
  const basket = ["Rice (1 kg)", "Tomato (1 Kg)", "Egg (30 pieces)", "Sugar (1 kg)"];

  return (
    <div>
      <button onClick={() => predictAll(basket, 89500)}>
        Predict Basket ({basket.length} items)
      </button>
      {results.map(r => (
        <div key={r.product}>
          <strong>{r.product}</strong>
          <span>{r.predicted_price_lbp.toLocaleString()} LBP</span>
          <span className={r.inflation_lbp > 0 ? "text-red-500" : "text-green-500"}>
            {r.inflation_lbp > 0 ? "↑" : "↓"} {Math.abs(r.inflation_lbp).toFixed(1)}%
          </span>
        </div>
      ))}
    </div>
  );
}
```

---

## API Endpoints Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/products` | List all 59 products |
| GET | `/latest?product=X` | Latest price for product |
| GET | `/latest` | Latest prices for all products |
| POST | `/predict` | Predict next price (single) |
| POST | `/predict/bulk` | Predict next prices (multiple) |
| GET | `/history?product=X` | Full price history |
| GET | `/inflation/summary?product=X&period=monthly&currency=LBP` | Inflation trend |
| GET | `/metrics` | Model accuracy metrics |

### POST /predict body
```json
{
  "product": "Rice (1 kg)",
  "exchange_rate": 89500,
  "month": 5,
  "year": 2026
}
```

### POST /predict/bulk body
```json
{
  "products": ["Rice (1 kg)", "Egg (30 pieces)", "Sugar (1 kg)"],
  "exchange_rate": 89500
}
```

---

## All 59 Available Products

Almond Kernels (200 g), Beef Mortadella (340 g), Beef fresh local (1 kg),
Boneless Chicken Breasts (1 kg), Butter (400 g), Cabbage (1 Kg), Carrot (1 Kg),
Cheese Cubes (160 g), Chicken Thighs with Skin (1 kg), Coriander (1 Bunch),
Corn (340 g), Corn Oil (1.8 L), Cow Kashkaval Cheese (1 kg), Cummuber (1 Kg),
Dried Garlic (300 g), Egg (30 pieces), Eggplant ( 1 Kg), Flour (1 Kg),
Fresh Green Beans (1 Kg), Ground Coffee (200 g), Imported Beef (1 kg),
Ketchup (340 g), Labneh (500 g), Lemon (1 Kg), Lettuce (1 kg),
Local Bananas (1 Kg), Local Red Apples (1 Kg), Local Yellow Apples (1 Kg),
Milk Powder (2.5 kg), Mint (1 Bunch), Navel Oranges (1 Kg), Olive Oil (3.6 L),
Parsley (1 Bunch), Pasta (500 g), Pine Nut Kernels (200 g), Plain Halva (454 g),
Plain Tea (454 g), Potato (1 Kg), Purslane (1 Bunch), Radish (1 Bunch),
Red Lentils ( 1 Kg), Red Onion (1 Kg), Rice (1 kg), Salt (700 g),
Sardines (125 g), Sugar (1 kg), Sunflower Oil (3.5 L), Tahini (454 g),
Tomato (1 Kg), Tomato Paste (70 g), Tuna (200 g), Walnut Kernels (200 g),
White Akkawi Cheese (1 kg), White Kidney Beans (1 Kg), Whole Chicken (1 kg),
Whole Chickpeas ( 1 Kg), Whole Fava Beans ( 1 Kg), Whole Mushrooms (400 g),
Zucchini (1 Bunch)
