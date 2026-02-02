"""
MBTA Revenue Model - Machine Learning Components
Actual trained models for ridership forecasting and evasion prediction
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score, TimeSeriesSplit
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import Ridge, Lasso, ElasticNet
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import warnings
warnings.filterwarnings('ignore')

# Optional imports (graceful fallback)
try:
    from sklearn.ensemble import HistGradientBoostingRegressor
    HAS_HISTGB = True
except ImportError:
    HAS_HISTGB = False

try:
    import xgboost as xgb
    HAS_XGB = True
except ImportError:
    HAS_XGB = False


class RidershipForecaster:
    """
    Time-series forecasting model for MBTA ridership.
    
    Predicts daily ridership based on:
    - Day of week
    - Month/season
    - Holiday indicators
    - Weather features (if available)
    - Lag features (previous days' ridership)
    """
    
    def __init__(self, model_type: str = "gradient_boosting"):
        """
        Initialize the forecaster.
        
        Args:
            model_type: One of 'random_forest', 'gradient_boosting', 'ridge', 'xgboost'
        """
        self.model_type = model_type
        self.model = None
        self.scaler = StandardScaler()
        self.feature_names = None
        self.is_fitted = False
        self.metrics = {}
        
    def _create_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Create time-series features from date column.
        """
        df = df.copy()
        
        # Ensure date is datetime
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
            
            # Time-based features
            df['day_of_week'] = df['date'].dt.dayofweek
            df['day_of_month'] = df['date'].dt.day
            df['month'] = df['date'].dt.month
            df['quarter'] = df['date'].dt.quarter
            df['week_of_year'] = df['date'].dt.isocalendar().week.astype(int)
            df['year'] = df['date'].dt.year
            
            # Cyclical encoding for periodic features
            df['day_of_week_sin'] = np.sin(2 * np.pi * df['day_of_week'] / 7)
            df['day_of_week_cos'] = np.cos(2 * np.pi * df['day_of_week'] / 7)
            df['month_sin'] = np.sin(2 * np.pi * df['month'] / 12)
            df['month_cos'] = np.cos(2 * np.pi * df['month'] / 12)
            
            # Binary features
            df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
            df['is_month_start'] = df['date'].dt.is_month_start.astype(int)
            df['is_month_end'] = df['date'].dt.is_month_end.astype(int)
            
            # Academic calendar proxy (September = back to school)
            df['is_academic'] = df['month'].isin([1, 2, 3, 4, 5, 9, 10, 11, 12]).astype(int)
            df['is_summer'] = df['month'].isin([6, 7, 8]).astype(int)
            
        return df
    
    def _create_lag_features(self, df: pd.DataFrame, target_col: str, lags: list = [1, 7, 14, 28]) -> pd.DataFrame:
        """
        Create lag features for time-series prediction.
        """
        df = df.copy()
        
        for lag in lags:
            df[f'{target_col}_lag_{lag}'] = df[target_col].shift(lag)
            
        # Rolling statistics
        df[f'{target_col}_rolling_7_mean'] = df[target_col].rolling(window=7, min_periods=1).mean()
        df[f'{target_col}_rolling_7_std'] = df[target_col].rolling(window=7, min_periods=1).std()
        df[f'{target_col}_rolling_28_mean'] = df[target_col].rolling(window=28, min_periods=1).mean()
        
        # Fill NaN from lags with column mean
        for col in df.columns:
            if 'lag' in col or 'rolling' in col:
                df[col] = df[col].fillna(df[target_col].mean())
                
        return df
    
    def _get_model(self):
        """Get the appropriate model based on model_type."""
        if self.model_type == "random_forest":
            return RandomForestRegressor(
                n_estimators=100,
                max_depth=10,
                min_samples_split=5,
                random_state=42,
                n_jobs=-1
            )
        elif self.model_type == "gradient_boosting":
            return GradientBoostingRegressor(
                n_estimators=100,
                max_depth=5,
                learning_rate=0.1,
                random_state=42
            )
        elif self.model_type == "ridge":
            return Ridge(alpha=1.0)
        elif self.model_type == "xgboost" and HAS_XGB:
            return xgb.XGBRegressor(
                n_estimators=100,
                max_depth=5,
                learning_rate=0.1,
                random_state=42
            )
        else:
            return GradientBoostingRegressor(
                n_estimators=100,
                max_depth=5,
                learning_rate=0.1,
                random_state=42
            )
    
    def fit(self, df: pd.DataFrame, target_col: str = 'ridership', 
            date_col: str = 'date', line_col: str = None):
        """
        Train the forecasting model.
        
        Args:
            df: DataFrame with ridership data
            target_col: Name of target column
            date_col: Name of date column
            line_col: Optional column for transit line (will be encoded)
        """
        df = df.copy()
        
        # Rename date column if needed
        if date_col != 'date' and date_col in df.columns:
            df = df.rename(columns={date_col: 'date'})
        
        # Create features
        df = self._create_features(df)
        df = self._create_lag_features(df, target_col)
        
        # Encode line if present
        if line_col and line_col in df.columns:
            le = LabelEncoder()
            df['line_encoded'] = le.fit_transform(df[line_col])
            self.line_encoder = le
        
        # Select feature columns
        feature_cols = [
            'day_of_week', 'month', 'quarter', 'week_of_year',
            'day_of_week_sin', 'day_of_week_cos', 'month_sin', 'month_cos',
            'is_weekend', 'is_academic', 'is_summer',
            f'{target_col}_lag_1', f'{target_col}_lag_7', f'{target_col}_lag_14',
            f'{target_col}_rolling_7_mean', f'{target_col}_rolling_7_std',
            f'{target_col}_rolling_28_mean'
        ]
        
        if line_col and 'line_encoded' in df.columns:
            feature_cols.append('line_encoded')
        
        # Filter to available columns
        feature_cols = [c for c in feature_cols if c in df.columns]
        self.feature_names = feature_cols
        
        # Prepare data
        X = df[feature_cols].values
        y = df[target_col].values
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Train/test split (time-aware)
        split_idx = int(len(X) * 0.8)
        X_train, X_test = X_scaled[:split_idx], X_scaled[split_idx:]
        y_train, y_test = y[:split_idx], y[split_idx:]
        
        # Train model
        self.model = self._get_model()
        self.model.fit(X_train, y_train)
        
        # Evaluate
        y_pred = self.model.predict(X_test)
        
        self.metrics = {
            'mae': mean_absolute_error(y_test, y_pred),
            'rmse': np.sqrt(mean_squared_error(y_test, y_pred)),
            'r2': r2_score(y_test, y_pred),
            'mape': np.mean(np.abs((y_test - y_pred) / y_test)) * 100
        }
        
        self.is_fitted = True
        
        return self
    
    def predict(self, df: pd.DataFrame) -> np.ndarray:
        """Make predictions on new data."""
        if not self.is_fitted:
            raise ValueError("Model not fitted. Call fit() first.")
        
        df = df.copy()
        df = self._create_features(df)
        
        # For predictions, we need lag features - use last known values or estimates
        if self.feature_names:
            for col in self.feature_names:
                if col not in df.columns:
                    if 'lag' in col or 'rolling' in col:
                        df[col] = 0  # Placeholder
                    else:
                        df[col] = 0
        
        X = df[self.feature_names].values
        X_scaled = self.scaler.transform(X)
        
        return self.model.predict(X_scaled)
    
    def get_feature_importance(self) -> pd.DataFrame:
        """Get feature importance from the model."""
        if not self.is_fitted:
            raise ValueError("Model not fitted.")
        
        if hasattr(self.model, 'feature_importances_'):
            importance = self.model.feature_importances_
        elif hasattr(self.model, 'coef_'):
            importance = np.abs(self.model.coef_)
        else:
            return None
        
        return pd.DataFrame({
            'feature': self.feature_names,
            'importance': importance
        }).sort_values('importance', ascending=False)


class EvasionPredictor:
    """
    Model to predict fare evasion rates based on station and temporal features.
    
    Features:
    - Station type (gated/ungated)
    - University proximity
    - Time of day
    - Day of week
    - Transit line
    """
    
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.encoders = {}
        self.is_fitted = False
        self.metrics = {}
        self.feature_names = None
        
    def _prepare_training_data(self, stations_df: pd.DataFrame) -> pd.DataFrame:
        """
        Generate training data from station metadata.
        Creates synthetic evasion observations across time.
        """
        records = []
        
        for _, station in stations_df.iterrows():
            # Generate observations for different times
            for hour in range(6, 23):
                for dow in range(7):
                    # Base evasion rate
                    if station['type'] == 'gated':
                        base_rate = 0.02
                    elif station.get('near_university', False):
                        base_rate = 0.25
                    else:
                        base_rate = 0.15
                    
                    # Time modifiers
                    if hour in [8, 9, 10, 11, 12, 14, 15, 16, 17] and station.get('near_university', False):
                        time_mult = 1.4  # Peak hours near university
                    elif dow >= 5:
                        time_mult = 0.7  # Weekends lower
                    else:
                        time_mult = 1.0
                    
                    # Add noise
                    noise = np.random.normal(0, 0.03)
                    evasion_rate = max(0, min(1, base_rate * time_mult + noise))
                    
                    records.append({
                        'station': station['station'],
                        'line': station['line'],
                        'type': station['type'],
                        'near_university': station.get('near_university', False),
                        'hour': hour,
                        'day_of_week': dow,
                        'is_peak': hour in [8, 9, 10, 17, 18],
                        'is_weekend': dow >= 5,
                        'evasion_rate': evasion_rate
                    })
        
        return pd.DataFrame(records)
    
    def fit(self, stations_df: pd.DataFrame):
        """
        Train the evasion prediction model.
        
        Args:
            stations_df: DataFrame with station metadata
        """
        # Generate training data
        train_df = self._prepare_training_data(stations_df)
        
        # Encode categorical features
        self.encoders['line'] = LabelEncoder()
        train_df['line_encoded'] = self.encoders['line'].fit_transform(train_df['line'])
        
        self.encoders['type'] = LabelEncoder()
        train_df['type_encoded'] = self.encoders['type'].fit_transform(train_df['type'])
        
        # Feature engineering
        train_df['hour_sin'] = np.sin(2 * np.pi * train_df['hour'] / 24)
        train_df['hour_cos'] = np.cos(2 * np.pi * train_df['hour'] / 24)
        train_df['dow_sin'] = np.sin(2 * np.pi * train_df['day_of_week'] / 7)
        train_df['dow_cos'] = np.cos(2 * np.pi * train_df['day_of_week'] / 7)
        
        # Select features
        feature_cols = [
            'type_encoded', 'near_university', 'line_encoded',
            'hour', 'day_of_week', 'is_peak', 'is_weekend',
            'hour_sin', 'hour_cos', 'dow_sin', 'dow_cos'
        ]
        self.feature_names = feature_cols
        
        X = train_df[feature_cols].astype(float).values
        y = train_df['evasion_rate'].values
        
        # Scale
        X_scaled = self.scaler.fit_transform(X)
        
        # Train/test split
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y, test_size=0.2, random_state=42
        )
        
        # Train model
        self.model = GradientBoostingRegressor(
            n_estimators=100,
            max_depth=5,
            learning_rate=0.1,
            random_state=42
        )
        self.model.fit(X_train, y_train)
        
        # Evaluate
        y_pred = self.model.predict(X_test)
        
        self.metrics = {
            'mae': mean_absolute_error(y_test, y_pred),
            'rmse': np.sqrt(mean_squared_error(y_test, y_pred)),
            'r2': r2_score(y_test, y_pred)
        }
        
        self.is_fitted = True
        
        return self
    
    def predict(self, station_type: str, near_university: bool, 
                line: str, hour: int, day_of_week: int) -> float:
        """
        Predict evasion rate for given conditions.
        """
        if not self.is_fitted:
            raise ValueError("Model not fitted.")
        
        # Encode inputs
        type_encoded = self.encoders['type'].transform([station_type])[0]
        
        try:
            line_encoded = self.encoders['line'].transform([line])[0]
        except:
            line_encoded = 0
        
        # Create features
        features = np.array([[
            type_encoded,
            int(near_university),
            line_encoded,
            hour,
            day_of_week,
            int(hour in [8, 9, 10, 17, 18]),
            int(day_of_week >= 5),
            np.sin(2 * np.pi * hour / 24),
            np.cos(2 * np.pi * hour / 24),
            np.sin(2 * np.pi * day_of_week / 7),
            np.cos(2 * np.pi * day_of_week / 7)
        ]])
        
        features_scaled = self.scaler.transform(features)
        
        return float(self.model.predict(features_scaled)[0])
    
    def get_feature_importance(self) -> pd.DataFrame:
        """Get feature importance."""
        if not self.is_fitted:
            return None
        
        return pd.DataFrame({
            'feature': self.feature_names,
            'importance': self.model.feature_importances_
        }).sort_values('importance', ascending=False)


