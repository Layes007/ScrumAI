# visualize.py
import base64
import io
import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

# Force Matplotlib to use a non-GUI backend for web servers
matplotlib.use("Agg")


def generate_real_estate_dashboard():
    # 1. Load your cleaned dataset
    df = pd.read_csv(r"C:\Users\MEGA PC\Desktop\Scrum Project\ML-Internship-main\ML-Internship-main\Mubawab_clean.csv")

    # Set dark mode aesthetic theme matching DarnaAI
    # Set dark mode aesthetic theme matching DarnaAI
    sns.set_theme(style="darkgrid")
    plt.rcParams.update(
        {
            "figure.facecolor": "#111827",
            "axes.facecolor": "#07090e",
            "text.color": "#ffffff",
            "axes.labelcolor": "#9ca3af",
            "xtick.color": "#9ca3af",
            "ytick.color": "#9ca3af",
            "grid.color": "#ffffff",  # Use a standard color name or hex
            "grid.alpha": 0.05,  # Handle transparency separately
        }
    )

    # 2. Build the 4-panel figure
    fig, axes = plt.subplots(2, 2, figsize=(15, 11))

    # Panel 1: Price vs Size
    sns.scatterplot(
        data=df,
        x="size",
        y="price",
        hue="city" if "city" in df.columns else None,
        alpha=0.8,
        s=70,
        palette="crest",
        ax=axes[0, 0],
    )
    axes[0, 0].set_title(
        "Price vs. Property Size (by City)", color="white", fontweight="bold"
    )
    axes[0, 0].set_xlabel("Size (m²)")
    axes[0, 0].set_ylabel("Price (TND)")

    # Panel 2: Average Price by Top 15 Neighborhoods
    if "neighborhood" in df.columns:
        avg_price_nb = (
            df.groupby("neighborhood")["price"]
            .mean()
            .sort_values(ascending=True)
            .tail(15)
        )
        avg_price_nb.plot(kind="barh", ax=axes[0, 1], color="#a855f7")
        axes[0, 1].set_title(
            "Top 15 Most Expensive Neighborhoods",
            color="white",
            fontweight="bold",
        )
        axes[0, 1].set_xlabel("Average Price (TND)")
        axes[0, 1].set_ylabel("")

    # Panel 3: Price Distribution
    sns.histplot(
        df["price"], kde=True, ax=axes[1, 0], color="#6366f1", bins=35
    )
    axes[1, 0].set_title(
        "Rental Price Distribution", color="white", fontweight="bold"
    )
    axes[1, 0].set_xlabel("Price (TND)")
    axes[1, 0].set_ylabel("Frequency")

    # Panel 4: Heatmap (0 to 1 scale)
    numeric_cols = ["price", "size", "pieces", "bedrooms", "bathrooms"]
    available_numeric = [c for c in numeric_cols if c in df.columns]
    if len(available_numeric) > 1:
        corr_matrix = df[available_numeric].corr()
        sns.heatmap(
            corr_matrix,
            annot=True,
            cmap="mako",
            vmin=0.0,
            vmax=1.0,
            fmt=".2f",
            linewidths=0.5,
            ax=axes[1, 1],
            cbar_kws={"label": "Correlation Coefficient"},
        )
        axes[1, 1].set_title(
            "Feature Correlation Heatmap", color="white", fontweight="bold"
        )
        axes[1, 1].set_xticklabels(axes[1, 1].get_xticklabels(), rotation=0)
        axes[1, 1].set_yticklabels(axes[1, 1].get_yticklabels(), rotation=0)

    plt.tight_layout()

    # 3. Save plot into memory buffer and encode to Base64
    buf = io.BytesIO()
    plt.savefig(
        buf, format="png", bbox_inches="tight", dpi=150, facecolor=fig.get_facecolor()
    )
    buf.seek(0)
    chart_base64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    plt.close(fig)  # Free up server RAM

    return chart_base64