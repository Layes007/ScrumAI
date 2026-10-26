import pandas as pd

# --- Load the cleaned CSV ---
input_file = "Mubawab_clean.csv"

df = pd.read_csv(input_file)


df = df.dropna(subset=["city"])


print("=" * 50)
print("DATASET READINESS CHECK")
print("=" * 50)

# 1. Basic shape
print(f"\nTotal rows: {len(df)}")
print(f"Columns: {list(df.columns)}")

# 2. Missing values per column
print("\nMissing values per column:")
print(df.isnull().sum())

# 3. Empty strings (common after cleaning if a field had nothing to extract)
print("\nEmpty string counts per column:")
for col in df.columns:
    empty_count = (df[col].astype(str).str.strip() == "").sum()
    print(f"  {col}: {empty_count}")

# 4. Duplicate rows
duplicate_count = df.duplicated().sum()
print(f"\nDuplicate rows: {duplicate_count}")

leftover_terms = ["TND", "m²", "Pièces", "Pièce", "Chambres", "Chambre",
                   "Salle de bain", "Salles de bain", "À partir de",
                   "Prix à consulter", "Livraison", "Finalisé"]

print("\nLeftover unwanted terms found:")
found_any = False
for term in leftover_terms:
    mask = df.apply(lambda row: row.astype(str).str.contains(term, na=False).any(), axis=1)
    count = mask.sum()
    if count > 0:
        found_any = True
        print(f"  '{term}' still appears in {count} row(s)")
if not found_any:
    print("  None found — cleaning looks complete.")

# 6. Data type check for numeric-looking columns
print("\nSample of non-numeric values in columns expected to be numeric:")
numeric_expected = ["price", "size", "pieces", "bedrooms", "bathrooms"]
for col in numeric_expected:
    if col in df.columns:
        non_numeric = df[~df[col].astype(str).str.replace(" ", "").str.isnumeric()][col]
        if len(non_numeric) > 0:
            print(f"  {col}: {non_numeric.unique()[:10]}")  # show up to 10 examples
        else:
            print(f"  {col}: all numeric OK")

print("\n" + "=" * 50)
if duplicate_count == 0 and not found_any:
    print("Dataset looks READY.")
else:
    print("Dataset needs more cleaning — see issues above.")
print("=" * 50)




print(df["city"].unique())
df = df.drop_duplicates()

print(f"Number of rows after removing duplicates: {len(df)}")