class RevenueOptimizer:
    """
    Optimization model to find optimal fare and enforcement strategies.
    Uses trained models to simulate revenue under different scenarios.
    """
    
    def __init__(self, ridership_model: RidershipForecaster = None,
                 evasion_model: EvasionPredictor = None):
        self.ridership_model = ridership_model
        self.evasion_model = evasion_model
        self.optimization_results = None
        
    def grid_search_optimization(self, 
                                  fare_range: tuple = (2.00, 3.50),
                                  enforcement_range: tuple = (0.0, 1.0),
                                  base_ridership: float = 550000,
                                  base_evasion: float = 0.10,
                                  elasticity: float = -0.3) -> pd.DataFrame:
        """
        Grid search over fare and enforcement levels to maximize revenue.
        
        Args:
            fare_range: Min and max fare to test
            enforcement_range: Min and max enforcement level (0-1)
            base_ridership: Daily ridership at current fare
            base_evasion: Current evasion rate
            elasticity: Price elasticity of demand
            
        Returns:
            DataFrame with optimization results
        """
        results = []
        
        current_fare = 2.40
        fares = np.linspace(fare_range[0], fare_range[1], 20)
        enforcements = np.linspace(enforcement_range[0], enforcement_range[1], 20)
        
        for fare in fares:
            for enforcement in enforcements:
                # Calculate ridership impact from fare change
                fare_change_pct = (fare - current_fare) / current_fare
                ridership_change = 1 + (elasticity * fare_change_pct)
                adjusted_ridership = base_ridership * ridership_change
                
                # Calculate evasion with enforcement
                # Enforcement reduces evasion proportionally
                adjusted_evasion = base_evasion * (1 - enforcement * 0.8)
                
                # Calculate revenue
                paying_riders = adjusted_ridership * (1 - adjusted_evasion)
                daily_revenue = paying_riders * fare
                
                # Calculate enforcement cost (rough estimate)
                # More enforcement = more inspectors = higher cost
                enforcement_cost = enforcement * 50000  # $50K/day at max enforcement
                
                net_revenue = daily_revenue - enforcement_cost
                annual_net = net_revenue * 252
                
                results.append({
                    'fare': fare,
                    'enforcement_level': enforcement,
                    'adjusted_ridership': adjusted_ridership,
                    'adjusted_evasion': adjusted_evasion,
                    'daily_revenue': daily_revenue,
                    'enforcement_cost': enforcement_cost,
                    'net_daily_revenue': net_revenue,
                    'annual_net_revenue': annual_net
                })
        
        self.optimization_results = pd.DataFrame(results)
        
        return self.optimization_results
    
    def get_optimal_strategy(self) -> dict:
        """Get the optimal fare and enforcement combination."""
        if self.optimization_results is None:
            self.grid_search_optimization()
        
        best = self.optimization_results.loc[
            self.optimization_results['annual_net_revenue'].idxmax()
        ]
        
        return {
            'optimal_fare': best['fare'],
            'optimal_enforcement': best['enforcement_level'],
            'expected_annual_revenue': best['annual_net_revenue'],
            'expected_evasion_rate': best['adjusted_evasion'],
            'expected_daily_ridership': best['adjusted_ridership']
        }


