#!/bin/bash
# Auto-update script for stock-analysis
# Runs the pipeline, commits new charts, pushes to GitHub

set -e
cd /Users/wuqqi/stock-analysis
export PATH="/opt/homebrew/bin:/Users/wuqqi/miniconda3/bin:$PATH"

echo "=== Stock Analysis Auto-Update: $(date '+%Y-%m-%d %H:%M') ==="

# Ensure MySQL is running
mysql.server start 2>/dev/null || true

# Run the pipeline
/Users/wuqqi/miniconda3/bin/python3 main.py

# Stage chart files and any code changes
git add output/charts/*.png output/charts/*.html -f
git add -A

# Only commit if there are changes
if git diff --cached --quiet; then
    echo "No changes to commit."
else
    git commit -m "auto: daily data refresh $(date '+%Y-%m-%d')"
    git push origin main
    echo "Pushed to GitHub."
fi

echo "=== Update complete: $(date '+%Y-%m-%d %H:%M') ==="
