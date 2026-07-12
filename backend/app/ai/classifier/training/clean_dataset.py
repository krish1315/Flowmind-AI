import pandas as pd

# Load dataset

df = pd.read_csv("datasets/email_final.csv")

# Remove duplicates
df = df.drop_duplicates()

# Fill missing values
df["subject"] = df["subject"].fillna("")
df["body"] = df["body"].fillna("")
df["filename"] = df["filename"].fillna("")

# Combine all useful text
df["text"] = (
    df["subject"] + " " +
    df["body"] + " " +
    df["filename"]
)

# Keep only needed columns
df = df[["text", "label"]]

# Shuffle dataset
df = df.sample(frac=1, random_state=42).reset_index(drop=True)

# Save cleaned dataset
df.to_csv("datasets/cleaned_emails.csv", index=False)

print("Dataset cleaned successfully!")
print(df.head())