"""
Data Migration Script: Supabase to LangSmith (Split Output Keys)

This script fetches human-graded summary evaluations from Supabase and 
uploads them to LangSmith as a dataset with SPLIT OUTPUT KEYS.

This approach stores each rubric as a separate key in the outputs object,
making them individually selectable as reference values in LangSmith's Align Evaluator UI.

Prerequisites:
1. Install Vercel CLI: npm i -g vercel
2. Install Python dependencies: pip install python-dotenv langsmith supabase
3. Pull environment variables:
   - Option A: Link this project to Vercel: `vercel link` then `vercel env pull .env.local`
   - Option B: Copy .env.local from your agent-bio-summary-v2 project directory
   - Option C: Create .env.local manually using env.template

Usage:
    python scripts/migrate_data_split.py
"""

import os
from dotenv import load_dotenv
from langsmith import Client
from supabase import create_client, Client as SupabaseClient

# --- 1. Configuration ---
# Load environment variables from .env.local file
# See prerequisites above for how to create this file
load_dotenv('.env.local')

# Try both LANGCHAIN_API_KEY and LANGSMITH_API_KEY (they're the same service)
LANGSMITH_API_KEY = os.environ.get("LANGCHAIN_API_KEY") or os.environ.get("LANGSMITH_API_KEY")
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_KEY")  # Use a service key

# Debug: Check if environment variables are loaded
if not SUPABASE_URL:
    print("ERROR: SUPABASE_URL not found in environment variables")
    print("Please ensure .env.local exists with the following variables:")
    print("  - SUPABASE_URL")
    print("  - SUPABASE_SERVICE_KEY")
    print("  - LANGCHAIN_API_KEY (or LANGSMITH_API_KEY)")
    exit(1)

if not SUPABASE_KEY:
    print("ERROR: SUPABASE_SERVICE_KEY not found in environment variables")
    exit(1)

if not LANGSMITH_API_KEY:
    print("ERROR: LANGCHAIN_API_KEY (or LANGSMITH_API_KEY) not found in environment variables")
    print("Get your API key from https://smith.langchain.com/settings")
    exit(1)

LANGSMITH_DATASET_BASE_NAME = "ds-human-summary-grades-split"
SUPABASE_EVALS_TABLE = "summary_evaluations"
SUPABASE_SUMMARIES_TABLE = "article_summaries"
SUPABASE_ARTICLES_TABLE = "articles"

# --- 2. Initialize Clients ---
langsmith_client = Client(api_key=LANGSMITH_API_KEY)
supabase: SupabaseClient = create_client(SUPABASE_URL, SUPABASE_KEY)

print("Clients initialized.")

# --- 3. Create LangSmith Dataset (auto-increment if exists) ---
def find_available_dataset_name(base_name, start_num=1):
    """Find the next available dataset name by incrementing the number."""
    num = start_num
    while True:
        dataset_name = f"{base_name}-{num:02d}"  # Format as 01, 02, 03, etc.
        try:
            # Try to read the dataset - if it exists, increment and try again
            langsmith_client.read_dataset(dataset_name=dataset_name)
            print(f"Dataset '{dataset_name}' already exists, trying next number...")
            num += 1
        except:
            # Dataset doesn't exist, we can use this name
            return dataset_name

# Find available dataset name
LANGSMITH_DATASET_NAME = find_available_dataset_name(LANGSMITH_DATASET_BASE_NAME)

try:
    dataset = langsmith_client.create_dataset(
        dataset_name=LANGSMITH_DATASET_NAME,
        description=f"Golden set (created on 2025-11-18) with SPLIT feedback keys for individual rubric alignment."
    )
    print(f"✓ Created new LangSmith dataset: {LANGSMITH_DATASET_NAME}")
except Exception as e:
    print(f"✗ Error creating dataset: {e}")
    exit(1)

