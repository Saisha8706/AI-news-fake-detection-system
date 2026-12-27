import pandas as pd
import joblib
import re

from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, classification_report


def clean_text(text):

    text = str(text).lower()

    text = re.sub(r"http\S+|www\S+", "", text)

    text = re.sub(r"[^a-zA-Z\s]", "", text)

    text = re.sub(r"\s+", " ", text).strip()

    return text


# Load dataset
df = pd.read_csv("dataset.csv")

# Check columns
print("Dataset columns:")
print(df.columns)

# Remove empty values
df = df.dropna(subset=["text", "label"])

# Clean text
df["text"] = df["text"].apply(clean_text)

# Convert labels
def convert_label(label):

    label = str(label).lower().strip()

    if label in ["fake", "0", "false"]:
        return 0

    if label in ["real", "1", "true"]:
        return 1

    return None


df["label"] = df["label"].apply(convert_label)

df = df.dropna(subset=["label"])

df["label"] = df["label"].astype(int)


X = df["text"]
y = df["label"]


# Train test split
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)


# Machine Learning pipeline
model = Pipeline([
    (
        "tfidf",
        TfidfVectorizer(
            stop_words="english",
            max_features=50000,
            ngram_range=(1, 2)
        )
    ),

    (
        "classifier",
        LogisticRegression(
            max_iter=1000
        )
    )
])


# Train model
print("\nTraining model...")

model.fit(X_train, y_train)


# Test model
y_pred = model.predict(X_test)

accuracy = accuracy_score(y_test, y_pred)

print("\nModel Accuracy:", accuracy * 100)

print("\nClassification Report:")
print(
    classification_report(
        y_test,
        y_pred,
        target_names=["FAKE", "REAL"]
    )
)


# Save model
joblib.dump(
    model,
    "models/fake_news_model.pkl"
)

print("\nModel saved successfully!")
print("Location: models/fake_news_model.pkl")