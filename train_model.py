import pandas as pd
import numpy as np
import joblib
import os

# Machine learning tools
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

# Load dataset
DATA_PATH = "data/gesture_data.csv"

df = pd.read_csv(DATA_PATH)

print("Dataset loaded successfully!")
print("Dataset shape:", df.shape)
print("\nSamples per gesture:")
print(df["label"].value_counts())

print("\n--- RANDOM DATASET SAMPLES ---")

for gesture in df["label"].unique():

    print(f"\nGesture: {gesture}")

    sample = df[df["label"] == gesture].sample(
        n=3,
        random_state=42
    )

    print(sample.iloc[:, :9].to_string(index=False))

# Separate features and labels

X = df.drop("label", axis=1)
y = df["label"]

print("\nFeature columns:")
print(X.columns.tolist())

print("\nFirst 5 dataset rows:")
print(df.head())

print("\nLabels:")
print(df["label"].value_counts())

print("\nFeature shape:", X.shape)
print("Label shape:", y.shape)

# Split dataset into training and testing sets

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

print("\nTraining samples:", len(X_train))
print("Testing samples:", len(X_test))

# Create the Random Forest classifier

model = RandomForestClassifier(
    n_estimators=150,
    max_depth=None,
    random_state=42,
    class_weight="balanced"
)

# Train the model
model.fit(X_train, y_train)

print("\nModel training completed!")

# Make predictions on test data

y_pred = model.predict(X_test)

# Calculate accuracy
accuracy = accuracy_score(y_test, y_pred)

print("\nModel Accuracy:", round(accuracy * 100, 2), "%")

# Detailed performance report
print("\nClassification Report:")
print(classification_report(y_test, y_pred))

# Confusion matrix
print("\nConfusion Matrix:")
print(confusion_matrix(y_test, y_pred))

# Save trained model

os.makedirs("models", exist_ok=True)

joblib.dump(model, "models/gesture_model.pkl")

print("\nModel saved successfully!")

# Compare average features across gestures

print("\nAverage feature values by gesture:")

print(
    df.groupby("label")[["feature_0", "feature_1",
                         "feature_2", "feature_3",
                         "feature_4", "feature_5"]].mean().round(3)
)

print("\n--- RANDOM SAMPLE TEST ---")

for gesture in model.classes_:
    samples = X[y == gesture]

    sample = samples.sample(
        n=1,
        random_state=42
    )

    predicted = model.predict(sample)[0]

    print(
        f"Actual: {gesture} | "
        f"Predicted: {predicted}"
    )