# --- 4. Fetch and Join Data from Supabase (Manual Join) ---
print(f"Fetching data from Supabase tables...")
try:
    # Step 1: Fetch all evaluations
    print("  - Fetching evaluations...")
    evals_response = supabase.table(SUPABASE_EVALS_TABLE).select(
        "summary_id, grader_email, simple_terminology, clear_concept, clear_methodology, balanced_details"
    ).execute()
    evaluations = evals_response.data
    print(f"    Found {len(evaluations)} evaluations")
    
    # Step 2: Fetch all summaries
    print("  - Fetching summaries...")
    summaries_response = supabase.table(SUPABASE_SUMMARIES_TABLE).select(
        "id, article_id, summary"
    ).execute()
    summaries = {s['id']: s for s in summaries_response.data}  # Index by id for quick lookup
    print(f"    Found {len(summaries)} summaries")
    
    # Step 3: Fetch all articles
    print("  - Fetching articles...")
    articles_response = supabase.table(SUPABASE_ARTICLES_TABLE).select(
        "id, url, content"
    ).execute()
    articles = {a['id']: a for a in articles_response.data}  # Index by id for quick lookup
    print(f"    Found {len(articles)} articles")
    
    # Step 4: Manually join the data
    print("\n  - Joining data...")
    records = []
    for evaluation in evaluations:
        summary_id = evaluation['summary_id']
        
        # Look up the summary
        if summary_id not in summaries:
            continue
        summary = summaries[summary_id]
        
        # Look up the article
        article_id = summary['article_id']
        if article_id not in articles:
            continue
        article = articles[article_id]
        
        # Create joined record
        records.append({
            'summary_id': summary_id,
            'grader_email': evaluation['grader_email'],
            'simple_terminology': evaluation['simple_terminology'],
            'clear_concept': evaluation['clear_concept'],
            'clear_methodology': evaluation['clear_methodology'],
            'balanced_details': evaluation['balanced_details'],
            'summary': summary['summary'],
            'url': article['url'],
            'content': article['content']
        })
    
    print(f"✓ Successfully joined {len(records)} complete records\n")
        
except Exception as e:
    print(f"Error fetching from Supabase: {e}")
    exit()

if not records:
    print("No complete records found after joining. Exiting.")
    exit()

# --- 5. Process and Upload to LangSmith with SPLIT FEEDBACK ---
print(f"Uploading {len(records)} examples to LangSmith with split feedback keys...")
uploaded_count = 0
failed_count = 0

for record in records:
    try:
        # --- A. Define Inputs ---
        example_inputs = {
            "url": record.get("url"),
            "source_article_text": record.get("content"),  # Map articles.content → source_article_text
            "content": record.get("summary")  # Map article_summaries.summary → content
        }

        # --- B. Define Outputs with SPLIT Rubric Scores ---
        # Store each rubric as a separate key in outputs
        # This allows selecting individual rubrics in the Align Evaluator UI
        example_outputs = {
            "human_terminology": float(record.get("simple_terminology")),
            "human_concept": float(record.get("clear_concept")),
            "human_methodology": float(record.get("clear_methodology")),
            "human_balance": float(record.get("balanced_details"))
        }

        # --- C. Define Metadata ---
        example_metadata = {
            "grader_email": record.get("grader_email"),
            "summary_id": record.get("summary_id"),
            "source": "human_evaluation"
        }

        # --- D. Create the Example in LangSmith with Split Outputs ---
        example = langsmith_client.create_example(
            inputs=example_inputs,
            outputs=example_outputs,  # Store rubrics as separate output keys
            metadata=example_metadata,
            dataset_id=dataset.id
        )

        uploaded_count += 1
        print(f"  ✓ Uploaded {uploaded_count}/{len(records)}: {record.get('summary_id')[:8]}...")

    except Exception as e:
        failed_count += 1
        print(f"  ✗ Failed to upload {record.get('summary_id')}: {e}")

print(f"\n=== Data migration complete ===")
print(f"✓ Successfully uploaded: {uploaded_count}")
print(f"✗ Failed: {failed_count}")
print(f"Dataset: {LANGSMITH_DATASET_NAME}")
print(f"View at: https://smith.langchain.com/datasets/{dataset.id}")
print(f"\nReference output keys (ground truth rubric scores):")
print(f"  - human_terminology")
print(f"  - human_concept")
print(f"  - human_methodology")
print(f"  - human_balance")
print(f"\nWhen using Align Evaluator UI, select the corresponding output key to compare against.")

