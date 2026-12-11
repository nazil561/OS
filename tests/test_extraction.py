
from app.extraction import extract_health_document

image_path = "sample_data/fake.png"

result = extract_health_document(image_path)

if result:
    print("\n--- EXTRACTION SUCCESSFUL ---")
    print(result)
else:
    print("\nExtraction failed. Check the error above.")
