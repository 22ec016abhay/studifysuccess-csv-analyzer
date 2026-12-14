import numpy as np
import pandas as pd

rng = np.random.default_rng(1)
n = 200
sales = pd.DataFrame({
    "order_id": range(n),
    "region": rng.choice(["North", "South", "East", "West"], n),
    "product": rng.choice(["A", "B", "C"], n),
    "units": rng.integers(1, 20, n),
    "price": rng.normal(50, 10, n).round(2),
    "discount": np.where(rng.random(n) < 0.15, np.nan, rng.random(n).round(2)),
})
sales = pd.concat([sales, sales.iloc[:5]])          # add 5 duplicate rows on purpose
sales.to_csv("tests/sales.csv", index=False)

open("tests/empty.csv", "w").close()
open("tests/header_only.csv", "w").write("a,b,c\n")
open("tests/ragged.csv", "w").write('a,b\n1,2\n"3,4,5\n6,7,8,9,10\n')
open("tests/latin1.csv", "wb").write("name,city\nJosé,Zürich\nAna,Köln\n".encode("latin-1"))
print("test files created")