# Smart Malnutrition Detection System — Children + Adults

This version keeps the existing Streamlit login, dashboard, history, JSON storage and adult BMI cutoffs, and adds a WHO-based pediatric pathway.

## Age routing

- **0–59 completed months:** WHO Child Growth Standards (WHO 2006), calculated by the WHO-maintained R package `anthro`.
- **60–228 completed months:** WHO 2007 Growth Reference (5–19 years), calculated by the WHO-maintained R package `anthroplus`.
- **229 months and above:** existing adult BMI rules and optional Asian/Indian adult cutoffs are retained.

The 228-month boundary is assigned to the WHO 5–19 reference because WHO AnthroPlus supports 60–228 months inclusive. Adult BMI calculations start at 229 months in this version so the full WHO 5–19 reference interval is not discarded. The adult thresholds and adult advice text are unchanged.

## 1. Project files

```text
Smart_Malnutrition_Updated/
├── app.py
├── nutrition.py
├── who_zscore.py
├── ml_predict.py
├── store.py
├── train_model.py                 # adult ML model
├── train_child_model.py           # optional pediatric ML model
├── setup_who.R                    # installs official WHO-maintained R packages
├── check_who_setup.py
├── requirements.txt
├── nutrition_model.joblib         # created by adult training (not included)
├── models/
│   └── child_nutrition_model.joblib # created by child training (not included)
├── data/
│   ├── who/                       # no manual LMS CSV files required
│   └── nutrition/
│       ├── adult_nutrition_original.csv
│       └── child_nutrition_template.csv
└── app_data/                      # users/history JSON created automatically
```

## 2. WHO data preparation — important

This implementation deliberately does **not** ask you to rename arbitrary WHO Excel tables to LMS CSVs. It uses the reference calculations and reference data packaged by the WHO-maintained R packages:

- `anthro`: WHO Child Growth Standards for children under five.
- `anthroplus`: WHO 2007 reference for school-age children and adolescents.

The packages are installed locally and their reference data are used by the calculation functions. Therefore `data/who/` can remain empty; there are no hand-converted reference CSVs to place there.

Official documentation:

- WHO Child Growth Standards: https://www.who.int/tools/child-growth-standards
- WHO Anthro software and R package: https://www.who.int/tools/child-growth-standards/software
- WHO 5–19 growth reference: https://www.who.int/tools/growth-reference-data-for-5to19-years
- WHO BMI-for-age thresholds: https://www.who.int/tools/growth-reference-data-for-5to19-years/indicators/bmi-for-age/
- WHO height-for-age reference: https://www.who.int/tools/growth-reference-data-for-5to19-years/indicators/height-for-age/
- WHO weight-for-length/height: https://www.who.int/tools/child-growth-standards/standards/weight-for-length-height

### Install the WHO calculation packages

1. Install R for Windows from https://cran.r-project.org/bin/windows/base/ if it is not already installed.
2. Make sure `Rscript.exe` is on the Windows PATH. Open a new terminal and run:

```powershell
Rscript --version
```

3. From the project folder run:

```powershell
Rscript setup_who.R
```

4. Verify both reference engines:

```powershell
python check_who_setup.py
```

If Windows cannot find `Rscript`, add the R installation `bin` folder to PATH (for example `C:\Program Files\R\R-4.6.1\bin`) and reopen VS Code/terminal.

## 3. Python environment and run

Use Python 3.11 or another version supported by the installed scikit-learn release.

```powershell
cd path\to\Smart_Malnutrition_Updated
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
Rscript setup_who.R
python check_who_setup.py
streamlit run app.py
```

The app opens in the browser. The original demo login remains:

- Username: `admin`
- Password: `admin123`

Change the default credentials before exposing the app to other users. The included JSON store is a local demonstration store, not a hardened production identity system.

## 4. How the child assessment works

### Under five (0–59 months)

The app obtains:
- WAZ: weight-for-age z-score
- HAZ: length/height-for-age z-score
- WHZ: weight-for-length/height z-score

For under 24 months the measurement should be recumbent length; from 24 months use standing height. The WHO `anthro` package supports the 0.7 cm correction when the measurement position does not match the age, but this UI asks the operator to select the correct measurement type.

### 5–19 years (60–228 months)

The app obtains:
- BAZ: BMI-for-age z-score
- HAZ: height-for-age z-score
- WAZ where the WHO reference defines it (up to 10 years)

WHO BMI-for-age interpretation used:
- Severe thinness: below -3 SD
- Thinness: below -2 SD
- Overweight: above +1 SD
- Obesity: above +2 SD

Height-for-age is displayed as a separate growth indicator. The app does not treat adult BMI cutoffs as a substitute for pediatric BMI-for-age.

### Adults (229 months+)

Adult BMI thresholds, adult advice and optional Asian/Indian cutoffs from the previous project remain unchanged.

## 5. ML model: keep pediatric and adult models separate

The WHO calculation is the primary result. ML is an optional second view and must never override the WHO result.

### Adult model

The uploaded adult dataset is stored at:

`data/nutrition/adult_nutrition_original.csv`

Train the adult model:

```powershell
python train_model.py data/nutrition/adult_nutrition_original.csv
```

It creates `nutrition_model.joblib` in the project root. The CSV provided in the earlier project is an adult BMI dataset and is not pediatric data.

### Child model

`data/nutrition/child_nutrition_template.csv` shows the required columns:

```csv
age_months,sex,height_cm,weight_kg,category
```

Allowed `sex` values: `boys` / `girls` (or `male` / `female`). Allowed `category` values: `Normal`, `Undernutrition`, `Overnutrition`.

Prepare a real, appropriately consented and de-identified pediatric dataset with clinically/WHO-derived labels. Do not copy adult rows into this file, and do not invent measurements or labels. You need at least 30 usable rows and at least two classes to run the training script; considerably more balanced data is required for a meaningful model.

Train:

```powershell
python train_child_model.py data/nutrition/child_nutrition.csv
```

The output is:

`models/child_nutrition_model.joblib`

If the child model is absent, the WHO child assessment still works and the UI explains that no pediatric ML model has been trained.

## 6. Important clinical and research limitations

- This is an educational screening prototype, not a diagnostic or treatment device.
- Confirm measurements, dates of birth, sex reference selection, oedema and clinical condition with a qualified health professional.
- Bilateral pitting oedema is flagged for urgent assessment; weight-based z-scores are not interpreted when oedema is present.
- A single measurement is not a growth trajectory. Repeated measurements and clinical context matter.
- For under-five screening, this prototype presents WAZ/HAZ/WHZ. A full clinical assessment may also require MUAC, oedema examination, feeding history, illness assessment and referral protocols.
- Do not use the model for real patient decisions without validation, clinical governance, privacy controls and review by pediatric nutrition professionals.

## 7. Common errors

**`Rscript was not found`**: install R, add its `bin` folder to PATH and reopen the terminal.

**`there is no package called 'anthro'` or `anthroplus`**: run `Rscript setup_who.R` again while connected to the internet.

**WHO z-score is missing/NA**: check age, sex, weight, height and measurement type. WHO 5–19 weight-for-age is only defined through 10 years; BMI-for-age and height-for-age cover the wider age range.

**No child ML model found**: expected until you supply a valid labeled pediatric CSV and train `train_child_model.py`.
