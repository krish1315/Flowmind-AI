import spacy

# LOAD TRAINED MODEL
nlp = spacy.load("saved_models/flowmind_ner")

print("\nFLOWMIND NER READY\n")

while True:

    text = input("\nEnter Email Text:\n")

    doc = nlp(text)

    print("\nEXTRACTED ENTITIES:\n")

    for ent in doc.ents:
        print(f"{ent.text} --> {ent.label_}")