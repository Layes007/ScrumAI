import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# 1. Load Data
df = pd.read_csv("Mubawab_clean.csv")

X = df[['size', 'pieces', 'bedrooms', 'bathrooms', 'neighborhood', 'city']]
y = np.log1p(df['price'])  # Log-transform target variable

# 2. Train / Test Split
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# 3. Build Column Preprocessor & Pipeline
cat_features = ['neighborhood', 'city']
num_features = ['size', 'pieces', 'bedrooms', 'bathrooms']

preprocessor = ColumnTransformer(
    transformers=[
        ('num', 'passthrough', num_features),
        ('cat', OneHotEncoder(handle_unknown='ignore'), cat_features)
    ]
)

# Pipeline combining preprocessing and Linear Regression
model = Pipeline(steps=[
    ('preprocessor', preprocessor),
    ('regressor', LinearRegression())
])

# 4. Fit Model
model.fit(X_train, y_train)

# 5. Model Evaluation Function
def get_model_evaluation():
    y_train_log_pred = model.predict(X_train)
    y_test_log_pred = model.predict(X_test)
    
    y_train_pred = np.expm1(y_train_log_pred)
    y_test_pred = np.expm1(y_test_log_pred)
    
    y_train_real = np.expm1(y_train)
    y_test_real = np.expm1(y_test)
    
    mae = mean_absolute_error(y_test_real, y_test_pred)
    mse = mean_squared_error(y_test_real, y_test_pred)
    rmse = np.sqrt(mse)
    r2 = r2_score(y_test_real, y_test_pred)
    
    ohe_features = model.named_steps['preprocessor'].named_transformers_['cat'].get_feature_names_out(cat_features)
    p = len(num_features) + len(ohe_features)
    n = X_test.shape[0]
    
    adj_r2 = 1 - (1 - r2) * (n - 1) / (n - p - 1) if (n - p - 1) > 0 else r2
    
    non_zero = y_test_real != 0
    mape = np.mean(np.abs((y_test_real[non_zero] - y_test_pred[non_zero]) / y_test_real[non_zero])) * 100
    
    train_r2 = r2_score(y_train_real, y_train_pred)

    return {
        "train_r2": f"{train_r2:.4f}",
        "test_r2": f"{r2:.4f}",
        "adj_r2": f"{adj_r2:.4f}",
        "mae": f"{mae:,.2f}",
        "rmse": f"{rmse:,.2f}",
        "mape": f"{mape:.2f}%"
    }

# 6. Prediction Function for Web App / Flask
def predict(size, pieces, bedrooms, bathrooms, neighborhood, city):
    input_data = pd.DataFrame([{
        'size': size,
        'pieces': pieces,
        'bedrooms': bedrooms,
        'bathrooms': bathrooms,
        'neighborhood': neighborhood,
        'city': city
    }])

    predicted_log_price = model.predict(input_data)[0]
    predicted_price = np.expm1(predicted_log_price)

    return round(float(predicted_price), 3)