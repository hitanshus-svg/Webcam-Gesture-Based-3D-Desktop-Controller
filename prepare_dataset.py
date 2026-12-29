
import pandas as pd

# Load original dataset
original = pd.read_csv("data/gesture_data.csv")

# Load new right-hand dataset
right_hand = pd.read_csv("data/right_hand_data.csv")

# Keep only the 63 features and label
feature_columns = [f"feature_{i}" for i in range(63)]

original = original[feature_columns + ["label"]]
right_hand = right_hand[feature_columns + ["label"]]

# Combine both datasets
combined = pd.concat(
    [original, right_hand],
    ignore_index=True
)

# Shuffle the dataset
combined = combined.sample(
    frac=1,
    random_state=42
).reset_index(drop=True)

# Save separately
combined.to_csv(
    "data/combined_training_data.csv",
    index=False
)

print("\nCOMBINED DATASET")
print("----------------")
print("Original samples:", len(original))
print("New right-hand samples:", len(right_hand))
print("Total samples:", len(combined))

print("\nSamples per gesture:")
print(combined["label"].value_counts())

print("\nDataset shape:", combined.shape)
print("Missing values:", combined.isnull().sum().sum())

print("\nSaved to data/combined_training_data.csv")

