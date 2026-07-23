import pandas as pd
import torch

from sklearn.model_selection import train_test_split

from datasets import Dataset

from transformers import (
    DistilBertTokenizerFast,
    DistilBertForSequenceClassification,
    Trainer,
    TrainingArguments
)

from sklearn.metrics import accuracy_score, f1_score


# =========================
# LOAD DATASET
# =========================

df = pd.read_csv(
    "app/ai/classifier/datasets/cleaned_emails.csv"
)


# =========================
# LABEL ENCODING
# =========================

labels = sorted(df["label"].unique())

label2id = {
    label: idx
    for idx, label in enumerate(labels)
}

id2label = {
    idx: label
    for label, idx in label2id.items()
}

# ENCODE LABELS
df["label_id"] = df["label"].map(label2id)

print("\nLABEL MAPPING:\n")
print(label2id)


# =========================
# TRAIN TEST SPLIT
# =========================

train_texts, val_texts, train_labels, val_labels = train_test_split(
    df["text"],
    df["label_id"],
    test_size=0.2,
    random_state=42,
    stratify=df["label_id"]
)


# =========================
# TOKENIZER
# =========================

tokenizer = DistilBertTokenizerFast.from_pretrained(
    "distilbert-base-uncased"
)


train_encodings = tokenizer(
    list(train_texts),
    truncation=True,
    padding=True,
    max_length=256
)

val_encodings = tokenizer(
    list(val_texts),
    truncation=True,
    padding=True,
    max_length=256
)


# =========================
# CREATE DATASETS
# =========================

train_dataset = Dataset.from_dict({
    "input_ids": train_encodings["input_ids"],
    "attention_mask": train_encodings["attention_mask"],
    "labels": list(train_labels)
})

val_dataset = Dataset.from_dict({
    "input_ids": val_encodings["input_ids"],
    "attention_mask": val_encodings["attention_mask"],
    "labels": list(val_labels)
})


# =========================
# LOAD MODEL
# =========================

model = DistilBertForSequenceClassification.from_pretrained(
    "distilbert-base-uncased",
    num_labels=len(label2id),
    id2label=id2label,
    label2id=label2id
)


# =========================
# METRICS
# =========================

def compute_metrics(eval_pred):

    logits, labels = eval_pred

    predictions = torch.argmax(
        torch.tensor(logits),
        dim=-1
    )

    acc = accuracy_score(labels, predictions)

    f1 = f1_score(
        labels,
        predictions,
        average="weighted"
    )

    return {
        "accuracy": acc,
        "f1": f1
    }


# =========================
# TRAINING SETTINGS
# =========================

training_args = TrainingArguments(
    output_dir="./results",

    eval_strategy="epoch",

    save_strategy="epoch",

    learning_rate=2e-5,

    per_device_train_batch_size=8,

    per_device_eval_batch_size=8,

    num_train_epochs=4,

    weight_decay=0.01,

    logging_dir="./logs",

    load_best_model_at_end=True
)


# =========================
# TRAINER
# =========================

trainer = Trainer(
    model=model,

    args=training_args,

    train_dataset=train_dataset,

    eval_dataset=val_dataset,

    compute_metrics=compute_metrics
)


# =========================
# TRAIN MODEL
# =========================

trainer.train()


# =========================
# SAVE MODEL
# =========================

model.save_pretrained(
    "saved_models/distilbert_classifier"
)

tokenizer.save_pretrained(
    "saved_models/distilbert_classifier"
)

print("\nMODEL TRAINING COMPLETED!")