"""
Alignment Evaluation Script: LLM Judge vs Human Comparison

This script evaluates a LangSmith dataset by running an LLM-as-a-Judge on each example,
then comparing the judge's scores against human ground truth scores.

Output: Versioned CSV reports in reports/ directory with detailed comparison metrics

Prerequisites:
1. Dataset ds-human-summary-grades-split-01 must exist in LangSmith
2. Environment variables in .env.local (LANGCHAIN_API_KEY, OPENAI_API_KEY)
3. Dependencies: pip install langchain-openai

Usage:
    python scripts/run_alignment.py
"""

import os
import csv
import json
import shutil
import argparse
from pathlib import Path
from dotenv import load_dotenv
from langsmith import Client
from langchain_openai import ChatOpenAI

# Parse command line arguments
parser = argparse.ArgumentParser(description='Run alignment evaluation on LangSmith dataset')
parser.add_argument('--prompt-version', type=int, help='Prompt version to use (e.g., 1, 2, 3). If not specified, uses judge_prompt.md')
args = parser.parse_args()

# Load environment variables
load_dotenv('.env.local')

# Initialize clients
LANGSMITH_API_KEY = os.environ.get("LANGCHAIN_API_KEY") or os.environ.get("LANGSMITH_API_KEY")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")

# Validate required API keys
if not LANGSMITH_API_KEY:
    print("ERROR: LANGSMITH_API_KEY (or LANGCHAIN_API_KEY) not found in environment variables")
    print("Please add to .env.local: LANGCHAIN_API_KEY=your-key-here")
    exit(1)

if not OPENAI_API_KEY:
    print("ERROR: OPENAI_API_KEY not found in environment variables")
    print("Please add to .env.local: OPENAI_API_KEY=your-key-here")
    exit(1)

langsmith_client = Client(api_key=LANGSMITH_API_KEY)
llm = ChatOpenAI(model="gpt-5.1", temperature=0, api_key=OPENAI_API_KEY)

DATASET_NAME = "ds-human-summary-grades-split-01"

# Create reports directory if it doesn't exist
REPORTS_DIR = Path("reports")
REPORTS_DIR.mkdir(exist_ok=True)

def find_next_report_number():
    """Find the next available report number."""
    num = 1
    while True:
        report_file = REPORTS_DIR / f"alignment_report_{num:02d}.csv"
        if not report_file.exists():
            return num
        num += 1

