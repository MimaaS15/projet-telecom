import argparse
import json
from pathlib import Path
from time import perf_counter

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
NUMERIC = ["SeniorCitizen", "tenure", "MonthlyCharges", "TotalCharges"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("csv")
    args = parser.parse_args()
    data = pd.read_csv(args.csv)
    features = data.drop(columns=["customerID", "Churn"])
    features["TotalCharges"] = pd.to_numeric(features["TotalCharges"], errors="coerce")
    target = data["Churn"].map({"No": 0, "Yes": 1})
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=0.2, stratify=target, random_state=42
    )
    categorical = [name for name in features.columns if name not in NUMERIC]
    preprocessing = ColumnTransformer([
        ("numeric", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), NUMERIC),
        ("categorical", OneHotEncoder(handle_unknown="ignore"), categorical),
    ])
    model = make_pipeline(preprocessing, LogisticRegression(max_iter=1000, random_state=42))
    baseline = DummyClassifier(strategy="most_frequent")
    metrics = {}
    for name, estimator in [("logistic_regression", model), ("most_frequent", baseline)]:
        estimator.fit(x_train, y_train)
        metrics[name] = {
            "roc_auc": roc_auc_score(y_test, estimator.predict_proba(x_test)[:, 1]),
            "f1": f1_score(y_test, estimator.predict(x_test), zero_division=0),
        }
    batch = x_test.iloc[:100]
    started = perf_counter()
    model.predict_proba(batch)
    metrics["cpu_ms_100_rows"] = (perf_counter() - started) * 1000
    joblib.dump(model, ROOT / "model/model-1.0.0.joblib")
    (ROOT / "model/metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    example = data.loc[batch.index[:3]].drop(columns="Churn").copy()
    example["customerID"] = ["DEMO-001", "DEMO-002", "DEMO-003"]
    example.to_csv(ROOT / "examples/valid.csv", index=False)
    example.drop(columns="tenure").to_csv(ROOT / "examples/invalid.csv", index=False)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
