from flask import Flask, render_template, jsonify, request, session, redirect, url_for, flash
from dataclasses import dataclass
from typing import List, Dict, Tuple
import json
from datetime import datetime
import secrets
import pickle
import numpy as np
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
import os
import pandas as pd
import joblib
from werkzeug.utils import secure_filename
import time

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)

# Admin configuration
ADMIN_USERNAME = "admin123"
ADMIN_PASSWORD = "admin"  # In production, use environment variables or hashed passwords

# File upload configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'xlsx', 'xls'}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

@dataclass
class Barangay:
    """Data class for barangay information"""
    name: str
    lat: float
    lon: float
    population: int
    business_count: int
    infrastructure_score: float
    accessibility_score: float
    
    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "lat": self.lat,
            "lon": self.lon,
            "population": self.population,
            "business_count": self.business_count,
            "infrastructure_score": self.infrastructure_score,
            "accessibility_score": self.accessibility_score
        }

class BusinessTypeConfig:
    """Configuration for different business types"""
    TYPES = {
        "retail": {
            "name": "Retail Store",
            "min_population": 1500,
            "income_weight": 0.35,
            "competition_tolerance": 0.5,
            "foot_traffic_importance": 0.4,
            "subcategories": {
                "Sari-sari store": {"min_population": 1500, "income_weight": 0.20, "competition_tolerance": 0.9, "foot_traffic_importance": 0.6},
                "General Merchandise": {"min_population": 1500, "income_weight": 0.35, "competition_tolerance": 0.5, "foot_traffic_importance": 0.5},
                "Convenience Store / Mini Mart": {"min_population": 1500, "income_weight": 0.45, "competition_tolerance": 0.4, "foot_traffic_importance": 0.8},
                "Auto Parts & Supplies": {"min_population": 1500, "income_weight": 0.50, "competition_tolerance": 0.6, "foot_traffic_importance": 0.3},
                "Beauty & Cosmetics": {"min_population": 1500, "income_weight": 0.55, "competition_tolerance": 0.5, "foot_traffic_importance": 0.6},
                "Meat / Food Retail": {"min_population": 1500, "income_weight": 0.30, "competition_tolerance": 0.6, "foot_traffic_importance": 0.7},
                "Party Supplies": {"min_population": 1500, "income_weight": 0.50, "competition_tolerance": 0.7, "foot_traffic_importance": 0.4},
                "Online Retail Shop": {"min_population": 1500, "income_weight": 0.60, "competition_tolerance": 0.3, "foot_traffic_importance": 0.1}
            }
        },
        "food": {
            "name": "Food Service",
            "min_population": 2000,
            "income_weight": 0.30,
            "competition_tolerance": 0.5,
            "foot_traffic_importance": 0.45,
            "subcategories": {
                "Restaurant / Eatery / Carinderia": {"min_population": 2000, "income_weight": 0.30, "competition_tolerance": 0.35, "foot_traffic_importance": 0.95},
                "Catering Services": {"min_population": 2000, "income_weight": 0.50, "competition_tolerance": 0.65, "foot_traffic_importance": 0.15},
                "Bakery / Bakeshop / Pastry": {"min_population": 2000, "income_weight": 0.25, "competition_tolerance": 0.60, "foot_traffic_importance": 0.85},
                "Snack / Beverage Shop (Milk tea, coffee, etc.)": {"min_population": 2000, "income_weight": 0.45, "competition_tolerance": 0.30, "foot_traffic_importance": 0.95},
                "Food Processing": {"min_population": 2000, "income_weight": 0.40, "competition_tolerance": 0.75, "foot_traffic_importance": 0.05},
                "Seafood / Specialty Food": {"min_population": 2000, "income_weight": 0.35, "competition_tolerance": 0.65, "foot_traffic_importance": 0.45}
            }
        },
        "service": {
            "name": "Service Business",
            "min_population": 2000,
            "income_weight": 0.40,
            "competition_tolerance": 0.5,
            "foot_traffic_importance": 0.25,
            "subcategories": {
                "IT / Computer Services": {"min_population": 2000, "income_weight": 0.45, "competition_tolerance": 0.45, "foot_traffic_importance": 0.25},
                "Rental / Boarding / Lodging": {"min_population": 2000, "income_weight": 0.40, "competition_tolerance": 0.55, "foot_traffic_importance": 0.35},
                "Car Wash / Auto Services": {"min_population": 2000, "income_weight": 0.35, "competition_tolerance": 0.70, "foot_traffic_importance": 0.65},
                "Water Refilling Station": {"min_population": 2000, "income_weight": 0.20, "competition_tolerance": 0.90, "foot_traffic_importance": 0.45},
                "Agricultural Services": {"min_population": 2000, "income_weight": 0.25, "competition_tolerance": 0.80, "foot_traffic_importance": 0.15},
                "Transport Services": {"min_population": 2000, "income_weight": 0.30, "competition_tolerance": 0.75, "foot_traffic_importance": 0.70},
                "Repair and Maintenance Services": {"min_population": 2000, "income_weight": 0.35, "competition_tolerance": 0.70, "foot_traffic_importance": 0.25},
                "Training Center / Review Center": {"min_population": 2000, "income_weight": 0.50, "competition_tolerance": 0.45, "foot_traffic_importance": 0.50},
                "Engineering Services": {"min_population": 2000, "income_weight": 0.60, "competition_tolerance": 0.50, "foot_traffic_importance": 0.15},
                "Financial Services": {"min_population": 2000, "income_weight": 0.65, "competition_tolerance": 0.40, "foot_traffic_importance": 0.35},
                "Business / Consultancy Services": {"min_population": 2000, "income_weight": 0.65, "competition_tolerance": 0.50, "foot_traffic_importance": 0.10},
                "Leasing / Commercial Spaces": {"min_population": 2000, "income_weight": 0.55, "competition_tolerance": 0.55, "foot_traffic_importance": 0.25}
            }
        },
        "wholesale": {
            "name": "Wholesale/Distribution",
            "min_population": 3000,
            "income_weight": 0.25,
            "competition_tolerance": 0.6,
            "foot_traffic_importance": 0.15,
            "subcategories": {
                "Hardware & Construction Supplies": {"min_population": 3000, "income_weight": 0.30, "competition_tolerance": 0.65, "foot_traffic_importance": 0.25},
                "Agricultural Supplies": {"min_population": 3000, "income_weight": 0.25, "competition_tolerance": 0.75, "foot_traffic_importance": 0.15},
                "Marine / Fishing Supplies": {"min_population": 3000, "income_weight": 0.25, "competition_tolerance": 0.75, "foot_traffic_importance": 0.15},
                "Steel / Roofing Materials": {"min_population": 3000, "income_weight": 0.35, "competition_tolerance": 0.65, "foot_traffic_importance": 0.20},
                "General Trading": {"min_population": 3000, "income_weight": 0.30, "competition_tolerance": 0.65, "foot_traffic_importance": 0.20},
                "Junk Shop / Recycling": {"min_population": 3000, "income_weight": 0.20, "competition_tolerance": 0.90, "foot_traffic_importance": 0.10}
            }
        },
        "healthcare": {
            "name": "Healthcare/Pharmacy",
            "min_population": 2500,
            "income_weight": 0.35,
            "competition_tolerance": 0.5,
            "foot_traffic_importance": 0.30,
            "subcategories": {
                "Medical Clinic": {"min_population": 2500, "income_weight": 0.45, "competition_tolerance": 0.45, "foot_traffic_importance": 0.6},
                "Dental Clinic": {"min_population": 2500, "income_weight": 0.55, "competition_tolerance": 0.5, "foot_traffic_importance": 0.5},
                "Pharmacy / Drugstore": {"min_population": 2500, "income_weight": 0.30, "competition_tolerance": 0.70, "foot_traffic_importance": 0.85},
                "Optical Clinic": {"min_population": 2500, "income_weight": 0.50, "competition_tolerance": 0.5, "foot_traffic_importance": 0.45},
                "Diagnostic / Laboratory": {"min_population": 2500, "income_weight": 0.55, "competition_tolerance": 0.45, "foot_traffic_importance": 0.5},
                "Veterinary Clinic": {"min_population": 2500, "income_weight": 0.40, "competition_tolerance": 0.6, "foot_traffic_importance": 0.35}
            }
        }
    }

    @classmethod
    def get_subcategories(cls, business_type_key: str) -> List[str]:
        subcat_map = cls.TYPES.get(business_type_key, cls.TYPES["retail"]).get("subcategories", {})
        return list(subcat_map.keys())

    @classmethod
    def get_scoring_config(cls, business_type_key: str, subcategory: str = "") -> Dict:
        base_config = cls.TYPES.get(business_type_key, cls.TYPES["retail"]).copy()
        subcategory_map = base_config.get("subcategories", {})
        selected_subcategory_config = subcategory_map.get(subcategory, {})
        return {
            "name": base_config["name"],
            "min_population": selected_subcategory_config.get("min_population", base_config["min_population"]),
            "income_weight": selected_subcategory_config.get("income_weight", base_config["income_weight"]),
            "competition_tolerance": selected_subcategory_config.get("competition_tolerance", base_config["competition_tolerance"]),
            "foot_traffic_importance": selected_subcategory_config.get("foot_traffic_importance", base_config["foot_traffic_importance"])
        }