def load_prompt_from_file(version=None):
    """Load judge prompt from markdown file.
    
    Args:
        version: Prompt version number (int). If None, uses judge_prompt.md (latest).
    
    Returns:
        str: The prompt text
    """
    prompts_dir = Path(__file__).parent.parent / "prompts"
    
    if version:
        prompt_file = prompts_dir / f"judge_prompt_v{version}.md"
    else:
        prompt_file = prompts_dir / "judge_prompt.md"
    
    if not prompt_file.exists():
        print(f"ERROR: Prompt file not found: {prompt_file}")
        print(f"Available prompts:")
        for p in prompts_dir.glob("judge_prompt*.md"):
            print(f"  - {p.name}")
        exit(1)
    
    with open(prompt_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Extract the actual prompt (skip metadata header)
    # Look for the first line starting with "**EVALUATION" or similar
    lines = content.split('\n')
    prompt_start = 0
    for i, line in enumerate(lines):
        if line.strip().startswith('**EVALUATION') or line.strip().startswith('You are an expert'):
            prompt_start = i
            break
    
    prompt = '\n'.join(lines[prompt_start:])
    return prompt.strip()

# Load judge prompt from file
JUDGE_PROMPT = load_prompt_from_file(args.prompt_version)

print(f"Initializing alignment evaluation...")
print(f"Dataset: {DATASET_NAME}")
print(f"Model: gpt-5.1")
if args.prompt_version:
    print(f"Prompt: judge_prompt_v{args.prompt_version}.md")
else:
    print(f"Prompt: judge_prompt.md (latest)")
print()

# Fetch dataset
try:
    dataset = langsmith_client.read_dataset(dataset_name=DATASET_NAME)
    print(f"✓ Found dataset: {dataset.name} ({dataset.id})")
except Exception as e:
    print(f"✗ Error loading dataset: {e}")
    exit(1)

# Fetch all examples
examples = list(langsmith_client.list_examples(dataset_id=dataset.id))
print(f"✓ Loaded {len(examples)} examples\n")

# Evaluation loop
results = []
processed = 0
failed = 0

print("Starting evaluation...")
print("-" * 80)

for i, example in enumerate(examples, 1):
    try:
        # Extract data
        url = example.inputs.get('url', 'N/A')
        content = example.inputs.get('content', '')
        summary_id = example.metadata.get('summary_id', 'unknown')
        
        # Human scores from outputs
        human_scores = example.outputs
        human_score_terminology = human_scores.get('human_terminology', None)
        human_score_concept = human_scores.get('human_concept', None)
        human_score_methodology = human_scores.get('human_methodology', None)
        human_score_balance = human_scores.get('human_balance', None)
        
        # Skip if missing human scores
        if any(score is None for score in [human_score_terminology, human_score_concept, 
                                            human_score_methodology, human_score_balance]):
            print(f"⚠ Example {i}/{len(examples)}: Skipping {summary_id[:8]}... (missing human scores)")
            failed += 1
            continue
        
        # Run judge
        prompt = JUDGE_PROMPT.format(url=url, content=content)
        response = llm.invoke(prompt)
        
        # Parse JSON response
        try:
            # Try to extract JSON from response
            response_text = response.content.strip()
            # Remove markdown code blocks if present
            if response_text.startswith('```'):
                response_text = response_text.split('```')[1]
                if response_text.startswith('json'):
                    response_text = response_text[4:]
                response_text = response_text.strip()
            
            judge_output = json.loads(response_text)
        except json.JSONDecodeError as e:
            print(f"⚠ Example {i}/{len(examples)}: JSON parse error for {summary_id[:8]}...")
            print(f"  Response: {response.content[:100]}...")
            failed += 1
            continue
        
        # Extract judge scores
        judge_score_terminology = judge_output.get('score_simple_terminology', None)
        judge_score_concept = judge_output.get('score_concept_explanation', None)
        judge_score_methodology = judge_output.get('score_methodology_explanation', None)
        judge_score_balance = judge_output.get('score_balanced_details', None)
        judge_reasoning = judge_output.get('reasoning', '')
        
        # Skip if missing judge scores
        if any(score is None for score in [judge_score_terminology, judge_score_concept,
                                           judge_score_methodology, judge_score_balance]):
            print(f"⚠ Example {i}/{len(examples)}: Skipping {summary_id[:8]}... (missing judge scores)")
            failed += 1
            continue
        
        # Calculate differences
        diff_terminology = abs(float(human_score_terminology) - float(judge_score_terminology))
        diff_concept = abs(float(human_score_concept) - float(judge_score_concept))
        diff_methodology = abs(float(human_score_methodology) - float(judge_score_methodology))
        diff_balance = abs(float(human_score_balance) - float(judge_score_balance))
        mean_absolute_error = (diff_terminology + diff_concept + diff_methodology + diff_balance) / 4
        
        # Store result
        results.append({
            'summary_id': summary_id,
            'url': url[:100],  # Truncate long URLs for CSV readability
            'human_score_terminology': human_score_terminology,
            'judge_score_terminology': judge_score_terminology,
            'diff_terminology': round(diff_terminology, 3),
            'human_score_concept': human_score_concept,
            'judge_score_concept': judge_score_concept,
            'diff_concept': round(diff_concept, 3),
            'human_score_methodology': human_score_methodology,
            'judge_score_methodology': judge_score_methodology,
            'diff_methodology': round(diff_methodology, 3),
            'human_score_balance': human_score_balance,
            'judge_score_balance': judge_score_balance,
            'diff_balance': round(diff_balance, 3),
            'mean_absolute_error': round(mean_absolute_error, 3),
            'judge_reasoning': judge_reasoning[:500]  # Truncate long reasoning
        })
        
        processed += 1
        print(f"✓ Example {i}/{len(examples)}: {summary_id[:8]}... | MAE: {mean_absolute_error:.3f}")
        
    except Exception as e:
        print(f"✗ Example {i}/{len(examples)}: Error processing {summary_id[:8]}... - {str(e)}")
        failed += 1
        continue

print("-" * 80)
print(f"\n=== Evaluation Complete ===")
print(f"✓ Successfully processed: {processed}")
print(f"✗ Failed/Skipped: {failed}")

# Write CSV
if results:
    # Get next version number
    report_num = find_next_report_number()
    versioned_file = REPORTS_DIR / f"alignment_report_{report_num:02d}.csv"
    latest_file = REPORTS_DIR / "alignment_report.csv"
    
    fieldnames = [
        'summary_id', 'url',
        'human_score_terminology', 'judge_score_terminology', 'diff_terminology',
        'human_score_concept', 'judge_score_concept', 'diff_concept',
        'human_score_methodology', 'judge_score_methodology', 'diff_methodology',
        'human_score_balance', 'judge_score_balance', 'diff_balance',
        'mean_absolute_error', 'judge_reasoning'
    ]
    
    # Write versioned file
    with open(versioned_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)
    
    # Copy to latest file
    shutil.copy(versioned_file, latest_file)
    
    print(f"✓ Saved results to:")
    print(f"  - {versioned_file} (versioned)")
    print(f"  - {latest_file} (latest)")
    print()
    
    # Summary statistics
    print("=== Summary Statistics ===")
    
    avg_mae = sum(r['mean_absolute_error'] for r in results) / len(results)
    print(f"Overall Mean Absolute Error: {avg_mae:.3f}")
    
    # Per-rubric MAE
    avg_diff_terminology = sum(r['diff_terminology'] for r in results) / len(results)
    avg_diff_concept = sum(r['diff_concept'] for r in results) / len(results)
    avg_diff_methodology = sum(r['diff_methodology'] for r in results) / len(results)
    avg_diff_balance = sum(r['diff_balance'] for r in results) / len(results)
    
    print(f"\nPer-Rubric MAE:")
    print(f"  Terminology:  {avg_diff_terminology:.3f}")
    print(f"  Concept:      {avg_diff_concept:.3f}")
    print(f"  Methodology:  {avg_diff_methodology:.3f}")
    print(f"  Balance:      {avg_diff_balance:.3f}")
    
    # Best/worst examples
    best = min(results, key=lambda x: x['mean_absolute_error'])
    worst = max(results, key=lambda x: x['mean_absolute_error'])
    
    print(f"\nBest Aligned Example:")
    print(f"  ID: {best['summary_id'][:8]}... | MAE: {best['mean_absolute_error']:.3f}")
    
    print(f"\nWorst Aligned Example:")
    print(f"  ID: {worst['summary_id'][:8]}... | MAE: {worst['mean_absolute_error']:.3f}")
    
else:
    print("✗ No results to save")

print("\n" + "=" * 80)
