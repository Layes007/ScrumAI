
import pandas as pd


df = pd.read_csv('Mubawab_clean.csv')



def compare_neighborhoods(neighborhood_1_name, neighborhood_2_name):
    results = {}
    valid_neighborhoods = df['neighborhood'].unique()

    if neighborhood_1_name not in valid_neighborhoods:
        return {"error": f"Neighborhood '{neighborhood_1_name}' not found. Available neighborhoods are: {', '.join(valid_neighborhoods[:10])}..."}
    if neighborhood_2_name not in valid_neighborhoods:
        return {"error": f"Neighborhood '{neighborhood_2_name}' not found. Available neighborhoods are: {', '.join(valid_neighborhoods[:10])}..."}

    df_nbh1 = df[df['neighborhood'] == neighborhood_1_name]
    df_nbh2 = df[df['neighborhood'] == neighborhood_2_name]

    # Calculate metrics for neighborhood 1
    avg_rent_nbh1 = df_nbh1['price'].mean()
    avg_price_per_sqm_nbh1 = (df_nbh1['price'] / df_nbh1['size']).mean()
    avg_surface_area_nbh1 = df_nbh1['size'].mean()

    # Calculate metrics for neighborhood 2
    avg_rent_nbh2 = df_nbh2['price'].mean()
    avg_price_per_sqm_nbh2 = (df_nbh2['price'] / df_nbh2['size']).mean()
    avg_surface_area_nbh2 = df_nbh2['size'].mean()

    results[neighborhood_1_name] = {
        "Avg. Monthly Rent": round(avg_rent_nbh1, 2),
        "Avg. Price / m²": round(avg_price_per_sqm_nbh1, 2),
        "Avg. Surface Area": round(avg_surface_area_nbh1, 2)
    }

    results[neighborhood_2_name] = {
        "Avg. Monthly Rent": round(avg_rent_nbh2, 2),
        "Avg. Price / m²": round(avg_price_per_sqm_nbh2, 2),
        "Avg. Surface Area": round(avg_surface_area_nbh2, 2)
    }

    # Calculate differences
    diff_rent = avg_rent_nbh1 - avg_rent_nbh2
    diff_price_per_sqm = avg_price_per_sqm_nbh1 - avg_price_per_sqm_nbh2
    diff_surface_area = avg_surface_area_nbh1 - avg_surface_area_nbh2

    results["Differences (Nbhd1 - Nbhd2)"] = {
        "Difference in Avg. Monthly Rent": round(diff_rent, 2),
        "Difference in Avg. Price / m²": round(diff_price_per_sqm, 2),
        "Difference in Avg. Surface Area": round(diff_surface_area, 2)
    }
    return results