class DataCollectionSimulator:
    """Simulates data collection from various sources"""
    
    @staticmethod
    def collect_barangay_data() -> List[Barangay]:
        """Simulate data collection from census, surveys, and government records"""
        raw_data = [
            {"name": "Poblacion", "lat": 8.5369015, "lon": 126.1198959, "population": 13667, 
             "business_count": 684, "infrastructure": 8.5, "accessibility": 9.0},
            {"name": "Amaga", "lat": 8.53230401952038, "lon": 126.06964095512242, "population": 3549, 
             "business_count": 35, "infrastructure": 8.5, "accessibility": 9.0},
            {"name": "Bahi", "lat": 8.5124712, "lon": 126.0435944, "population": 2460, 
             "business_count": 24, "infrastructure": 5.0, "accessibility": 4.5},
            {"name": "Cabacungan", "lat": 8.5274076, "lon": 126.3171158, "population": 1846, 
             "business_count": 38, "infrastructure": 4.5, "accessibility": 4.0},
            {"name": "Campbagang", "lat": 8.5060138, "lon": 126.0224978, "population": 2810, 
             "business_count": 47, "infrastructure": 4.0, "accessibility": 3.5},
            {"name": "Causwagan", "lat": 8.5117566, "lon": 126.1592102, "population": 713, 
             "business_count": 4, "infrastructure": 6.5, "accessibility": 7.0},
            {"name": "Dapdap", "lat": 8.5336866, "lon": 126.1327362, "population": 1823, 
             "business_count": 23, "infrastructure": 6.5, "accessibility": 7.0},
            {"name": "Dughan", "lat": 8.5194683, "lon": 126.1216507, "population": 1691, 
             "business_count": 33, "infrastructure": 7.5, "accessibility": 9.5},
            {"name": "Gamut", "lat": 8.5298461, "lon": 126.2407503, "population": 3987, 
             "business_count": 60, "infrastructure": 5.0, "accessibility": 5.5},
            {"name": "Guinhalinan", "lat": 8.46808585, "lon": 126.0724274, "population": 1763, 
             "business_count": 18, "infrastructure": 4.5, "accessibility": 4.0},
            {"name": "Javier", "lat": 8.4885178, "lon": 126.0855942, "population": 2537, 
             "business_count": 39, "infrastructure": 5.5, "accessibility": 5.0},
            {"name": "Kinayan", "lat": 8.5287554, "lon": 126.1416309, "population": 1459, 
             "business_count": 6, "infrastructure": 7.0, "accessibility": 7.5},
            {"name": "Mamis", "lat": 8.5105426, "lon": 126.0757542, "population": 731, 
             "business_count": 9, "infrastructure": 5.5, "accessibility": 5.5},
            {"name": "Rizal", "lat": 8.539819958, "lon": 126.1636126, "population": 2024, 
             "business_count": 11, "infrastructure": 6.8, "accessibility": 7.2},
            {"name": "San Jose", "lat": 8.50424032887867, "lon": 126.10426376880926, "population": 1288, 
             "business_count": 1, "infrastructure": 3.0, "accessibility": 3.5},
            {"name": "San Roque", "lat": 8.5162601, "lon": 126.2001724, "population": 970, 
             "business_count": 2, "infrastructure": 5.8, "accessibility": 6.0},
            {"name": "San Vicente", "lat": 8.536886730511013, "lon": 126.09247980864696, "population": 1461, 
             "business_count": 9, "infrastructure": 7.5, "accessibility": 8.0},
            {"name": "Sua", "lat": 8.54802131, "lon": 126.1885411, "population": 1154, 
             "business_count": 4, "infrastructure": 6.2, "accessibility": 6.8},
            {"name": "Sudlon", "lat": 8.5467625, "lon": 126.0778427, "population": 477, 
             "business_count": 1, "infrastructure": 5.0, "accessibility": 4.0},
            {"name": "Tambis", "lat": 8.5373669, "lon": 126.0496063, "population": 7014, 
             "business_count": 77, "infrastructure": 7.0, "accessibility": 8.5},
            {"name": "Unidad", "lat": 8.5332727, "lon": 126.2303619, "population": 1189, 
             "business_count": 20, "infrastructure": 6.0, "accessibility": 6.5},
            {"name": "Wakat", "lat": 8.5629396, "lon": 126.1158295, "population": 3187, 
             "business_count": 31, "infrastructure": 8.5, "accessibility": 9.0},
        ]
        
        return [Barangay(
            name=d["name"],
            lat=d["lat"],
            lon=d["lon"],
            population=d["population"],
            business_count=d["business_count"],
            infrastructure_score=d["infrastructure"],
            accessibility_score=d["accessibility"]
        ) for d in raw_data]

    @staticmethod
    def collect_type_business_counts(business_type_key: str, business_subcategory: str = "") -> Dict[str, int]:
        """Collect counts by barangay for selected business type/subcategory."""
        type_name = BusinessTypeConfig.TYPES.get(business_type_key, BusinessTypeConfig.TYPES["retail"])["name"]
        candidate_files = ["data_with_subcategories.xlsx", "data_cleaned_categorized.xlsx", "data_cleaned.xlsx"]

        for dataset_file in candidate_files:
            if not os.path.exists(dataset_file):
                continue
            try:
                data = pd.read_excel(dataset_file, engine='openpyxl')
                data.columns = data.columns.str.strip()
                if "Barangay" in data.columns and "Main Office - Barangay" in data.columns:
                    # Use Main Office - Barangay as primary address source.
                    main_office = data["Main Office - Barangay"].astype(str).str.strip()
                    has_main_office = data["Main Office - Barangay"].notna() & (main_office != "")
                    data.loc[has_main_office, "Barangay"] = data.loc[has_main_office, "Main Office - Barangay"]
                if "Business Type > Subcategory" in data.columns and "Business_Type" not in data.columns:
                    data["Business_Type"] = data["Business Type > Subcategory"].astype(str).str.split(">").str[0].str.strip()
                    data["Business_Subcategory"] = data["Business Type > Subcategory"].astype(str).str.split(">").str[-1].str.strip()
                if "Business_Type" not in data.columns or "Barangay" not in data.columns:
                    continue

                filtered = data[data["Business_Type"].astype(str).str.strip() == type_name]
                if business_subcategory and "Business_Subcategory" in filtered.columns:
                    filtered = filtered[
                        filtered["Business_Subcategory"].astype(str).str.strip() == business_subcategory
                    ]

                grouped = filtered.groupby("Barangay").size().to_dict()
                return {str(k).strip().upper(): int(v) for k, v in grouped.items()}
            except Exception:
                continue

        return {}

