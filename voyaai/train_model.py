import numpy as np
import pandas as pd
import tensorflow as tf
from tensorflow.keras import layers, Model
import json
import os

# Set paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "travel_dataset.csv")
MODEL_PATH = os.path.join(BASE_DIR, "travel_model.keras")
PARAMS_PATH = os.path.join(BASE_DIR, "preprocessing_params.json")

# Define lists for categorization
COUNTRIES = ["United States", "Canada", "United Kingdom", "Germany", "India", "Australia", "Japan", "France"]
TRAVEL_STYLES = ["Solo", "Couple", "Family", "Friends"]
SEASONS = ["Spring", "Summer", "Autumn", "Winter"]
CROWD_LEVELS = ["Low", "Medium", "High"]
INTEREST_KEYS = ["Adventure", "Nature", "Beaches", "Shopping", "Food", "Wildlife", "Historical Places", "Photography"]

def generate_synthetic_data(num_samples=2500):
    """Generates synthetic travel data with realistic relationships."""
    np.random.seed(42)
    
    # Inputs
    ages = np.random.randint(18, 75, size=num_samples)
    countries = np.random.choice(COUNTRIES, size=num_samples)
    travel_styles = np.random.choice(TRAVEL_STYLES, size=num_samples)
    days = np.random.randint(2, 21, size=num_samples)
    travelers = np.random.randint(1, 8, size=num_samples)
    months = np.random.randint(1, 13, size=num_samples)
    
    # Budget depends on travel styles, travelers and days
    # Solo/Couple = lower per-person, family = higher base.
    base_budget_per_day = np.zeros(num_samples)
    for i in range(num_samples):
        if travel_styles[i] == "Solo":
            base_budget_per_day[i] = np.random.uniform(3000, 10000)
        elif travel_styles[i] == "Couple":
            base_budget_per_day[i] = np.random.uniform(6000, 18000)
        elif travel_styles[i] == "Friends":
            base_budget_per_day[i] = np.random.uniform(4000, 12000) * travelers[i]
        else: # Family
            base_budget_per_day[i] = np.random.uniform(8000, 22000) * (travelers[i] * 0.7)
            
    budgets = base_budget_per_day * days + np.random.normal(0, 1000, size=num_samples)
    budgets = np.clip(budgets, 5000, 800000)
    
    # Interests (random binary flags)
    interests_matrix = np.random.randint(0, 2, size=(num_samples, len(INTEREST_KEYS)))
    
    # Outputs (targets to predict)
    
    # 1. Estimated Trip Cost
    # Cost should closely track budget, number of days, number of travelers, plus random variations.
    cost = budgets * np.random.uniform(0.75, 1.1) + (days * travelers * np.random.uniform(1500, 4500))
    cost = np.round(np.clip(cost, 4000, 950000), 2)
    
    # 2. Best Season to Visit (0: Spring, 1: Summer, 2: Autumn, 3: Winter)
    # Determined primarily by travel_month
    # Month 3-5: Spring (0), 6-8: Summer (1), 9-11: Autumn (2), 12-2: Winter (3)
    best_season = np.zeros(num_samples, dtype=int)
    for i in range(num_samples):
        m = months[i]
        if m in [3, 4, 5]:
            best_season[i] = 0 # Spring
        elif m in [6, 7, 8]:
            best_season[i] = 1 # Summer
        elif m in [9, 10, 11]:
            best_season[i] = 2 # Autumn
        else:
            best_season[i] = 3 # Winter
            
    # 3. Tourist Crowd Level (0: Low, 1: Medium, 2: High)
    # High during summer (6, 7, 8) and winter holidays (12), medium during spring/autumn, low elsewhere.
    crowd_level = np.zeros(num_samples, dtype=int)
    for i in range(num_samples):
        m = months[i]
        if m in [6, 7, 12]:
            crowd_level[i] = 2 # High
        elif m in [4, 5, 8, 10]:
            crowd_level[i] = 1 # Medium
        else:
            crowd_level[i] = 0 # Low
    # Add a bit of randomness
    noise_mask = np.random.rand(num_samples) < 0.15
    crowd_level[noise_mask] = np.random.randint(0, 3, size=np.sum(noise_mask))
    
    # 4. Trip Satisfaction Score (0 - 100)
    # Higher score if budget is ample (budget/cost ratio is high), lower score if travelers is huge but budget is low.
    satisfaction = np.zeros(num_samples)
    for i in range(num_samples):
        # Base satisfaction
        score = 65.0
        # Budget satisfaction
        daily_budget = budgets[i] / (days[i] * travelers[i])
        if daily_budget > 12000:
            score += 15
        elif daily_budget < 4000:
            score -= 15
            
        # Interest match satisfaction
        num_interests = np.sum(interests_matrix[i])
        score += num_interests * 2.0
        
        # Add random noise
        score += np.random.normal(0, 5)
        satisfaction[i] = np.clip(score, 10.0, 100.0)
        
    satisfaction = np.round(satisfaction, 1)
    
    # Build dataframe
    data = {
        "age": ages,
        "country": countries,
        "travel_style": travel_styles,
        "budget": budgets,
        "number_of_days": days,
        "number_of_travelers": travelers,
        "travel_month": months,
    }
    for idx, key in enumerate(INTEREST_KEYS):
        data[f"interest_{key}"] = interests_matrix[:, idx]
        
    data["estimated_cost"] = cost
    data["best_season"] = best_season
    data["tourist_crowd_level"] = crowd_level
    data["satisfaction_score"] = satisfaction
    
    df = pd.DataFrame(data)
    df.to_csv(DATASET_PATH, index=False)
    print(f"Generated synthetic dataset saved to {DATASET_PATH} with {num_samples} samples.")
    return df

