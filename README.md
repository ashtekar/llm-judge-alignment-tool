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

This tool calibrates an LLM-as-a-Judge to match human scoring on scientific summaries across 4 rubrics. We migrate human-graded data from Supabase to LangSmith, run systematic alignment evaluations using custom Python scripts, and track MAE, QWK, and confusion matrices per rubric. Through iterative prompt engineering (v1-v4), checklist-based evaluation frameworks, and fine-tuning experiments, we found that **structured prompts with explicit checkpoints outperform model fine-tuning** for alignment. The workflow supports prompt versioning, generates detailed CSV reports, and targets MAE < 0.15 and QWK > 0.80 for production readiness.

---

## 📌 Technical Product Note

**Why custom Python?** LangSmith's "Align Evaluator" UI doesn't support multi-key alignment (our 4 rubrics). We use LangSmith for dataset hosting but run all evaluation in Python via `run_alignment.py`. You could skip LangSmith entirely and fetch directly from Supabase.

---

## 📊 Understanding Alignment Metrics

We track three key metrics per rubric:

**1. Mean Absolute Error (MAE)**
- Primary metric for alignment quality
- Target: MAE < 0.15 for production readiness
- Acceptable: 0.15-0.25 (continue iteration)

**2. Quadratic Weighted Kappa (QWK)**
- Inter-rater agreement metric
- Penalizes larger disagreements more heavily than MAE
- Target: QWK > 0.80

**3. Confusion Matrix**
- Per-rubric matrix showing distribution of (human_score, judge_score) pairs
- Reveals systematic bias patterns (e.g., judge consistently scoring higher/lower)
- Helps identify which score ranges need prompt refinement

### Iteration Strategy

1. **Run baseline**: `python scripts/run_alignment.py` to get initial MAE
2. **Identify weak rubrics**: Check per-rubric MAE in the report
3. **Analyze failures**: Review examples with highest errors
4. **Update prompt**: Edit criteria or add examples (save as v2)
5. **Test changes**: `python scripts/run_alignment.py --prompt-version 2`
6. **Compare MAE**: Check if improvements reduced error
7. **Repeat**: Continue until MAE < 0.15 & QWK > 0.80 for all rubrics

## 🔄 Recent Explorations & Learnings

(1) **Prompt Engineering (v1→v4):** Iterated through multiple prompt versions with v3 undergoing 8 test cycles. Evolved from simple numeric scoring to structured evaluation frameworks. Small changes in rubric presentation meaningfully shift judge behavior.

(2) **Checklist-Based Evaluation:** Introduced yes/no checkpoints for each rubric criterion. Made judge reasoning more interpretable and helped pinpoint exactly where alignment breaks down.

(3) **Fine-Tuning Experiment:** Tested whether model fine-tuning could beat prompt engineering. Result: **fine-tuned models showed degraded performance** (scores collapsed to 0-1 ranges). Fine-tuning on limited data caused overfitting; **prompt engineering proved far more effective**.

(4) **Data Enrichment:** Built automated scraping infrastructure to expand the dataset with diverse scientific summaries.

**Next:** Continue checklist-based prompt refinement, explore ensemble strategies, and test few-shot exemplars to push below MAE 0.15 and above QWK 0.80 consistently.


## 📚 Documentation

- [Calibration Guide](docs/Calibrating%20the%20Aligner%20in%20LangSmith.md) - Detailed alignment workflow



## 📄 License

Ask before you fork :)

---

Built with ❤️ for high schoolers.
