
# Smart Malnutrition Detection System

## Project Overview
The Smart Malnutrition Detection System is a Streamlit-based application that screens nutritional status using a person’s age, sex, height, and weight. It classifies the result as **Normal, Undernutrition, or Overnutrition** and provides a brief recommendation.

## How It Works
The system selects the assessment method based on age:

- **0–59 months:** WHO Child Growth Standards
- **60–228 months:** WHO 5–19 Years Growth Reference
- **229 months and above:** Adult BMI cutoffs, with optional Asian/Indian thresholds

WHO-based calculations provide the primary result. Optional machine-learning models can provide additional analysis, but they do not replace or override the WHO result.

## Main Features
- Login and dashboard
- Age-appropriate nutritional screening
- Nutritional status, severity, and recommendations
- Assessment history stored locally in JSON
- Optional separate ML models for adults and children

## Technologies Used
Python, Streamlit, R, WHO `anthro` and `anthroplus` packages, and scikit-learn.

## How to Run
1. Install Python and R.
2. Install the Python packages:
   ```bash
   pip install -r requirements.txt
   ```
3. Install the WHO reference packages:
   ```bash
   Rscript setup_who.R
   ```
4. Check the setup:
   ```bash
   python check_who_setup.py
   ```
5. Start the application:
   ```bash
   streamlit run app.py
   ```

## Important Note
This project is an educational screening prototype, not a medical diagnosis tool. Results should be reviewed by a qualified health professional before making health-related decisions.
