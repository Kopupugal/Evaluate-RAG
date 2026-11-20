import pandas as pd

SEED = 42
N = 40

df = pd.read_csv("data/documents.csv", skiprows=1).dropna(subset=["Title"])
df = df.drop_duplicates("Title", keep="first").copy()

# merge categories with fewer than 5 papers into "Other"
counts = df["Category"].value_counts()
small = counts[counts < 5].index
df["Group"] = df["Category"].where(~df["Category"].isin(small), "Other")

# proportional allocation, at least 2 per group, adjusted to total N
alloc = (df["Group"].value_counts() / len(df) * N).round().astype(int).clip(lower=2)
while alloc.sum() > N:
    alloc[alloc.idxmax()] -= 1
while alloc.sum() < N:
    alloc[alloc.idxmax()] += 1

parts = []
for name, g in df.groupby("Group"):
    parts.append(g.sample(n=min(int(alloc[name]), len(g)), random_state=SEED))

sample = pd.concat(parts).sort_values("Num")
sample.to_csv("data/sampled_docs.csv", index=False)

print("unique docs:", len(df))
print("allocation per group:")
print(alloc.to_string())
print()
print(sample[["Num", "Title", "Group"]].to_string(index=False))