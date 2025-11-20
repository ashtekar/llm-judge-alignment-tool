# Judge Prompts Directory

This directory contains versioned prompts for the LLM-as-a-Judge evaluation system.

## File Structure

```
prompts/
├── judge_prompt.md           # Current/active prompt (always latest version)
├── judge_prompt_v1.md        # Version 1 (archived)
├── judge_prompt_v2.md        # Version 2 (archived)
└── judge_prompt_v3.md        # Version 3 (archived)
```

## Versioning System

### Creating a New Version

1. **Copy the current prompt:**
   ```bash
   cp prompts/judge_prompt.md prompts/judge_prompt_v2.md
   ```

2. **Update metadata** in the new version file:
   ```markdown
   **Version:** v2
   **Created:** 2025-11-21
   **Changes:** Improved clarity in terminology rubric
   ```

3. **Make your edits** to the new version file

4. **Test the new version:**
   ```bash
   python scripts/run_alignment.py --prompt-version 2
   ```

5. **If satisfied, promote to current:**
   ```bash
   cp prompts/judge_prompt_v2.md prompts/judge_prompt.md
   ```

### Using Specific Versions

Run alignment with a specific prompt version:
```bash
# Use version 1
python scripts/run_alignment.py --prompt-version 1

# Use version 2
python scripts/run_alignment.py --prompt-version 2

# Use current/latest (default)
python scripts/run_alignment.py
```

### Comparing Versions

To compare alignment results across different prompt versions:

1. Run with version 1: `python scripts/run_alignment.py --prompt-version 1`
   - Creates: `reports/alignment_report_01.csv`

2. Run with version 2: `python scripts/run_alignment.py --prompt-version 2`
   - Creates: `reports/alignment_report_02.csv`

3. Compare the MAE scores in both reports

## Prompt Metadata

Each prompt file should include:

- **Version**: Version number (v1, v2, v3, etc.)
- **Created**: Date created
- **Model**: Target LLM model (e.g., gpt-5.1)
- **Description**: Brief summary of changes or purpose
- **Changes** (for v2+): What was modified from previous version

## Best Practices

1. **Never delete old versions** - Keep them for comparison and rollback
2. **Document all changes** - Use clear descriptions in metadata
3. **Test before promoting** - Always test new versions before making them current
4. **Track performance** - Note MAE improvements in version descriptions
5. **Atomic changes** - Make one improvement per version for easier tracking

## Example Version History

```markdown
v1 (2025-11-20): Initial monolithic judge prompt
v2 (2025-11-21): Enhanced terminology rubric with specific examples
v3 (2025-11-22): Added emphasis on methodology novelty assessment
```

