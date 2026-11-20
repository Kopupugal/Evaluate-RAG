import pandas as pd

df = pd.read_csv("data/documents.csv", skiprows=1)
df = df.dropna(subset=["Title"])

print("rows:", len(df))
print("columns:", list(df.columns))
print()
print(df["Category"].value_counts().to_string())
print()
dups = df[df.duplicated("Title", keep=False)].sort_values("Title")
print("duplicate titles:")
print(dups[["Num", "Title"]].to_string(index=False))