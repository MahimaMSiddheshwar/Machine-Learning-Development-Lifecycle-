# Breast Cancer WDBC Dataset Configuration
# Project: Automated Breast Cancer Detection Using Wisconsin Diagnostic Biomarkers

# Dataset Information
DATASET_ID = "breast_cancer_wdbc"
PROJECT_TITLE = "Automated Breast Cancer Detection Using Wisconsin Diagnostic Biomarkers"
PROJECT_NAME = "bc_wdbc_automl"

# Dataset Details
DATASET_SOURCE = "UCI Machine Learning Repository"
DATASET_SIZE = "569 samples, 30 features"
TARGET_CLASS_MAPPING = {"B": "Benign", "M": "Malignant"}

# Model Configuration
PROBLEM_TYPE = "binary_classification"
PRIMARY_METRIC = "roc_auc"
SECONDARY_METRICS = ["accuracy", "precision", "recall", "f1"]

# Medical-specific thresholds
MIN_SENSITIVITY = 0.95  # True Positive Rate (detect malignant)
MIN_SPECIFICITY = 0.90  # True Negative Rate (detect benign)
MIN_AUC = 0.95