class ModelLoader:
    """Loads and manages the business feasibility model"""
    
    def __init__(self, model_path='business_feasibility_model_no_leakage.pkl'):
        self.model_path = model_path
        self.model = None
        self.model_info = {}
        self.load_model()
    
    def load_model(self):
        """Load the pickled model file"""
        try:
            if os.path.exists(self.model_path):
                # Model is saved via joblib.dump, so load with joblib first.
                # Fallback to pickle for backward compatibility.
                try:
                    self.model = joblib.load(self.model_path)
                except Exception:
                    with open(self.model_path, 'rb') as f:
                        self.model = pickle.load(f)
                print(f"Model loaded successfully from {self.model_path}")
                self.extract_model_info()
            else:
                print(f"⚠ Model file not found: {self.model_path}")
                print("⚠ Using simulated model data")
                self.use_simulated_model()
        except Exception as e:
            print(f"{e}")
            print("")
            self.use_simulated_model()
    
    def extract_model_info(self):
        """Extract information from the loaded model"""
        if self.model is None:
            return
        
        # Get algorithm name
        algorithm_name = type(self.model).__name__
        
        # Extract training samples
        training_samples = "Unknown"
        if hasattr(self.model, 'n_samples_'):
            training_samples = self.model.n_samples_
        elif hasattr(self.model, 'n_features_in_'):
            training_samples = f"{self.model.n_features_in_} features"
        
        # Extract latest true training metrics from model history when available.
        latest_metrics = self._get_latest_training_metrics()
        accuracy = latest_metrics.get("accuracy", 0.0)
        
        # Try to get feature importances
        features = []
        if hasattr(self.model, 'feature_names_in_'):
            features = list(self.model.feature_names_in_)
        elif hasattr(self.model, 'n_features_in_'):
            features = [f"Feature_{i+1}" for i in range(self.model.n_features_in_)]
        
        self.model_info = {
            "algorithm": algorithm_name,
            "features": features if features else ["population", "business_count"],
            "accuracy": accuracy,
            "cv_accuracy": latest_metrics.get("cv_accuracy", 0.0),
            "training_samples": latest_metrics.get("samples", training_samples)
        }
        
        print(f"  Algorithm: {algorithm_name}")
        print(f"  Training Samples: {training_samples}")
        print(f"  Accuracy: {accuracy:.3f}")
    
    def use_simulated_model(self):
        """Fallback to simulated model if pickle file not available"""
        latest_metrics = self._get_latest_training_metrics()
        self.model_info = {
            "algorithm": "Random Forest Classifier (Trained)",
            "features": ["population", "business_count"],
            "accuracy": latest_metrics.get("accuracy", 0.0),
            "cv_accuracy": latest_metrics.get("cv_accuracy", 0.0),
            "training_samples": latest_metrics.get("samples", 0)
        }

    def _get_latest_training_metrics(self) -> Dict:
        try:
            if os.path.exists('model_history.json'):
                with open('model_history.json', 'r') as f:
                    history = json.load(f)
                if history:
                    latest = history[-1]
                    return {
                        "accuracy": float(latest.get("accuracy", 0.0)),
                        "cv_accuracy": float(latest.get("cv_accuracy", 0.0)),
                        "samples": latest.get("samples", 0)
                    }
        except Exception:
            pass
        return {"accuracy": 0.0, "cv_accuracy": 0.0, "samples": 0}
    
    def get_model_info(self) -> Dict:
        """Return model information for the report"""
        return self.model_info
    
    def predict(self, features: np.ndarray):
        """Make prediction using the loaded model"""
        if self.model is None:
            return None
        
        # Check if model has predict method (scikit-learn model)
        if hasattr(self.model, 'predict'):
            try:
                return self.model.predict(features)
            except Exception as e:
                print(f"Prediction error: {e}")
                return None
        else:
            # If it's not a model with predict method, don't use it
            print(f"Loaded object is not a scikit-learn model (type: {type(self.model).__name__})")
            return None

# Initialize the model loader globally
model_loader = ModelLoader('business_feasibility_model_no_leakage.pkl')

