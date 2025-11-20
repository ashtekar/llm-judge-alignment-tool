# Calibrating the LLM Judge in LangSmith

## 1. Objective

To calibrate a `gpt-5.1` LLM-as-a-Judge to accurately emulate human preferences for scientific summarization. This process will be orchestrated entirely within the LangSmith platform, using a "golden set" of human-graded data exported from a Supabase database.

The final output will be a highly-aligned LLM Judge that can be used at scale to generate reward signals for RFT or DPO fine-tuning.

---

## 2. The Strategy: Manual Alignment Evaluation

Due to LangSmith's current UI limitation for multi-key alignment, we use a custom Python script (`run_alignment.py`) to evaluate all examples and generate detailed alignment reports.

The judge evaluates summaries across **4 rubrics**:

1. **Simple Terminology** - Clarity and accessibility of vocabulary
2. **Concept Explanation** - Ease of understanding the core scientific concept
3. **Methodology Explanation** - Quality of methods and approaches description
4. **Balanced & Engaging Details** - Flow, completeness, and overall impact

---

## 3. Key Resources

- **Human Data Source:** Supabase database with human-graded summaries
- **Dataset Platform:** LangSmith
- **Judge Model:** `gpt-5.1`
- **Evaluation Script:** `scripts/run_alignment.py`

---

## 4. Step 1: Data Migration (Supabase to LangSmith)

The first step is to get your "golden set" of human grades out of Supabase and into a LangSmith dataset.

**Crucial Change:** Instead of uploading one big "scores" object with all 4 rubrics combined, this script stores each rubric as a separate key in the example's outputs. This makes them individually selectable as reference values in the LangSmith Align Evaluator UI.

### Prerequisites

1. Install Vercel CLI: `npm i -g vercel`
2. Install Python dependencies: `pip install python-dotenv langsmith supabase`
3. Pull environment variables: `vercel env pull .env.local --project=agent-bio-summary-v2`
4. Run Python Script (`migrate_data_split.py`)

**Note:** The actual implementation is in `scripts/migrate_data_split.py` with additional features like auto-incrementing dataset names and better error handling.

---

## 5. (Optional) Step 2: Create Specialist Evaluators in LangSmith

**Note:** This approach is optional. The recommended approach is to use `run_alignment.py` (see Section 7).

If you want to use LangSmith's UI, you can create 4 separate evaluators. Here is the setup for the first one (Terminology). You will repeat this pattern for the other three.

### Setup Instructions

1. Go to **Evaluators** → **+ New Evaluator** → **LLM-as-a-Judge**
2. **Name:** `Judge - Terminology`
3. **Model:** `gpt-5.1`
4. **Variable Mapping:** Map `{{url}}` and `{{content}}` to your dataset inputs
5. **Prompt:** Use a focused version of the prompt that only asks for one score

### Prompt for "Judge - Terminology"

<div style="background-color: #2d2d2d; color: #f8f8f2; padding: 1em; border-radius: 4px; font-family: monospace; white-space: pre-wrap; font-size: 0.9em; line-height: 1.4;">You are an expert scientific evaluator. Grade the 'Generated Summary' based on the 'Source Article' (provided via URL) ONLY on the following criterion:

**(1) Simple Terminology**
Assess the clarity and accessibility of the vocabulary for a non-expert reader (college sophomore level).
* 1.0 (Excellent): Uses clear, accessible language throughout, avoiding or instantly defining jargon.
* 0.0 (Poor): Overloads the text with unexplained, complex scientific jargon.

**Source Article URL:** {{url}}
**Generated Summary:** {{content}}

Output ONLY a JSON object:
{ 
  "score": &lt;float 0.0-1.0&gt;, 
  "reasoning": "&lt;Brief justification&gt;" 
}</div>

**Repeat this for Concept, Methodology, and Balance**, changing only the criterion description in the prompt.

---

## 6. (Optional) Step 3: Run Alignment in LangSmith UI

**Note:** This approach is optional and has known limitations. The recommended approach is Section 7 below.

If using LangSmith's UI:

### Process

1. Open your **Judge - Terminology** evaluator
2. Click **"Align Evaluator"** (or "Test")
3. Select the dataset: `ds-human-summary-grades-split-01`
4. **Map Reference Output:** Select `human_terminology` as the Ground Truth reference key to compare against
5. **Run:** You will now see a side-by-side comparison of just the Terminology scores
6. **Iterate:** Tweak the prompt in the playground until the alignment score is high

### Repeat for Other Judges

Repeat for the other 3 judges, selecting the corresponding output key:
- **Judge - Concept** → `human_concept`
- **Judge - Methodology** → `human_methodology`
- **Judge - Balance** → `human_balance`

---

## 7. Alternative: Manual Alignment Evaluation

Due to LangSmith's limitation in handling multi-key alignment, you can use a custom Python script to manually evaluate all examples and generate an alignment report.

### Running the Alignment Script

The `scripts/run_alignment.py` script evaluates your dataset using a monolithic judge (all 4 rubrics at once) and compares the judge's scores against human ground truth.

