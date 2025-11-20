# 🔬 LLM Judge Alignment Tool

**LLM-as-a-Judge Calibration Using LangSmith**

The LLM Judge Alignment Tool helps you calibrate an LLM-as-a-Judge (the "Aligner") to accurately emulate human preferences for scientific summarization. This tool migrates your "golden set" of human-graded data from Supabase to LangSmith, where you can use LangSmith's platform to iterate on your judge prompt and measure alignment.

## 📋 What is the Aligner?

The **Aligner** is an LLM-as-a-Judge system that evaluates summaries through a human-defined rubric, breaking them down into constituent scores:

1. **Simple Terminology** - Clarity and accessibility of vocabulary
2. **Concept Explanation** - Ease of understanding the core scientific concept
3. **Methodology Explanation** - Quality of methods and approaches description
4. **Balanced & Engaging Details** - Flow, completeness, and overall impact

## 🎯 Overview

This repository contains tools for calibrating an LLM-as-a-Judge against human preferences:

### 1. Data Migration (`migrate_data_split.py`)
- Fetches human-graded summaries from your Supabase database
- Creates a LangSmith dataset with 4 separate output keys per example
- Each rubric score is stored independently for analysis

### 2. Alignment Evaluation (`run_alignment.py`)
- Runs your judge prompt against all dataset examples
- Compares judge scores vs. human scores for each rubric
- Generates detailed CSV reports with per-rubric MAE metrics
- Supports prompt versioning for systematic iteration

### 3. Prompt Iteration (`prompts/`)
- Version-controlled judge prompts in markdown
- Test different versions with `--prompt-version` flag
- Compare MAE improvements across iterations
- Promote best-performing prompts to production

**Why not use LangSmith's UI?** LangSmith's "Align Evaluator" doesn't support multi-key alignment (4 rubrics simultaneously). Our custom workflow provides complete visibility and control over the calibration process.

---

## 📌 Architecture Note

**The Pivot:** This tool was originally designed to leverage LangSmith's "Align Evaluator" UI. However, we discovered that UI doesn't support aligning against multiple output keys simultaneously (our 4 rubrics). 

We pivoted to a custom evaluation workflow using `run_alignment.py`. While we still use LangSmith to host the dataset (for data validation and potential future features), **the core alignment workflow runs entirely in Python**.

*Alternative:* You could skip LangSmith entirely and have `run_alignment.py` fetch directly from Supabase. LangSmith provides dataset versioning and a browsable UI, but isn't strictly required for the alignment workflow.

---

## 📊 Understanding Alignment Metrics

### Mean Absolute Error (MAE)

Our evaluation script calculates MAE between human and judge scores for each rubric:

- **MAE < 0.15**: Excellent alignment (ready for production)
- **MAE 0.15-0.25**: Good alignment (continue iterating)
- **MAE > 0.25**: Poor alignment (significant prompt changes needed)

**Example:** If human scores 0.8 and judge scores 0.9, the absolute error is 0.1. MAE averages these errors across all examples.

### Iteration Strategy

1. **Run baseline**: `python scripts/run_alignment.py` to get initial MAE
2. **Identify weak rubrics**: Check per-rubric MAE in the report
3. **Analyze failures**: Review examples with highest errors
4. **Update prompt**: Edit criteria or add examples (save as v2)
5. **Test changes**: `python scripts/run_alignment.py --prompt-version 2`
6. **Compare MAE**: Check if improvements reduced error
7. **Repeat**: Continue until MAE < 0.15 for all rubrics


## 📚 Documentation

- [Calibration Guide](docs/Calibrating%20the%20Aligner%20in%20LangSmith.md) - Detailed alignment workflow

## 🤝 Workflow Summary

```
┌─────────────────┐
│   Supabase DB   │  (Human-graded summaries)
└────────┬────────┘
         │
         │ Step 1: python scripts/migrate_data_split.py
         ▼
┌─────────────────┐
│   LangSmith     │  (Dataset with split output keys)
│   Dataset       │
└────────┬────────┘
         │
         │ Step 2: python scripts/run_alignment.py
         ▼
┌─────────────────┐
│  CSV Reports    │  (Per-rubric MAE analysis)
│  reports/       │
└────────┬────────┘
         │
         │ Step 3: Iterate
         │  1. Edit prompt (prompts/judge_prompt_v2.md)
         │  2. Re-run alignment (--prompt-version 2)
         │  3. Compare MAE improvements
         │  4. Repeat until MAE < 0.15
         ▼
┌─────────────────┐
│  Calibrated     │  (MAE < 0.15 on all rubrics)
│  LLM Judge      │
└─────────────────┘
```

## 📄 License

[Specify your license here]

---

Built with ❤️ for high schoolers.