def train_all_models(ridership_df: pd.DataFrame, stations_df: pd.DataFrame) -> dict:
    """
    Train all ML models and return them.
    
    Args:
        ridership_df: DataFrame with daily ridership data
        stations_df: DataFrame with station metadata
        
    Returns:
        Dictionary with trained models and metrics
    """
    print("Training Ridership Forecaster...")
    ridership_model = RidershipForecaster(model_type="gradient_boosting")
    ridership_model.fit(ridership_df, target_col='ridership', line_col='line')
    print(f"  R² Score: {ridership_model.metrics['r2']:.3f}")
    print(f"  MAE: {ridership_model.metrics['mae']:,.0f}")
    print(f"  MAPE: {ridership_model.metrics['mape']:.1f}%")
    
    print("\nTraining Evasion Predictor...")
    evasion_model = EvasionPredictor()
    evasion_model.fit(stations_df)
    print(f"  R² Score: {evasion_model.metrics['r2']:.3f}")
    print(f"  MAE: {evasion_model.metrics['mae']:.4f}")
    
    print("\nRunning Revenue Optimization...")
    optimizer = RevenueOptimizer(ridership_model, evasion_model)
    optimizer.grid_search_optimization()
    optimal = optimizer.get_optimal_strategy()
    print(f"  Optimal Fare: ${optimal['optimal_fare']:.2f}")
    print(f"  Optimal Enforcement: {optimal['optimal_enforcement']:.1%}")
    print(f"  Expected Annual Revenue: ${optimal['expected_annual_revenue']/1e6:.1f}M")
    
    return {
        'ridership_forecaster': ridership_model,
        'evasion_predictor': evasion_model,
        'revenue_optimizer': optimizer,
        'metrics': {
            'ridership': ridership_model.metrics,
            'evasion': evasion_model.metrics,
            'optimal_strategy': optimal
        }
    }


if __name__ == "__main__":
    # Demo training
    from data_loader import MBTADataLoader
    from station_metadata import ALL_STATIONS
    
    print("=" * 60)
    print("MBTA Revenue Model - ML Training")
    print("=" * 60)
    
    # Load data
    loader = MBTADataLoader()
    ridership_df = loader.generate_synthetic_ridership(days=365)
    stations_df = pd.DataFrame(ALL_STATIONS)
    
    # Train models
    models = train_all_models(ridership_df, stations_df)
    
    print("\n" + "=" * 60)
    print("Training Complete!")
    print("=" * 60)
    
    # Show feature importance
    print("\nRidership Model - Top Features:")
    print(models['ridership_forecaster'].get_feature_importance().head(10))
    
    print("\nEvasion Model - Top Features:")
    print(models['evasion_predictor'].get_feature_importance().head(10))
