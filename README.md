# Bedtime Story Generator with Judge

This script creates a child friendly story for ages five to ten, runs an LLM judge to score quality, optionally refines once using judge tips or user feedback, and prints the final story with a short report.
Model: the starter OpenAI model is kept as gpt-3.5-turbo.

# Setup
# install deps
pip install -r requirements.txt

# Quick Start

# mac or linux
export OPENAI_API_KEY=your_key
python main.py 

# windows powershell
$env:OPENAI_API_KEY="your_key"
Run by using the commandpython main.py 

# What The Script Does

Storyteller creates a first draft with a clear beginning, middle, and end, using a gentle tone and simple words.

Judge returns a JSON report with scores for: overall, age_fit, kindness, plot, vocabulary, calm, and length plus short improvement tips

# Pass Bar

overall at least 8 and each category at least 7

If the pass bar is not met, the script refines once using the tips and re-judges.

Optionally, the user can provide feedback, which is applied in a final refine pass and re-judged.

The final story and report are printed.

# See diagram.txt for the flow.


# Notes On Safety And Tone

Storyteller avoids fear and violence.

Judge checks calmness, age fit, and vocabulary simplicity.

A small disallowed word scan can trigger one extra safety refine.

Refinement preserves user intent, names, and setting.

# Future Improvements

Unit tests with a stubbed model call

Flags to disable or allow multiple refine loops



