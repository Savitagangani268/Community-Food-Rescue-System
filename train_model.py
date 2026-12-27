"""
train_model.py: Trains a scikit-learn Food Matching Model.
Uses historical donation/NGO claim features to predict match quality (0-100 score).
Saves trained pipeline to matching_model.joblib.
"""

import os
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
import joblib

def generate_synthetic_training_data(n_samples=500):
    """
    Generates synthetic training dataset based on food rescue dynamics:
    Features:
      0: distance_km (0 to 50 km)
      1: hours_until_expiry (0.5 to 72 hours)
      2: quantity (5 to 150 kg/portions)
      3: ngo_capacity (20 to 300 beneficiaries)
    Target:
      match_score: 0 to 100
    """
    np.random.seed(42)
    
    # 0. Distance (exponential distribution, mostly within 25 km)
    distance_km = np.random.exponential(scale=10.0, size=n_samples)
    distance_km = np.clip(distance_km, 0.2, 50.0)
    
    # 1. Hours to expiry
    hours_until_expiry = np.random.uniform(1.0, 48.0, size=n_samples)
    
    # 2. Quantity
    quantity = np.random.uniform(5.0, 100.0, size=n_samples)
    
    # 3. NGO Capacity
    ngo_capacity = np.random.uniform(30.0, 200.0, size=n_samples)
    
    # Target formula with realistic noise
    # Shorter distance -> higher score
    # Closer to expiry -> higher urgency
    # Quantity close to capacity -> higher score
    dist_factor = np.exp(-distance_km / 15.0) * 40.0
    
    # Expiry factor: urgent (<12h) gets high score
    expiry_factor = np.clip(1.0 - (hours_until_expiry / 36.0), 0.1, 1.0) * 40.0
    
    # Capacity fit: ratio of quantity / capacity
    ratio = quantity / np.maximum(ngo_capacity, 1.0)
    capacity_factor = np.where((ratio >= 0.2) & (ratio <= 1.2), 20.0, 10.0)
    
    noise = np.random.normal(0, 3.0, size=n_samples)
    
    target_score = np.clip(dist_factor + expiry_factor + capacity_factor + noise, 0.0, 100.0)
    
    X = np.column_stack([distance_km, hours_until_expiry, quantity, ngo_capacity])
    y = target_score
    return X, y

def train_and_save_model(output_path="matching_model.joblib"):
    print("Generating synthetic food rescue dataset for ML model training...")
    X, y = generate_synthetic_training_data(1000)
    
    pipeline = Pipeline([
        ('scaler', StandardScaler()),
        ('regressor', RandomForestRegressor(n_estimators=100, random_state=42, max_depth=8))
    ])
    
    print("Fitting scikit-learn RandomForestRegressor pipeline...")
    pipeline.fit(X, y)
    
    joblib.dump(pipeline, output_path)
    print(f"Scikit-learn food matching model successfully trained and saved to: {output_path}")

if __name__ == '__main__':
    train_and_save_model()
