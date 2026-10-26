import pandas as pd

input_file = "Mubawab.csv"
output_file = "Mubawab_clean.csv"

df = pd.read_csv(input_file).drop(columns=["name"], errors="ignore")

values_to_drop = r"Prix à consulter|Livraison|Finalisé"
df = df[~df["price"].astype(str).str.contains(values_to_drop, na=False)].copy()


df["price"] = (
    df["price"]
    .astype(str)
    .str.replace(r"TND|À partir de|\xa0", "", regex=True)
    .str.strip()
)
df["size"] = (
    df["size"]
    .astype(str)
    .str.replace(r"m²|\xa0", "", regex=True)
    .str.strip()
)
df["pieces"] = (
    df["pieces"]
    .astype(str)
    .str.replace(r"Pièces?|\xa0", "", regex=True)
    .str.strip()
)
df["bedrooms"] = (
    df["bedrooms"]
    .astype(str)
    .str.replace(r"Chambres?|Ch\.|\xa0", "", regex=True)
    .str.strip()
)
df["bathrooms"] = (
    df["bathrooms"]
    .astype(str)
    .str.replace(r"Salles? de bains?|\xa0", "", regex=True)
    .str.strip()
)


df["size"] = df["size"].fillna(df["size"].median())
df = df.reset_index(drop=True)



df = df.dropna(subset=["pieces", "bedrooms", "bathrooms"], how="all")





df = df.dropna(subset=["price"])

df["pieces"] = df["pieces"].fillna(df["bedrooms"] + 1)
df["pieces"] = df["pieces"].fillna(df["pieces"].median())

df["bedrooms"] = df["bedrooms"].fillna(
    df.groupby("pieces")["bedrooms"].transform("median")
)
df["bedrooms"] = df["bedrooms"].fillna(df["bedrooms"].median())

df["bathrooms"] = df["bathrooms"].fillna(
    df.groupby("pieces")["bathrooms"].transform("median")
)
df["bathrooms"] = df["bathrooms"].fillna(df["bathrooms"].median())

int_cols = ["pieces", "bedrooms", "bathrooms"]
df[int_cols] = df[int_cols].astype(int)

df = df.drop_duplicates().reset_index(drop=True)



df[["neighborhood", "city"]] = (
    df["location"].str.split(",", n=1, expand=True).apply(lambda x: x.str.strip())
)

df = df.drop(columns=["location"])



print(df["city"].unique())

df = df.dropna(subset=['city'])

df = df[df['price'] < 20000]







df.to_csv(output_file, index=False)

print(f"Cleaned CSV saved as {output_file}")
print(df.head())