class PredictiveModel:
    """Uses the loaded ML model for feasibility prediction"""
    
    @staticmethod
    def train_model(barangay_data: List[Barangay]) -> Dict:
        """Return the loaded model information"""
        return model_loader.get_model_info()
    
    @staticmethod
    def predict_feasibility(
        barangay: Barangay,
        business_type: str,
        capital: float,
        business_subcategory: str = "",
        same_subcategory_business_count: int = None
    ) -> Tuple[str, float, Dict]:
        """Calculate feasibility score based on business type and investment"""
        
        scoring_config = BusinessTypeConfig.get_scoring_config(business_type, business_subcategory)
        adjusted_min_population = max(1, scoring_config["min_population"])
        
        # Population adequacy (0-35 points) - increased weight since we removed income
        pop_score = min(barangay.population / adjusted_min_population, 2.0) * 17.5
        
        # Competition analysis (0-25 points) against same business subcategory.
        subcategory_business_count = barangay.business_count if same_subcategory_business_count is None else same_subcategory_business_count
        business_density = subcategory_business_count / (barangay.population / 1000)
        # Higher competition_tolerance should reduce the penalty.
        import math
        density_penalty = math.log1p(business_density) * 5 * (1.2 - scoring_config["competition_tolerance"])
        
        # APPLY the penalty here:
        competition_score = max(5, 25 - density_penalty)
        
        # Infrastructure (0-20 points) - increased weight
        infra_score = barangay.infrastructure_score * 2.0
        
        # Accessibility (0-20 points) - tuned by subcategory foot-traffic importance.
        access_multiplier = 1.2 + (scoring_config["foot_traffic_importance"] * 0.8)
        access_score = min(20, barangay.accessibility_score * access_multiplier)
        
        # Capital efficiency (0-20 points) - increased weight
        # Using population as proxy for market size instead of income
        market_potential = barangay.population * 5000  # Assume average spending of ₱5000
        capital_efficiency = market_potential / capital
        income_multiplier = 0.7 + scoring_config["income_weight"]
        capital_score = min((capital_efficiency / 200) * income_multiplier, 1.0) * 20
        
        # Calculate total score and clamp to 0-100 range for report consistency.
        total_score_raw = pop_score + competition_score + infra_score + access_score + capital_score
        total_score = max(0, min(100, total_score_raw))
        
        # Use the loaded model for prediction if available (for binary classification)
# Use the loaded model for prediction if available (for binary classification)
        model_prediction = None
        # FIXED: Check if model exists AND has predict method
        if model_loader.model is not None and hasattr(model_loader.model, 'predict'):
            try:
                # Build prediction row that can support legacy or enriched models.
                prediction_row = pd.DataFrame([{
                    "population": barangay.population,
                    "business_count": barangay.business_count,
                    "business_count_same_subcategory": subcategory_business_count,
                    "Business_Type": scoring_config["name"],
                    "Business_Subcategory": business_subcategory or "Unspecified"
                }])

                if hasattr(model_loader.model, "feature_names_in_"):
                    expected_features = list(model_loader.model.feature_names_in_)
                    prediction_features = pd.get_dummies(
                        prediction_row,
                        columns=["Business_Type", "Business_Subcategory"],
                        dtype=int
                    )
                    prediction_features = prediction_features.reindex(columns=expected_features, fill_value=0)
                    prediction = model_loader.predict(prediction_features.values)
                else:
                    features = np.array([[
                        barangay.population,
                        barangay.business_count
                    ]])
                    prediction = model_loader.predict(features)
                if prediction is not None:
                    model_prediction = "High" if prediction[0] == 1 else "Low"
                    print(f"Model prediction for {barangay.name}: {model_prediction}")
            except Exception as e:
                print(f"Could not use model for prediction: {e}")
        
        # Determine feasibility level strictly from the rule-based score.
        # Model output is kept as an auxiliary signal only.
        if total_score >= 75:
            feasibility = "High"
        elif total_score >= 55:
            feasibility = "Medium"
        else:
            feasibility = "Low"
        
        # Detailed breakdown
        breakdown = {
            "population_score": round(pop_score, 1),
            "competition_score": round(competition_score, 1),
            "infrastructure_score": round(infra_score, 1),
            "accessibility_score": round(access_score, 1),
            "capital_efficiency_score": round(capital_score, 1),
            "business_density": round(business_density, 2),
            "same_subcategory_business_count": subcategory_business_count,
            "market_potential": round(barangay.population * 5000, 0),  # Estimated market potential
            "business_subcategory": business_subcategory or "Unspecified",
            "config_min_population": scoring_config["min_population"],
            "config_income_weight": scoring_config["income_weight"],
            "config_competition_tolerance": scoring_config["competition_tolerance"],
            "config_foot_traffic_importance": scoring_config["foot_traffic_importance"],
            "model_signal": model_prediction if model_prediction else "Unavailable"
        }
        
        return feasibility, round(total_score, 1), breakdown

class GeospatialAnalyzer:
    """Handles geospatial analysis and location recommendations"""
    
    @staticmethod
    def analyze_proximity(barangays: List[Barangay], preferred_location: str = None) -> Dict:
        """Analyze spatial relationships between barangays"""
        analysis = {}
        
        for barangay in barangays:
            nearby_population = sum(b.population for b in barangays 
                                   if b.name != barangay.name and 
                                   GeospatialAnalyzer._calculate_distance(barangay, b) < 5)
            
            analysis[barangay.name] = {
                "nearby_population": nearby_population,
                "catchment_area": barangay.population + nearby_population,
                "is_preferred": barangay.name.lower() == (preferred_location or "").lower()
            }
        
        return analysis
    
    @staticmethod
    def _calculate_distance(b1: Barangay, b2: Barangay) -> float:
        """Simple Euclidean distance (simplified for demo)"""
        return ((b1.lat - b2.lat)**2 + (b1.lon - b2.lon)**2)**0.5 * 111  # Rough km conversion

