import sys
import zipfile
import pandas as pd

zip_path = sys.argv[1]
with zipfile.ZipFile(zip_path) as z:
    rows = [(i.filename, i.file_size) for i in z.infolist() if not i.is_dir()]

df = pd.DataFrame(rows, columns=["file", "size_bytes"])
df.to_csv("data/zip_files.csv", index=False)
print("files in zip:", len(df))
print(df.head(15).to_string())