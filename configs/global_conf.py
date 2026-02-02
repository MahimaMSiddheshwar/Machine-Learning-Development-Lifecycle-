# These global parameters should be the same across all workflow stages.
# import optuna  # Commented out to avoid import errors

CSV_PATH = "Data/breast_cancer_wdbc_final.csv"
DATASET_TARGET_COLUMN_NAME = "Diagnosis"

RAW_PARQUET_PATH = "Data/raw"
SPLIT_PARQUET_PATH = "Data/split"

LOGS_PATH = "reports/logs"
HEALTH_CHECK_REPORT_PATH = "reports/health_report"
EPDA_REPORT_PATH = "reports/epda"
BASELINE_REPORT_PATH = "reports/baseline_report"
PREPROCESSOR_REPORT_PATH = "reports/preprocessor_report"

DR_REPORT_PATH = "reports/Dimentionality_Reduction_report"
MODEL_ARTIFACTS_PATH = "reports/Models"

PIPELINE_LOGS_PATH = "reports/logs/pipeline_monitor.log"
MLFLOW_REPORT_PATH = "reports/mlflow/"
OPTUNA_REPORT_PATH = "reports/optuna/"

# Model training and evaluation parameters
RANDOM_STATE = 23
TRAIN_TEST_SPLIT = 0.2
MIN_TRAIN_ACCURACY = 0.9
MIN_TEST_ACCURACY = 0.9
MAX_SERVE_TRAIN_ACCURACY_DIFF = 0.1
MAX_SERVE_TEST_ACCURACY_DIFF = 0.05
WARNINGS_AS_ERRORS = False
MODEL_NAME = "gitflow_model"

# global_conf.py additions
TRAIN_PARQUET_PATH = "artifacts/final/production/train.parquet"
VAL_PARQUET_PATH = "artifacts/final/production/val.parquet"
TEST_PARQUET_PATH = "artifacts/final/production/test.parquet"
FINAL_MODEL_PATH = "artifacts/final/final_model.joblib"
MLFLOW_ENSEMBLE_ARTIFACT_PATH = "final_ensemble_model"
ENSEMBLE_TOP_N = 3
DEFAULT_SCORING = "roc_auc"

# optuna_hpo/config.py
DEFAULT_N_TRIALS = 50
DEFAULT_CV_FOLDS = 5
DEFAULT_METRIC_CLASSIFICATION = "roc_auc"
DEFAULT_METRIC_REGRESSION = "r2"

# Simple optuna config without importing
DEFAULT_SAMPLER = "TPESampler"
AVAILABLE_PRUNERS = {
    "median": "MedianPruner",
    "successive_halving": "SuccessiveHalvingPruner", 
    "hyperband": "HyperbandPruner"
}

def choose_pruner(X):
    n_samples, n_features = X.shape
    if n_samples <= 5000:
        return "median"
    elif n_samples <= 100000:
        return "successive_halving"
    else:
        return "hyperband"