class ReportGenerator:
    """Generates comprehensive feasibility reports"""
    
    @staticmethod
    def generate_report(analysis_results: List[Dict], business_type: str,
                    capital: float, model_info: Dict, business_subcategory: str = "") -> Dict:
        """Generate final feasibility report"""
        
        sorted_results = sorted(analysis_results, key=lambda x: x["score"], reverse=True)
        
        top_3 = sorted_results[:3]
        high_feasibility = [r for r in analysis_results if r["feasibility"] == "High"]
        
        recommendations = []
        for i, result in enumerate(top_3, 1):
            roi_data = ReportGenerator._estimate_roi(result, capital)
            
            recommendations.append({
                "rank": i,
                "barangay": result["barangay"],
                "score": result["score"],
                "feasibility": result["feasibility"],
                "reason": ReportGenerator._generate_reason(result, business_type),
                "roi_estimate": roi_data,  # Now passing the full dict
                "risks": ReportGenerator._identify_risks(result),
                "location": {"lat": result["lat"], "lon": result["lon"]},
                "breakdown": result["breakdown"],
                "population": result["population"]
            })
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "input_parameters": {
                "business_type": BusinessTypeConfig.TYPES[business_type]["name"],
                "business_subcategory": business_subcategory or "Unspecified",
                "capital_investment": f"₱{capital:,.0f}",
                "analysis_date": datetime.now().strftime("%B %d, %Y")
            },
            "model_performance": {
                **model_info,
                "accuracy_percent": int(model_info.get('accuracy', 0.0) * 100),
                "cv_accuracy_percent": int(model_info.get('cv_accuracy', 0.0) * 100)
            },
            "analysis_summary": {
                "total_locations": len(analysis_results),
                "high_feasibility_count": len(high_feasibility),
                "average_score": round(sum(r["score"] for r in analysis_results) / len(analysis_results), 1),
                "best_location": top_3[0]["barangay"] if top_3 else "N/A"
            },
            "top_recommendations": recommendations,
            "all_results": sorted_results
        }
        
        return report
    
    @staticmethod
    def _generate_reason(result: Dict, business_type: str) -> str:
        """Generate explanation for recommendation"""
        reasons = []
        
        breakdown = result.get("breakdown", {})
        
        if breakdown.get("population_score", 0) > 10:
            reasons.append(f"Strong population base of {result['population']:,}")
        
        if breakdown.get("competition_score", 0) > 15:
            reasons.append("Low competition environment")
        
        if breakdown.get("infrastructure_score", 0) > 10:
            reasons.append("Good infrastructure")
        
        if breakdown.get("accessibility_score", 0) > 10:
            reasons.append("Excellent accessibility")
        
        return "; ".join(reasons) if reasons else "Moderate market conditions"
    
    @staticmethod
    def _estimate_roi(result: Dict, capital: float) -> Dict:
        """Estimate ROI timeframe with probability based on model accuracy"""
        score = result["score"]
        model_accuracy = model_loader.model_info.get('accuracy', 0.0)
        
        # Base ROI estimates by feasibility level
        if score >= 75:  # High feasibility
            base_months = 15  # 12-18 months average
            roi_range = "12-18 months"
            base_probability = 0.70
            quality = "Excellent"
            market_position = "Below market average"
        elif score >= 60:  # Medium-High
            base_months = 21  # 18-24 months average
            roi_range = "18-24 months"
            base_probability = 0.60
            quality = "Good"
            market_position = "Slightly below market average"
        elif score >= 50:  # Medium
            base_months = 30  # 24-36 months average
            roi_range = "24-36 months"
            base_probability = 0.50
            quality = "Good"
            market_position = "Average market return"
        elif score >= 40:  # Medium-Low
            base_months = 42  # 36-48 months average
            roi_range = "36-48 months"
            base_probability = 0.40
            quality = "Fair"
            market_position = "Slightly above market average"
        else:  # Low feasibility
            base_months = 54  # 48-60 months average
            roi_range = "48-60 months"
            base_probability = 0.30
            quality = "Poor"
            market_position = "Above market average"
        
        # Adjust probability based on model accuracy
        # Higher accuracy means more confidence in the prediction
        confidence_factor = model_accuracy
        adjusted_probability = base_probability * confidence_factor
        
        # Calculate risk-adjusted ROI
        risk_factor = 1.0 - (score / 100)  # Lower score = higher risk
        risk_adjusted_months = base_months * (1 + risk_factor * 0.3)
        
        # Format the probability as percentage
        probability_percent = int(adjusted_probability * 100)
        
        return {
            "range": roi_range,
            "probability": probability_percent,
            "quality": quality,
            "market_position": market_position,
            "risk_adjusted_months": round(risk_adjusted_months, 1),
            "confidence": round(confidence_factor * 100)
        }
    
    @staticmethod
    def _identify_risks(result: Dict) -> List[str]:
        """Identify potential risks"""
        risks = []
        breakdown = result.get("breakdown", {})
        
        if breakdown.get("competition_score", 0) < 10:
            risks.append("High competition")
        
        if breakdown.get("infrastructure_score", 0) < 8:
            risks.append("Limited infrastructure")
        
        if breakdown.get("capital_efficiency_score", 0) < 5:
            risks.append("Capital efficiency concerns")
        
        if result.get("population", 0) < 2000:
            risks.append("Small market size")
        
        return risks if risks else ["Minimal identified risks"]

# ==================== ADMIN ROUTES ====================

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_dataset_info():
    """Get information about the current dataset"""
    try:
        if os.path.exists('data_cleaned.xlsx'):
            data = pd.read_excel('data_cleaned.xlsx', engine='openpyxl')
            mod_time = os.path.getmtime('data_cleaned.xlsx')
            last_modified = datetime.fromtimestamp(mod_time).strftime('%Y-%m-%d %H:%M')
            return {
                'exists': True,
                'rows': len(data),
                'columns': list(data.columns),
                'last_modified': last_modified
            }
    except Exception as e:
        print(f"Error reading dataset: {e}")
    return {'exists': False, 'rows': 0, 'columns': [], 'last_modified': 'N/A'}


def get_available_subcategories_by_type() -> Dict[str, List[str]]:
    """Return configured subcategories filtered by what exists in dataset."""
    candidate_files = ["data_with_subcategories.xlsx", "data_cleaned_categorized.xlsx", "data_cleaned.xlsx"]
    dataset_file = next((f for f in candidate_files if os.path.exists(f)), None)

    # Default: all configured options if no dataset is available.
    configured_map = {k: BusinessTypeConfig.get_subcategories(k) for k in BusinessTypeConfig.TYPES}
    if not dataset_file:
        return configured_map

    try:
        data = pd.read_excel(dataset_file, engine='openpyxl')
        data.columns = data.columns.str.strip()

        if 'Business Type > Subcategory' in data.columns:
            split_series = data['Business Type > Subcategory'].astype(str).str.split('>')
            if 'Business_Type' not in data.columns:
                data['Business_Type'] = split_series.str[0].str.strip()
            if 'Business_Subcategory' not in data.columns:
                data['Business_Subcategory'] = split_series.str[-1].str.strip()

        if 'Business_Type' not in data.columns or 'Business_Subcategory' not in data.columns:
            return configured_map

        # Build actual subcategory sets found in file, by business type name.
        present_by_type_name = {}
        for type_name, group in data.dropna(subset=['Business_Type', 'Business_Subcategory']).groupby('Business_Type'):
            present_by_type_name[str(type_name).strip()] = set(
                group['Business_Subcategory'].astype(str).str.strip().tolist()
            )

        filtered_map = {}
        for type_key, type_cfg in BusinessTypeConfig.TYPES.items():
            configured = BusinessTypeConfig.get_subcategories(type_key)
            present = present_by_type_name.get(type_cfg["name"], set())
            filtered = [sub for sub in configured if sub in present]
            filtered_map[type_key] = filtered if filtered else configured

        return filtered_map
    except Exception:
        return configured_map

def get_model_history():
    """Get model training history"""
    try:
        if os.path.exists('model_history.json'):
            with open('model_history.json', 'r') as f:
                return json.load(f)
    except:
        pass
    return []

def get_upload_excel_files() -> List[str]:
    """Return available Excel files from uploads directory."""
    if not os.path.exists(UPLOAD_FOLDER):
        return []
    files = []
    for name in os.listdir(UPLOAD_FOLDER):
        lower = name.lower()
        if lower.endswith(".xlsx") or lower.endswith(".xls"):
            files.append(name)
    return sorted(files)


