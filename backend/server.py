from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException, Body, Depends
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Dict, Any, Optional
import uuid
from datetime import datetime, timezone, timedelta
import pandas as pd
import numpy as np
import io
import base64
import json
from cryptography.fernet import Fernet
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.svm import SVR
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.impute import SimpleImputer, KNNImputer
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split, GridSearchCV, cross_val_score
import pickle
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
from scipy import stats
import jwt
from passlib.context import CryptContext

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'your-secret-key-change-in-production')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Create uploads directory
UPLOADS_DIR = ROOT_DIR / "uploads"
MODELS_DIR = ROOT_DIR / "models"
UPLOADS_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)

# Encryption key management
ENCRYPTION_KEY = Fernet.generate_key()
cipher_suite = Fernet(ENCRYPTION_KEY)

# Auth Models
class UserRegister(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    name: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Token(BaseModel):
    access_token: str
    token_type: str
    user: User

# Define Models
class DatasetInfo(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    filename: str
    uploaded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    rows: int
    columns: int
    column_names: List[str]
    numeric_columns: List[str]
    
class AnalysisRequest(BaseModel):
    dataset_id: str
    columns: Optional[List[str]] = None
    
class PreprocessRequest(BaseModel):
    dataset_id: str
    remove_missing: bool = False
    missing_method: Optional[str] = None
    remove_outliers: bool = False
    scale_features: bool = False
    
class ModelTrainRequest(BaseModel):
    dataset_id: str
    feature_columns: List[str]
    target_column: str
    model_type: str
    test_size: float = 0.2
    perform_cv: bool = False
    tune_hyperparameters: bool = False

class PredictionRequest(BaseModel):
    model_id: str
    features: Dict[str, float]

# Helper functions for auth
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")
        return {"user_id": user_id}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

# Helper functions
def encrypt_data(data: str) -> bytes:
    return cipher_suite.encrypt(data.encode())

def decrypt_data(encrypted_data: bytes) -> str:
    return cipher_suite.decrypt(encrypted_data).decode()

def fig_to_base64(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format='png', bbox_inches='tight', dpi=100)
    buf.seek(0)
    img_str = base64.b64encode(buf.read()).decode('utf-8')
    plt.close(fig)
    return img_str

def plotly_to_json(fig):
    return json.loads(fig.to_json())

# Auth Routes
@api_router.post("/auth/register", response_model=Token)
async def register(user_data: UserRegister):
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create new user
    user = User(
        email=user_data.email,
        name=user_data.name
    )
    
    user_doc = user.model_dump()
    user_doc['password'] = hash_password(user_data.password)
    user_doc['created_at'] = user_doc['created_at'].isoformat()
    
    await db.users.insert_one(user_doc)
    
    # Create access token
    access_token = create_access_token(data={"sub": user.id})
    
    return Token(access_token=access_token, token_type="bearer", user=user)

@api_router.post("/auth/login", response_model=Token)
async def login(user_data: UserLogin):
    # Find user
    user_doc = await db.users.find_one({"email": user_data.email})
    if not user_doc or not verify_password(user_data.password, user_doc['password']):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Create user object
    user = User(
        id=user_doc['id'],
        email=user_doc['email'],
        name=user_doc['name'],
        created_at=datetime.fromisoformat(user_doc['created_at']) if isinstance(user_doc['created_at'], str) else user_doc['created_at']
    )
    
    # Create access token
    access_token = create_access_token(data={"sub": user.id})
    
    return Token(access_token=access_token, token_type="bearer", user=user)

@api_router.get("/auth/me", response_model=User)
async def get_me(current_user: dict = Depends(get_current_user)):
    user_doc = await db.users.find_one({"id": current_user['user_id']})
    if not user_doc:
        raise HTTPException(status_code=404, detail="User not found")
    
    return User(
        id=user_doc['id'],
        email=user_doc['email'],
        name=user_doc['name'],
        created_at=datetime.fromisoformat(user_doc['created_at']) if isinstance(user_doc['created_at'], str) else user_doc['created_at']
    )

# Routes
@api_router.get("/")
async def root():
    return {"message": "AI Data Science Assistant API"}

@api_router.post("/upload", response_model=DatasetInfo)
async def upload_dataset(file: UploadFile = File(...), current_user: dict = Depends(get_current_user)):
    try:
        # Read file content
        content = await file.read()
        
        # Encrypt the data
        encrypted_data = encrypt_data(content.decode(errors='ignore'))
        
        # Save encrypted file
        dataset_id = str(uuid.uuid4())
        encrypted_path = UPLOADS_DIR / f"{dataset_id}_encrypted.dat"
        with open(encrypted_path, 'wb') as f:
            f.write(encrypted_data)
        
        # Decrypt and analyze
        decrypted_data = decrypt_data(encrypted_data)
        df = pd.read_csv(io.StringIO(decrypted_data), low_memory=False)
        
        # Save original CSV
        csv_path = UPLOADS_DIR / f"{dataset_id}.csv"
        df.to_csv(csv_path, index=False)
        
        # Get dataset info
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        
        dataset_info = DatasetInfo(
            id=dataset_id,
            user_id=current_user['user_id'],
            filename=file.filename,
            rows=len(df),
            columns=len(df.columns),
            column_names=df.columns.tolist(),
            numeric_columns=numeric_cols
        )
        
        # Store in MongoDB
        doc = dataset_info.model_dump()
        doc['uploaded_at'] = doc['uploaded_at'].isoformat()
        await db.datasets.insert_one(doc)
        
        return dataset_info
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error uploading file: {str(e)}")

@api_router.get("/datasets")
async def list_datasets(current_user: dict = Depends(get_current_user)):
    datasets = await db.datasets.find({"user_id": current_user['user_id']}, {"_id": 0}).to_list(1000)
    for dataset in datasets:
        if isinstance(dataset['uploaded_at'], str):
            dataset['uploaded_at'] = datetime.fromisoformat(dataset['uploaded_at'])
    return datasets

@api_router.get("/dataset/{dataset_id}/preview")
async def get_dataset_preview(dataset_id: str, rows: int = 10, current_user: dict = Depends(get_current_user)):
    try:
        # Verify ownership
        dataset = await db.datasets.find_one({"id": dataset_id, "user_id": current_user['user_id']})
        if not dataset:
            raise HTTPException(status_code=404, detail="Dataset not found")
        
        csv_path = UPLOADS_DIR / f"{dataset_id}.csv"
        if not csv_path.exists():
            raise HTTPException(status_code=404, detail="Dataset file not found")
        
        df = pd.read_csv(csv_path)
        return {
            "head": df.head(rows).to_dict(orient='records'),
            "columns": df.columns.tolist(),
            "dtypes": df.dtypes.astype(str).to_dict(),
            "shape": df.shape,
            "missing_values": df.isnull().sum().to_dict()
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.post("/dataset/{dataset_id}/preprocess")
async def preprocess_dataset(dataset_id: str, request: PreprocessRequest, current_user: dict = Depends(get_current_user)):
    try:
        # Verify ownership
        dataset = await db.datasets.find_one({"id": dataset_id, "user_id": current_user['user_id']})
        if not dataset:
            raise HTTPException(status_code=404, detail="Dataset not found")
        
        csv_path = UPLOADS_DIR / f"{dataset_id}.csv"
        if not csv_path.exists():
            raise HTTPException(status_code=404, detail="Dataset file not found")
        
        df = pd.read_csv(csv_path)
        original_shape = df.shape
        
        # Handle missing values
        if request.remove_missing and request.missing_method:
            numeric_df = df.select_dtypes(include=[np.number])
            if not numeric_df.empty:
                if request.missing_method == "Mean":
                    imputer = SimpleImputer(strategy='mean')
                elif request.missing_method == "Median":
                    imputer = SimpleImputer(strategy='median')
                elif request.missing_method == "Mode":
                    imputer = SimpleImputer(strategy='most_frequent')
                elif request.missing_method == "KNN":
                    imputer = KNNImputer(n_neighbors=5)
                else:
                    imputer = SimpleImputer(strategy='mean')
                
                df[numeric_df.columns] = imputer.fit_transform(numeric_df)
        
        # Remove outliers
        if request.remove_outliers:
            for col in df.select_dtypes(include=[np.number]).columns:
                Q1 = df[col].quantile(0.25)
                Q3 = df[col].quantile(0.75)
                IQR = Q3 - Q1
                lower_bound = Q1 - 1.5 * IQR
                upper_bound = Q3 + 1.5 * IQR
                df = df[(df[col] >= lower_bound) & (df[col] <= upper_bound)]
        
        # Feature scaling
        if request.scale_features:
            scaler = StandardScaler()
            numeric_df = df.select_dtypes(include=[np.number])
            if not numeric_df.empty:
                df[numeric_df.columns] = scaler.fit_transform(numeric_df)
        
        # Save processed data
        processed_path = UPLOADS_DIR / f"{dataset_id}_processed.csv"
        df.to_csv(processed_path, index=False)
        
        return {
            "success": True,
            "original_shape": original_shape,
            "new_shape": df.shape,
            "missing_values": df.isnull().sum().to_dict()
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.get("/dataset/{dataset_id}/analyze")
async def analyze_dataset(dataset_id: str, current_user: dict = Depends(get_current_user)):
    try:
        # Verify ownership
        dataset = await db.datasets.find_one({"id": dataset_id, "user_id": current_user['user_id']})
        if not dataset:
            raise HTTPException(status_code=404, detail="Dataset not found")
        
        csv_path = UPLOADS_DIR / f"{dataset_id}.csv"
        if not csv_path.exists():
            raise HTTPException(status_code=404, detail="Dataset file not found")
        
        df = pd.read_csv(csv_path)
        
        # Basic statistics
        numeric_df = df.select_dtypes(include=[np.number])
        stats_dict = numeric_df.describe().to_dict() if not numeric_df.empty else {}
        
        return {
            "statistics": stats_dict,
            "missing_values": df.isnull().sum().to_dict(),
            "data_types": df.dtypes.astype(str).to_dict()
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.get("/dataset/{dataset_id}/variable/{column}")
async def analyze_variable(dataset_id: str, column: str, current_user: dict = Depends(get_current_user)):
    try:
        # Verify ownership
        dataset = await db.datasets.find_one({"id": dataset_id, "user_id": current_user['user_id']})
        if not dataset:
            raise HTTPException(status_code=404, detail="Dataset not found")
        
        csv_path = UPLOADS_DIR / f"{dataset_id}.csv"
        if not csv_path.exists():
            raise HTTPException(status_code=404, detail="Dataset file not found")
        
        df = pd.read_csv(csv_path)
        
        if column not in df.columns:
            raise HTTPException(status_code=400, detail=f"Column {column} not found")
        
        # Check if column is numeric
        if not pd.api.types.is_numeric_dtype(df[column]):
            return {
                "error": "Column is not numeric",
                "summary": {},
                "median": 0,
                "std_dev": 0,
                "skewness": 0,
                "kurtosis": 0,
                "missing_values": int(df[column].isnull().sum()),
                "outlier_count": 0,
                "correlations": {}
            }
        
        # Summary statistics
        summary = df[column].describe().to_dict()
        
        # Additional statistics
        median = float(df[column].median())
        std_dev = float(df[column].std())
        skewness = float(df[column].skew())
        kurtosis = float(df[column].kurtosis())
        missing = int(df[column].isnull().sum())
        
        # Outlier detection
        Q1 = df[column].quantile(0.25)
        Q3 = df[column].quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        outlier_count = int(((df[column] < lower_bound) | (df[column] > upper_bound)).sum())
        
        # Correlation with other numeric features
        numeric_df = df.select_dtypes(include=['number'])
        correlations = {}
        if column in numeric_df.columns:
            correlations = numeric_df.corr()[column].sort_values(ascending=False).to_dict()
        
        return {
            "summary": summary,
            "median": median,
            "std_dev": std_dev,
            "skewness": skewness,
            "kurtosis": kurtosis,
            "missing_values": missing,
            "outlier_count": outlier_count,
            "correlations": correlations
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.post("/train")
async def train_model(request: ModelTrainRequest, current_user: dict = Depends(get_current_user)):
    try:
        # Verify ownership
        dataset = await db.datasets.find_one({"id": request.dataset_id, "user_id": current_user['user_id']})
        if not dataset:
            raise HTTPException(status_code=404, detail="Dataset not found")
        
        # Load dataset
        csv_path = UPLOADS_DIR / f"{request.dataset_id}.csv"
        processed_path = UPLOADS_DIR / f"{request.dataset_id}_processed.csv"
        
        if processed_path.exists():
            df = pd.read_csv(processed_path)
        elif csv_path.exists():
            df = pd.read_csv(csv_path)
        else:
            raise HTTPException(status_code=404, detail="Dataset file not found")
        
        # Validate columns
        if request.target_column not in df.columns:
            raise HTTPException(status_code=400, detail=f"Target column {request.target_column} not found")
        
        for col in request.feature_columns:
            if col not in df.columns:
                raise HTTPException(status_code=400, detail=f"Feature column {col} not found")
        
        # Remove missing values
        df = df.dropna(subset=[request.target_column] + request.feature_columns)
        
        if len(df) == 0:
            raise HTTPException(status_code=400, detail="No data available after removing missing values")
        
        X = df[request.feature_columns]
        y = df[request.target_column]
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=request.test_size, random_state=42
        )
        
        # Select model
        model_map = {
            "Linear Regression": LinearRegression(),
            "Random Forest": RandomForestRegressor(n_estimators=100, random_state=42),
            "Gradient Boosting": GradientBoostingRegressor(n_estimators=100, random_state=42),
            "Support Vector Regression": SVR()
        }
        
        if request.model_type not in model_map:
            raise HTTPException(status_code=400, detail="Invalid model type")
        
        model = model_map[request.model_type]
        
        # Hyperparameter tuning
        best_params = None
        if request.tune_hyperparameters:
            param_grids = {
                "Random Forest": {
                    'n_estimators': [50, 100],
                    'max_depth': [10, 20],
                    'min_samples_split': [2, 5]
                },
                "Gradient Boosting": {
                    'n_estimators': [50, 100],
                    'learning_rate': [0.01, 0.1],
                    'max_depth': [3, 5]
                },
                "Support Vector Regression": {
                    'C': [0.1, 1, 10],
                    'kernel': ['linear', 'rbf']
                }
            }
            
            if request.model_type in param_grids:
                grid_search = GridSearchCV(
                    model, param_grids[request.model_type],
                    cv=5, scoring='neg_mean_squared_error', n_jobs=-1
                )
                grid_search.fit(X_train, y_train)
                model = grid_search.best_estimator_
                best_params = grid_search.best_params_
        
        # Train model
        model.fit(X_train, y_train)
        
        # Predictions
        train_predictions = model.predict(X_train)
        test_predictions = model.predict(X_test)
        
        # Metrics
        train_rmse = float(np.sqrt(mean_squared_error(y_train, train_predictions)))
        test_rmse = float(np.sqrt(mean_squared_error(y_test, test_predictions)))
        train_r2 = float(r2_score(y_train, train_predictions))
        test_r2 = float(r2_score(y_test, test_predictions))
        
        # Cross-validation
        cv_scores = None
        if request.perform_cv:
            cv_rmse = cross_val_score(model, X, y, cv=5, scoring='neg_mean_squared_error')
            cv_scores = float(np.sqrt(-cv_rmse.mean()))
        
        # Save model
        model_id = str(uuid.uuid4())
        model_path = MODELS_DIR / f"{model_id}.pkl"
        with open(model_path, 'wb') as f:
            pickle.dump(model, f)
        
        # Store model info in MongoDB
        model_doc = {
            "id": model_id,
            "user_id": current_user['user_id'],
            "dataset_id": request.dataset_id,
            "model_type": request.model_type,
            "feature_columns": request.feature_columns,
            "target_column": request.target_column,
            "train_rmse": train_rmse,
            "test_rmse": test_rmse,
            "train_r2": train_r2,
            "test_r2": test_r2,
            "cv_scores": cv_scores,
            "best_params": best_params,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.models.insert_one(model_doc)
        
        return {
            "model_id": model_id,
            "train_rmse": train_rmse,
            "test_rmse": test_rmse,
            "train_r2": train_r2,
            "test_r2": test_r2,
            "cv_scores": cv_scores,
            "best_params": best_params,
            "sample_predictions": [
                {"actual": float(a), "predicted": float(p)}
                for a, p in zip(y_test.head(10).values, test_predictions[:10])
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.post("/compare-models")
async def compare_models(dataset_id: str, feature_columns: List[str], target_column: str, current_user: dict = Depends(get_current_user)):
    try:
        # Verify ownership
        dataset = await db.datasets.find_one({"id": dataset_id, "user_id": current_user['user_id']})
        if not dataset:
            raise HTTPException(status_code=404, detail="Dataset not found")
        
        # Load dataset
        csv_path = UPLOADS_DIR / f"{dataset_id}.csv"
        processed_path = UPLOADS_DIR / f"{dataset_id}_processed.csv"
        
        if processed_path.exists():
            df = pd.read_csv(processed_path)
        elif csv_path.exists():
            df = pd.read_csv(csv_path)
        else:
            raise HTTPException(status_code=404, detail="Dataset file not found")
        
        # Remove missing values
        df = df.dropna(subset=[target_column] + feature_columns)
        
        X = df[feature_columns]
        y = df[target_column]
        
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # Models to compare
        models = {
            "Linear Regression": LinearRegression(),
            "Random Forest": RandomForestRegressor(n_estimators=100, random_state=42),
            "Gradient Boosting": GradientBoostingRegressor(n_estimators=100, random_state=42),
            "Support Vector Regression": SVR()
        }
        
        results = {}
        for model_name, model in models.items():
            model.fit(X_train, y_train)
            predictions = model.predict(X_test)
            rmse = float(np.sqrt(mean_squared_error(y_test, predictions)))
            r2 = float(r2_score(y_test, predictions))
            results[model_name] = {"rmse": rmse, "r2": r2}
        
        return {"results": results}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.get("/models")
async def list_models(current_user: dict = Depends(get_current_user)):
    models = await db.models.find({"user_id": current_user['user_id']}, {"_id": 0}).to_list(1000)
    return models

@api_router.get("/download-model/{model_id}")
async def download_model(model_id: str, current_user: dict = Depends(get_current_user)):
    # Verify ownership
    model_doc = await db.models.find_one({"id": model_id, "user_id": current_user['user_id']})
    if not model_doc:
        raise HTTPException(status_code=404, detail="Model not found")
    
    model_path = MODELS_DIR / f"{model_id}.pkl"
    if not model_path.exists():
        raise HTTPException(status_code=404, detail="Model file not found")
    return FileResponse(model_path, filename=f"model_{model_id}.pkl")

# AI Agent imports and routes
from agent_tools import create_agent

class AgentTaskRequest(BaseModel):
    task: str

class AgentReportRequest(BaseModel):
    analysis_data: Dict[str, Any]
    filename: Optional[str] = None

@api_router.post("/agent/execute")
async def execute_agent_task(request: AgentTaskRequest, current_user: dict = Depends(get_current_user)):
    """Execute an AI agent task"""
    try:
        google_api_key = os.environ.get('GOOGLE_API_KEY')
        if not google_api_key:
            raise HTTPException(status_code=500, detail="Google API key not configured")
        
        agent = create_agent(current_user['user_id'], google_api_key)
        result = await agent.execute_task(request.task)
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/agent/generate-report")
async def generate_agent_report(request: AgentReportRequest, current_user: dict = Depends(get_current_user)):
    """Generate a PDF report from analysis data"""
    try:
        google_api_key = os.environ.get('GOOGLE_API_KEY')
        if not google_api_key:
            raise HTTPException(status_code=500, detail="Google API key not configured")
        
        agent = create_agent(current_user['user_id'], google_api_key)
        report_path = agent.generate_report(request.analysis_data, request.filename)
        
        return FileResponse(report_path, filename=os.path.basename(report_path), media_type='application/pdf')
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/agent/analyze-all")
async def analyze_all_datasets(current_user: dict = Depends(get_current_user)):
    """Automatically analyze all datasets for the user"""
    try:
        google_api_key = os.environ.get('GOOGLE_API_KEY')
        if not google_api_key:
            raise HTTPException(status_code=500, detail="Google API key not configured")
        
        # Get user datasets
        datasets = await db.datasets.find({"user_id": current_user['user_id']}, {"_id": 0}).to_list(1000)
        
        if not datasets:
            return {"message": "No datasets found", "results": []}
        
        agent = create_agent(current_user['user_id'], google_api_key)
        results = []
        
        for dataset in datasets[:5]:  # Limit to 5 datasets
            task = f"Analyze the dataset {dataset['filename']} and provide key insights including correlations, missing values, and recommendations"
            result = await agent.execute_task(task)
            results.append({
                "dataset": dataset['filename'],
                "analysis": result
            })
        
        return {"datasets_analyzed": len(results), "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