**Prerequisites:**
```bash
# Make sure langchain-openai is installed
pip install langchain-openai

# Add your OpenAI API key to .env.local
# The file should contain:
# LANGCHAIN_API_KEY=your-langsmith-key
# OPENAI_API_KEY=your-openai-key
```

**Run the script:**
```bash
# Use the current/latest prompt
python scripts/run_alignment.py

# Use a specific prompt version
python scripts/run_alignment.py --prompt-version 1
python scripts/run_alignment.py --prompt-version 2
```

**What it does:**
1. Fetches all examples from `ds-human-summary-grades-split-01`
2. Runs the monolithic judge (gpt-5.1) on each summary
3. Extracts 4 scores from the judge's JSON output
4. Compares against human scores from the dataset
5. Calculates absolute differences for each rubric
6. Generates versioned reports in the `reports/` directory:
   - `reports/alignment_report_01.csv` (first run)
   - `reports/alignment_report_02.csv` (second run)
   - `reports/alignment_report.csv` (always the latest version)

### Output Files

All reports are saved in the `reports/` directory. Each run creates a new versioned file, plus updates the latest version:

**Versioned reports:**
- `reports/alignment_report_01.csv`
- `reports/alignment_report_02.csv`
- `reports/alignment_report_03.csv`
- etc.

**Latest report:**
- `reports/alignment_report.csv` (always contains the most recent evaluation)

Each CSV contains:
- **summary_id**, **url** - Example identifiers
- **human_score_terminology**, **judge_score_terminology**, **diff_terminology** - Terminology rubric comparison
- **human_score_concept**, **judge_score_concept**, **diff_concept** - Concept rubric comparison
- **human_score_methodology**, **judge_score_methodology**, **diff_methodology** - Methodology rubric comparison
- **human_score_balance**, **judge_score_balance**, **diff_balance** - Balance rubric comparison
- **mean_absolute_error** - Average error across all 4 rubrics
- **judge_reasoning** - The judge's chain-of-thought explanation

### Prompt Versioning and Iteration

Judge prompts are stored in the `prompts/` directory with version control:

**Directory structure:**
```
prompts/
├── judge_prompt.md           # Current/active prompt (latest version)
├── judge_prompt_v1.md        # Version 1 (archived)
├── judge_prompt_v2.md        # Version 2 (archived)
└── README.md                 # Versioning guide
```

**Creating and testing a new prompt version:**

1. **Create new version:**
   ```bash
   cp prompts/judge_prompt.md prompts/judge_prompt_v2.md
   # Edit judge_prompt_v2.md with your improvements
   ```

2. **Test the new version:**
   ```bash
   python scripts/run_alignment.py --prompt-version 2
   ```

3. **Compare results:**
   - Check `reports/alignment_report_XX.csv` for MAE improvements
   - Compare per-rubric scores to identify which changes helped

4. **Promote if better:**
   ```bash
   cp prompts/judge_prompt_v2.md prompts/judge_prompt.md
   ```

**Iteration workflow:**
1. **Identify weak rubrics:** Look at per-rubric MAE to see which criteria need improvement
2. **Analyze worst examples:** Review examples with highest MAE to understand systematic errors
3. **Create new prompt version:** Make targeted improvements to specific rubric descriptions
4. **Test new version:** Run evaluation with `--prompt-version N`
5. **Compare MAE:** Check if changes improved alignment
6. **Keep best version:** Promote successful prompts to `judge_prompt.md`
7. **Repeat:** Continue iterating until achieving acceptable alignment (e.g., MAE < 0.15 per rubric)

### Summary Statistics

The script automatically prints:
- **Overall MAE:** Mean absolute error across all rubrics and examples
- **Per-Rubric MAE:** Individual MAE for each of the 4 criteria
- **Best/Worst Examples:** Identifies best and worst aligned examples for review

This manual approach gives you complete control over the evaluation process and provides rich data for prompt engineering.

---

## 9. Final Output

Once your judge is calibrated through prompt iteration, you have a complete evaluation system ready for production.

### Using the Calibrated Judge

**For RFT/DPO Fine-tuning:**
- Use the final calibrated prompt (e.g., `prompts/judge_prompt_v5.md`) in your training pipeline
- The judge will generate consistent reward signals across all 4 rubrics
- Each evaluation provides detailed scores for all quality dimensions

**Deployment Options:**
1. **API Endpoint:** Deploy as a serverless function that accepts summary + article URL
2. **Batch Processing:** Process multiple summaries in parallel for efficiency
3. **Real-time Evaluation:** Integrate into your summary generation pipeline

---

## Summary

This tool provides a complete workflow for aligning an LLM-as-a-Judge:

**Key Components:**
- **Data Migration:** `migrate_data_split.py` uploads human grades to LangSmith
- **Prompt Versioning:** `prompts/` directory with version control
- **Alignment Evaluation:** `run_alignment.py` generates detailed comparison reports
- **Iteration Workflow:** Test → Analyze → Refine → Repeat

**Key Dataset:** `ds-human-summary-grades-split-01` with 4 output keys per example: `human_terminology`, `human_concept`, `human_methodology`, `human_balance`

**Target Alignment:** MAE < 0.15 per rubric indicates production-ready judge performance