def train_model_with_dataset(selected_upload_file: str = None):
    """Train the model using the Excel dataset WITHOUT data leakage"""
    try:
        # Build candidate dataset paths. If admin selected an uploads file,
        # prioritize it first.
        candidate_paths = []
        if selected_upload_file:
            safe_name = secure_filename(selected_upload_file)
            selected_path = os.path.join(UPLOAD_FOLDER, safe_name)
            if not os.path.exists(selected_path):
                return {'success': False, 'error': f'Selected upload file not found: {safe_name}'}
            candidate_paths.append(selected_path)

        fallback_paths = ["data_with_subcategories.xlsx", "data_cleaned_categorized.xlsx", "data_cleaned.xlsx"]
        candidate_paths.extend([p for p in fallback_paths if p not in candidate_paths])
        available_files = [f for f in candidate_paths if os.path.exists(f)]
        if not available_files:
            return {'success': False, 'error': 'Dataset not found'}
        
        def normalize_training_df(df: pd.DataFrame) -> pd.DataFrame:
            df = df.copy()
            df.columns = df.columns.str.strip()
            if 'Business' not in df.columns and 'Business_Name' in df.columns:
                df = df.rename(columns={'Business_Name': 'Business'})
            if 'Business Type > Subcategory' in df.columns:
                split_series = df['Business Type > Subcategory'].astype(str).str.split('>')
                if 'Business_Type' not in df.columns:
                    df['Business_Type'] = split_series.str[0].str.strip()
                if 'Business_Subcategory' not in df.columns:
                    df['Business_Subcategory'] = split_series.str[-1].str.strip()
            if "Business_Type" in df.columns:
                df["Business_Type"] = df["Business_Type"].astype(str).str.strip()
            if "Business_Subcategory" in df.columns:
                df["Business_Subcategory"] = df["Business_Subcategory"].astype(str).str.strip()
            return df

        dataset_options = []
        for file_name in available_files:
            try:
                candidate_df = normalize_training_df(pd.read_excel(file_name, engine='openpyxl'))
                schema_score = (
                    (3 if 'Business_Subcategory' in candidate_df.columns else 0) +
                    (2 if 'Business_Type' in candidate_df.columns else 0) +
                    (1 if 'Business Type > Subcategory' in candidate_df.columns else 0)
                )
                dataset_options.append((schema_score, file_name, candidate_df))
            except Exception:
                continue

        if not dataset_options:
            return {'success': False, 'error': 'Could not read any candidate dataset file'}

        dataset_options.sort(key=lambda x: x[0], reverse=True)
        _, dataset_file, data = dataset_options[0]

        required_columns = ['Barangay', 'Population', 'Business', 'New Capital investment', 'Main Office - Barangay']
        missing = [col for col in required_columns if col not in data.columns]
        if missing:
            return {'success': False, 'error': f'Missing required columns: {", ".join(missing)}'}
        
        # Use Main Office - Barangay as primary address source.
        main_office = data['Main Office - Barangay'].astype(str).str.strip()
        has_main_office = data['Main Office - Barangay'].notna() & (main_office != '')
        data.loc[has_main_office, 'Barangay'] = data.loc[has_main_office, 'Main Office - Barangay']
        
        # Create target variable (based on investment)
        median_investment = data["New Capital investment"].median()
        data["is_high_investment"] = (data["New Capital investment"] >= median_investment).astype(int)
        
        print(f"Target distribution: High={data['is_high_investment'].sum()}, Low={len(data)-data['is_high_investment'].sum()}")
        
        # Create barangay-level features (NO INVESTMENT LEAKAGE)
        barangay_features = data.groupby('Barangay').agg({
            'Population': 'first',
            'Business': 'count',
        }).reset_index()
        barangay_features.columns = ['Barangay', 'population', 'business_count']

        same_type_features = None
        same_subcategory_features = None
        if 'Business_Type' in data.columns:
            same_type_features = (
                data.groupby(['Barangay', 'Business_Type'])
                .size()
                .reset_index(name='business_count_same_type')
            )
        if 'Business_Subcategory' in data.columns:
            same_subcategory_features = (
                data.groupby(['Barangay', 'Business_Subcategory'])
                .size()
                .reset_index(name='business_count_same_subcategory')
            )
        
        # Merge features
        merge_columns = ['Business', 'Barangay', 'is_high_investment']
        if 'Business_Type' in data.columns:
            merge_columns.append('Business_Type')
        if 'Business_Subcategory' in data.columns:
            merge_columns.append('Business_Subcategory')

        business_features = pd.merge(
            data[merge_columns],
            barangay_features,
            on='Barangay',
            how='left'
        )
        if same_type_features is not None and 'Business_Type' in business_features.columns:
            business_features = pd.merge(
                business_features,
                same_type_features,
                on=['Barangay', 'Business_Type'],
                how='left'
            )
        if same_subcategory_features is not None and 'Business_Subcategory' in business_features.columns:
            business_features = pd.merge(
                business_features,
                same_subcategory_features,
                on=['Barangay', 'Business_Subcategory'],
                how='left'
            )
        
        # Remove any rows with missing values
        business_features = business_features.dropna()
        
        # Prepare features with optional business context.
        if 'Business_Subcategory' in business_features.columns:
            business_features['Business_Subcategory'] = business_features['Business_Subcategory'].fillna('Unspecified').astype(str).str.strip()
        if 'Business_Type' in business_features.columns:
            business_features['Business_Type'] = business_features['Business_Type'].fillna('Unknown').astype(str).str.strip()
        if 'business_count_same_type' not in business_features.columns:
            business_features['business_count_same_type'] = business_features['business_count']
        business_features['business_count_same_type'] = business_features['business_count_same_type'].fillna(
            business_features['business_count']
        )
        if 'business_count_same_subcategory' not in business_features.columns:
            business_features['business_count_same_subcategory'] = business_features['business_count_same_type']
        business_features['business_count_same_subcategory'] = business_features['business_count_same_subcategory'].fillna(
            business_features['business_count_same_type']
        )

        base_feature_columns = ['population', 'business_count', 'business_count_same_type', 'business_count_same_subcategory']
        X_base = business_features[base_feature_columns].copy()
        y = business_features['is_high_investment']
        
        print(f"Base feature matrix shape: {X_base.shape}")
        print(f"Class distribution:\n{y.value_counts()}")

        # -------- Training comparison mode --------
        def build_feature_matrix(feature_mode: str) -> pd.DataFrame:
            X_current = X_base.copy()
            include_cols = []
            if feature_mode == "numeric_plus_type" and 'Business_Type' in business_features.columns:
                include_cols = ['Business_Type']
            elif feature_mode == "numeric_plus_subcategory" and 'Business_Subcategory' in business_features.columns:
                include_cols = ['Business_Subcategory']
            elif feature_mode == "numeric_plus_type_and_subcategory":
                if 'Business_Type' in business_features.columns:
                    include_cols.append('Business_Type')
                if 'Business_Subcategory' in business_features.columns:
                    include_cols.append('Business_Subcategory')

            if include_cols:
                X_current = pd.get_dummies(
                    pd.concat([X_current, business_features[include_cols]], axis=1),
                    columns=include_cols,
                    dtype=int
                )
            return X_current

        feature_modes = ["numeric_only"]
        if 'Business_Type' in business_features.columns:
            feature_modes.append("numeric_plus_type")
        if 'Business_Subcategory' in business_features.columns:
            feature_modes.append("numeric_plus_subcategory")
        if {'Business_Type', 'Business_Subcategory'}.issubset(set(business_features.columns)):
            feature_modes.append("numeric_plus_type_and_subcategory")

        model_candidates = [
            ("rf_balanced_depth5", RandomForestClassifier(
                n_estimators=100, max_depth=5, random_state=42, class_weight='balanced')),
            ("rf_balanced_depth8", RandomForestClassifier(
                n_estimators=200, max_depth=8, min_samples_leaf=2, random_state=42, class_weight='balanced')),
            ("rf_balanced_subsample", RandomForestClassifier(
                n_estimators=300, max_depth=10, min_samples_leaf=2, random_state=42, class_weight='balanced_subsample'))
        ]

        comparison_results = []
        best_artifact = None

        for feature_mode in feature_modes:
            X_mode = build_feature_matrix(feature_mode)
            X_train, X_test, y_train, y_test = train_test_split(
                X_mode, y, test_size=0.2, random_state=42, stratify=y
            )

            for model_name, model in model_candidates:
                model.fit(X_train, y_train)
                y_pred = model.predict(X_test)
                accuracy = float(accuracy_score(y_test, y_pred))
                cv_mean = float(cross_val_score(model, X_mode, y, cv=5).mean())

                run = {
                    "model_name": model_name,
                    "feature_mode": feature_mode,
                    "accuracy": accuracy,
                    "cv_accuracy": cv_mean,
                    "feature_count": int(X_mode.shape[1]),
                    "model": model,
                    "feature_columns": list(X_mode.columns)
                }
                comparison_results.append(run)

                if (
                    best_artifact is None or
                    run["cv_accuracy"] > best_artifact["cv_accuracy"] or
                    (run["cv_accuracy"] == best_artifact["cv_accuracy"] and run["accuracy"] > best_artifact["accuracy"])
                ):
                    best_artifact = run

        model = best_artifact["model"]
        accuracy = best_artifact["accuracy"]
        cv_mean = best_artifact["cv_accuracy"]
        feature_columns = best_artifact["feature_columns"]

        print(f"Selected model: {best_artifact['model_name']} ({best_artifact['feature_mode']})")
        print(f"Model accuracy: {accuracy:.3f}")
        print(f"Cross-validation mean: {cv_mean:.3f}")

        # Save feature names
        model.feature_names_in_ = feature_columns

        # Save model
        joblib.dump(model, "business_feasibility_model_no_leakage.pkl")
        
        # Save training history
        history_entry = {
            'timestamp': datetime.now().isoformat(),
            'accuracy': float(round(accuracy, 3)),
            'cv_accuracy': float(round(cv_mean, 3)),
            'samples': len(X_train),
            'features': feature_columns,
            'dataset_rows': len(data),
            'selected_model': best_artifact["model_name"],
            'feature_mode': best_artifact["feature_mode"]
        }
        
        history = get_model_history()
        history.append(history_entry)
        
        # Keep only last 10 entries
        if len(history) > 10:
            history = history[-10:]
        
        with open('model_history.json', 'w') as f:
            json.dump(history, f, indent=2)
        
        return {
            'success': True,
            'accuracy': float(round(accuracy, 3)),
            'cv_accuracy': float(round(cv_mean, 3)),
            'samples': len(X_train),
            'message': (
                f'Model trained with {len(feature_columns)} features from {dataset_file}. '
                f"Selected {best_artifact['model_name']} ({best_artifact['feature_mode']}). "
                f'Accuracy: {accuracy:.1%}'
            )
        }
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {'success': False, 'error': str(e)}

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    """Admin login page"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            session['admin_username'] = username
            flash('Login successful!', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid username or password', 'danger')
    
    return render_template("admin_login.html")

@app.route('/admin/logout')
def admin_logout():
    """Admin logout"""
    session.pop('admin_logged_in', None)
    session.pop('admin_username', None)
    flash('You have been logged out', 'info')
    return redirect(url_for('admin_login'))

@app.route('/admin/dashboard')
def admin_dashboard():
    """Admin dashboard"""
    if not session.get('admin_logged_in'):
        flash('Please login first', 'warning')
        return redirect(url_for('admin_login'))
    
    dataset_info = get_dataset_info()
    model_info = model_loader.get_model_info()
    model_exists = os.path.exists('business_feasibility_model_no_leakage.pkl')
    upload_files = get_upload_excel_files()
    
    return render_template("admin_dashboard.html",
                         dataset_info=dataset_info,
                         model_info=model_info,
                         model_exists=model_exists,
                         upload_files=upload_files,
                         current_date=datetime.now().strftime("%B %d, %Y"))

@app.route('/admin/upload-dataset', methods=['POST'])
def upload_dataset():
    """Upload new dataset"""
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    if 'file' not in request.files:
        flash('No file selected', 'danger')
        return redirect(url_for('admin_dashboard'))
    
    file = request.files['file']
    
    if file.filename == '':
        flash('No file selected', 'danger')
        return redirect(url_for('admin_dashboard'))
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Replace the main dataset
        try:
            # Validate the file - try reading without specifying sheet name first
            data = pd.read_excel(filepath, engine='openpyxl')
            data.columns = data.columns.str.strip()

            # Normalize supported upload schemas:
            # - Old: Business
            # - New: Business_Name + optional Business_Type/Business_Subcategory
            if 'Business' not in data.columns and 'Business_Name' in data.columns:
                data = data.rename(columns={'Business_Name': 'Business'})

            # If combined type/subcategory exists, split into explicit columns.
            if 'Business Type > Subcategory' in data.columns:
                split_series = data['Business Type > Subcategory'].astype(str).str.split('>')
                if 'Business_Type' not in data.columns:
                    data['Business_Type'] = split_series.str[0].str.strip()
                if 'Business_Subcategory' not in data.columns:
                    data['Business_Subcategory'] = split_series.str[-1].str.strip()
            
            # Required columns from your cleaned dataset
            required_columns = ['Population', 'Business', 'New Capital investment', 'Main Office - Barangay']
            
            # Check if required columns exist
            missing_columns = [col for col in required_columns if col not in data.columns]
            
            if missing_columns:
                flash(f'Missing required columns: {", ".join(missing_columns)}', 'danger')
                os.remove(filepath)
                return redirect(url_for('admin_dashboard'))

            # Use Main Office - Barangay as the primary address field.
            if 'Barangay' not in data.columns:
                data['Barangay'] = data['Main Office - Barangay']
            else:
                main_office = data['Main Office - Barangay'].astype(str).str.strip()
                has_main_office = data['Main Office - Barangay'].notna() & (main_office != '')
                data.loc[has_main_office, 'Barangay'] = data.loc[has_main_office, 'Main Office - Barangay']
            
            # Save normalized dataset (preserves Business_Type/Business_Subcategory if provided)
            data.to_excel('data_cleaned.xlsx', index=False, engine='openpyxl')
            flash(f'Dataset uploaded successfully: {filename}', 'success')
            
        except Exception as e:
            flash(f'Error processing file: {str(e)}', 'danger')
            os.remove(filepath)
    else:
        flash('Invalid file type. Please upload Excel files only.', 'danger')
    
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/retrain-model')
def retrain_model():
    """Retrain the model with current dataset"""
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    selected_upload_file = request.args.get('upload_file', '').strip()
    result = train_model_with_dataset(selected_upload_file if selected_upload_file else None)
    
    if result['success']:
        # Reload the model
        model_loader.load_model()
        flash(f'✅ Model retrained successfully! Accuracy: {result["accuracy"]*100:.1f}% (CV: {result["cv_accuracy"]*100:.1f}%)', 'success')
    else:
        flash(f'❌ Error retraining model: {result.get("error", "Unknown error")}', 'danger')
    
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/reload-model-info')
def reload_model_info():
    """Reload model metadata from latest trained model/history."""
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    model_loader.load_model()
    flash('Model info refreshed with latest training metrics.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/view-data')
def view_data():
    """View the current dataset"""
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    try:
        if os.path.exists('data_cleaned.xlsx'):
            data = pd.read_excel('data_cleaned.xlsx', engine='openpyxl')
            total_rows = len(data)
            
            # Convert to HTML table (first 50 rows)
            data_html = data.head(50).to_html(classes='table table-striped', index=False, escape=False)
            
            return render_template("view_data.html",
                                 data_html=data_html,
                                 total_rows=total_rows,
                                 filename='data_cleaned.xlsx')
        else:
            flash('No dataset found', 'warning')
            return redirect(url_for('admin_dashboard'))
    except Exception as e:
        flash(f'Error reading dataset: {str(e)}', 'danger')
        return redirect(url_for('admin_dashboard'))

@app.route('/admin/model-history')
def model_history():
    """View model training history"""
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin_login'))
    
    history = get_model_history()
    return render_template("model_history.html", history=history)

# ==================== MAIN APPLICATION ROUTES ====================

@app.route('/')
def index():
    """Landing page with input form"""
    available_subcategories = get_available_subcategories_by_type()
    return render_template("input_form.html",
                         business_types=BusinessTypeConfig.TYPES,
                         business_subcategories=available_subcategories)

@app.route('/analyze', methods=['POST'])
def analyze():
    """Main analysis workflow"""
    
    # Get user inputs
    business_type = request.form.get('business_type', 'retail')
    business_subcategory = request.form.get('business_subcategory', '')
    available_subcategories = get_available_subcategories_by_type()
    valid_subcategories = available_subcategories.get(business_type, BusinessTypeConfig.get_subcategories(business_type))
    if business_subcategory not in valid_subcategories and valid_subcategories:
        business_subcategory = valid_subcategories[0]
    capital = float(request.form.get('capital', 500000))
    preferred_location = request.form.get('preferred_location', '')
    
    # Store in session
    session['business_type'] = business_type
    session['business_subcategory'] = business_subcategory
    session['capital'] = capital
    session['preferred_location'] = preferred_location
    
    # STEP 1: DATA COLLECTION
    barangays = DataCollectionSimulator.collect_barangay_data()
    same_type_counts = DataCollectionSimulator.collect_type_business_counts(business_type, business_subcategory)
    
    # STEP 2: MODEL TRAINING (Now uses loaded model info)
    model_info = PredictiveModel.train_model(barangays)
    
    # STEP 3: GEOSPATIAL ANALYSIS
    geo_analysis = GeospatialAnalyzer.analyze_proximity(barangays, preferred_location)
    
    # STEP 4: PREDICTIVE MODELING
    analysis_results = []
    for barangay in barangays:
        subcategory_count = int(same_type_counts.get(barangay.name.strip().upper(), 0))
        feasibility, score, breakdown = PredictiveModel.predict_feasibility(
            barangay, business_type, capital, business_subcategory, subcategory_count
        )
        
        result = {
            "barangay": barangay.name,
            "lat": barangay.lat,
            "lon": barangay.lon,
            "population": barangay.population,
            "business_count": subcategory_count,
            "feasibility": feasibility,
            "score": score,
            "breakdown": breakdown,
            "catchment_area": geo_analysis[barangay.name]["catchment_area"],
            "is_preferred": geo_analysis[barangay.name]["is_preferred"]
        }
        analysis_results.append(result)
    
    # STEP 5: REPORT GENERATION
    report = ReportGenerator.generate_report(analysis_results, business_type, capital, model_info, business_subcategory)
    
    return render_template("report.html", report=report)

@app.route('/api/analyze', methods=['POST'])
def api_analyze():
    """API endpoint for programmatic access"""
    data = request.get_json()
    
    business_type = data.get('business_type', 'retail')
    business_subcategory = data.get('business_subcategory', '')
    available_subcategories = get_available_subcategories_by_type()
    valid_subcategories = available_subcategories.get(business_type, BusinessTypeConfig.get_subcategories(business_type))
    if business_subcategory not in valid_subcategories and valid_subcategories:
        business_subcategory = valid_subcategories[0]
    capital = float(data.get('capital', 500000))
    preferred_location = data.get('preferred_location', '')
    
    barangays = DataCollectionSimulator.collect_barangay_data()
    same_type_counts = DataCollectionSimulator.collect_type_business_counts(business_type, business_subcategory)
    model_info = PredictiveModel.train_model(barangays)
    geo_analysis = GeospatialAnalyzer.analyze_proximity(barangays, preferred_location)
    
    analysis_results = []
    for barangay in barangays:
        subcategory_count = int(same_type_counts.get(barangay.name.strip().upper(), 0))
        feasibility, score, breakdown = PredictiveModel.predict_feasibility(
            barangay, business_type, capital, business_subcategory, subcategory_count
        )
        
        analysis_results.append({
            "barangay": barangay.name,
            "lat": barangay.lat,
            "lon": barangay.lon,
            "population": barangay.population,
            "business_count": subcategory_count,
            "feasibility": feasibility,
            "score": score,
            "breakdown": breakdown
        })
    
    report = ReportGenerator.generate_report(analysis_results, business_type, capital, model_info, business_subcategory)
    
    return jsonify(report)

@app.route('/model-info')
def model_info_route():
    """Display detailed model information"""
    info = model_loader.get_model_info()
    return jsonify(info)

if __name__ == '__main__':
    # Custom Jinja2 filter for number formatting
    @app.template_filter('format_number')
    def format_number_filter(value):
        try:
            return f"{int(value):,}"
        except (ValueError, TypeError):
            return value
    
    print("\n" + "="*60)
    print("Business Feasibility Analysis System")   
    print("="*60)
    # Fixed line - check if model exists rather than its truth value
    model_status = 'Loaded' if model_loader.model is not None else 'Simulated'
    print(f"Model Status: {model_status}")
    print(f"Admin Login: {ADMIN_USERNAME} / {ADMIN_PASSWORD}")
    print("="*60 + "\n")
    
    port = int(os.environ.get("PORT", 5001))
    app.run(debug=True, host='0.0.0.0', port=port)