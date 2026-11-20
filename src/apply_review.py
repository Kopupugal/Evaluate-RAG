import pandas as pd

DROP = {
    "q007": "does not say which survey it refers to",
    "q014": "asks about a citation entry in a reference list, not paper content",
    "q032": "no subject: does not identify the paper",
    "q039": "refers to 'page 55' without naming the paper",
    "q054": "asks about a cited work in the reference list, not paper content",
    "q060": "no subject: does not identify the paper",
}

df = pd.read_csv("data/testset_draft.csv", dtype=object).fillna("")
for q, why in DROP.items():
    m = df["qid"] == q
    df.loc[m, "keep"] = "0"
    df.loc[m, "notes"] = why
df.to_csv("data/testset_reviewed.csv", index=False)
print("dropped:", len(DROP), "| kept:", int((df["keep"] != "0").sum()), "of", len(df))