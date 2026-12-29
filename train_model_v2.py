
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

# Load combined training dataset
data = pd.read_csv("data/combined_training_data.csv")

feature_columns = [f"feature_{i}" for i in range(63)]

X = data[feature_columns]
y = data["label"]

# Split training and validation data
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

print("Training samples:", len(X_train))
print("Validation samples:", len(X_test))

# Train model
model = RandomForestClassifier(
    n_estimators=200,
    max_depth=None,
    random_state=42,
    class_weight="balanced"
)

model.fit(X_train, y_train)

# Evaluate
predictions = model.predict(X_test)

print("\nVALIDATION RESULTS")
print("------------------")

print("Accuracy:", round(accuracy_score(y_test, predictions) * 100, 2), "%")

print("\nClassification Report:")
print(classification_report(y_test, predictions))

print("\nConfusion Matrix:")
print(confusion_matrix(y_test, predictions, labels=model.classes_))

# Save as a separate model
joblib.dump(model, "models/gesture_model_v2.pkl")

print("\nNew model saved to models/gesture_model_v2.pkl")

