"""
Verification Script: Check if rubric scores are in dataset example outputs

This script reads examples from the LangSmith dataset and checks if 
the 4 separate rubric score keys are present in the outputs.
"""

import os
from dotenv import load_dotenv
from langsmith import Client

# Load environment variables
load_dotenv('.env.local')

LANGSMITH_API_KEY = os.environ.get("LANGCHAIN_API_KEY") or os.environ.get("LANGSMITH_API_KEY")
DATASET_NAME = "ds-human-summary-grades-split-01"

# Initialize client
client = Client(api_key=LANGSMITH_API_KEY)

print(f"Checking outputs on dataset: {DATASET_NAME}\n")

# Read the dataset
dataset = client.read_dataset(dataset_name=DATASET_NAME)
print(f"Dataset ID: {dataset.id}")
print(f"Dataset Name: {dataset.name}")
print(f"Description: {dataset.description}\n")

# Get examples
examples = list(client.list_examples(dataset_id=dataset.id, limit=5))
print(f"Checking first {len(examples)} examples...\n")

for i, example in enumerate(examples, 1):
    print(f"Example {i}: {example.id}")
    print(f"  URL: {example.inputs.get('url', 'N/A')[:60]}...")
    
    # Check outputs
    if example.outputs:
        print(f"  ✓ Outputs found:")
        if isinstance(example.outputs, dict):
            for key, value in example.outputs.items():
                print(f"    - {key}: {value}")
        else:
            print(f"    {example.outputs}")
    else:
        print(f"  ✗ No outputs found")
    
    print()

print("\n=== Summary ===")
print("If you see 4 output keys per example (human_terminology, human_concept, human_methodology, human_balance),")
print("then the rubric scores are correctly stored and will work with LangSmith's Align Evaluator UI.")

