import json, datetime, io
import pandas as pd, requests, yfinance as yf

LOOKBACK = 4  # cross must have happened within the last N weeks

def sp500():
    html = requests.get("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
                        headers={"User-Agent": "Mozilla/5.0"}, timeout=30).text
    df = pd.read_html(io.StringIO(html))[0]
    return {r.Symbol.replace(".", "-"): r.Security for r in df.itertuples()}

def main():
    names = sp500()
    tickers = list(names)
    hits = []
    for i in range(0, len(tickers), 100):
        batch = tickers[i:i + 100]
        data = yf.download(batch, period="4y", interval="1wk", group_by="ticker",
                           auto_adjust=True, threads=True, progress=False)
        for t in batch:
            try:
                close = data[t]["Close"].dropna()
                if len(close) < 60:
                    continue
                e10 = close.ewm(span=10, adjust=False).mean()
                e20 = close.ewm(span=20, adjust=False).mean()
                e40 = close.ewm(span=40, adjust=False).mean()
                if not (e10.iloc[-1] > e20.iloc[-1] > e40.iloc[-1]):
                    continue
                above = e10 > pd.concat([e20, e40], axis=1).max(axis=1)
                weeks_since = None
                for k in range(LOOKBACK + 1):
                    if above.iloc[-1 - k] and not above.iloc[-2 - k]:
                        weeks_since = k
                        break
                if weeks_since is None:
                    continue
                hits.append({"ticker": t, "name": names[t],
                             "price": round(float(close.iloc[-1]), 2),
                             "ema10": round(float(e10.iloc[-1]), 2),
                             "ema20": round(float(e20.iloc[-1]), 2),
                             "ema40": round(float(e40.iloc[-1]), 2),
                             "weeks_since_cross": weeks_since})
            except Exception as e:
                print("skip", t, e)
    hits.sort(key=lambda h: h["weeks_since_cross"])
    out = {"updated": datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
           "universe": "S&P 500", "count": len(hits), "results": hits}
    json.dump(out, open("results.json", "w"), indent=1)
    print(len(hits), "hits")

if __name__ == "__main__":
    main()
