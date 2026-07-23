from app.ai.batch_processor.process_batch import (
    process_batch
)


results = process_batch(
    "test_data"
)


for result in results:

    print("\n====================\n")

    print(result)