def train():
    df = generate_synthetic_data()
    
    # Preprocessing
    # Map country and travel style to numerical values
    df['country_encoded'] = df['country'].apply(lambda x: COUNTRIES.index(x))
    df['travel_style_encoded'] = df['travel_style'].apply(lambda x: TRAVEL_STYLES.index(x))
    
    # Inputs list for training
    feature_cols = [
        "age", "country_encoded", "travel_style_encoded", "budget", 
        "number_of_days", "number_of_travelers", "travel_month"
    ] + [f"interest_{key}" for key in INTEREST_KEYS]
    
    X = df[feature_cols].values
    
    # Targets
    y_cost = df["estimated_cost"].values
    y_season = df["best_season"].values
    y_crowd = df["tourist_crowd_level"].values
    # satisfaction score is trained between 0 and 1, then scaled to 0-100 in inference
    y_satisfaction = df["satisfaction_score"].values / 100.0 
    
    # Scale numeric columns manually so we don't need scikit-learn
    # We will record min and max for features: age (0), budget (3), number_of_days (4), number_of_travelers (5), travel_month (6)
    numeric_indices = [0, 3, 4, 5, 6]
    feature_mins = {}
    feature_maxs = {}
    
    X_scaled = X.copy().astype(np.float32)
    for idx in numeric_indices:
        col_name = feature_cols[idx]
        min_val = float(np.min(X[:, idx]))
        max_val = float(np.max(X[:, idx]))
        feature_mins[col_name] = min_val
        feature_maxs[col_name] = max_val
        X_scaled[:, idx] = (X[:, idx] - min_val) / (max_val - min_val + 1e-8)
        
    # Build Keras Model with Functional API
    inputs = layers.Input(shape=(len(feature_cols),), name="input_features")
    
    # Shared layers
    x = layers.Dense(128, activation="relu")(inputs)
    x = layers.BatchNormalization()(x)
    x = layers.Dropout(0.2)(x)
    x = layers.Dense(64, activation="relu")(x)
    x = layers.BatchNormalization()(x)
    
    # Cost prediction branch
    cost_branch = layers.Dense(32, activation="relu")(x)
    cost_output = layers.Dense(1, name="cost_output")(cost_branch)
    
    # Season prediction branch (4 classes)
    season_branch = layers.Dense(32, activation="relu")(x)
    season_output = layers.Dense(4, activation="softmax", name="season_output")(season_branch)
    
    # Crowd Level prediction branch (3 classes)
    crowd_branch = layers.Dense(32, activation="relu")(x)
    crowd_output = layers.Dense(3, activation="softmax", name="crowd_output")(crowd_branch)
    
    # Satisfaction score branch (0 to 1)
    satisfaction_branch = layers.Dense(32, activation="relu")(x)
    satisfaction_output = layers.Dense(1, activation="sigmoid", name="satisfaction_output")(satisfaction_branch)
    
    model = Model(inputs=inputs, outputs=[cost_output, season_output, crowd_output, satisfaction_output])
    
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=0.002),
        loss={
            "cost_output": "mse",
            "season_output": "sparse_categorical_crossentropy",
            "crowd_output": "sparse_categorical_crossentropy",
            "satisfaction_output": "mse"
        },
        metrics={
            "cost_output": "mae",
            "season_output": "accuracy",
            "crowd_output": "accuracy",
            "satisfaction_output": "mae"
        }
    )
    
    print("Training the deep learning model...")
    # Train the model
    model.fit(
        X_scaled,
        {
            "cost_output": y_cost,
            "season_output": y_season,
            "crowd_output": y_crowd,
            "satisfaction_output": y_satisfaction
        },
        epochs=35,
        batch_size=32,
        validation_split=0.15,
        verbose=1
    )
    
    # Save model and preprocessing parameters
    model.save(MODEL_PATH)
    print(f"Model saved to {MODEL_PATH}")
    
    params = {
        "countries": COUNTRIES,
        "travel_styles": TRAVEL_STYLES,
        "seasons": SEASONS,
        "crowd_levels": CROWD_LEVELS,
        "interests": INTEREST_KEYS,
        "feature_mins": feature_mins,
        "feature_maxs": feature_maxs,
        "feature_cols": feature_cols
    }
    
    with open(PARAMS_PATH, "w") as f:
        json.dump(params, f, indent=4)
    print(f"Preprocessing parameters saved to {PARAMS_PATH}")

if __name__ == "__main__":
    train()
