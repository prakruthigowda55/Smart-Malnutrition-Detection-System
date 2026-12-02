"""Run this after setup_who.R to verify the WHO R packages and Python bridge."""
from who_zscore import compute_zscores

print("Under-five WHO test:")
print(compute_zscores("boys", 24, 12.0, 85.0, measure="H", oedema=False))
print("5-19 WHO test:")
print(compute_zscores("girls", 100, 30.0, 135.0, measure="H", oedema=False))
print("WHO bridge is responding. Compare test values with WHO Anthro/AnthroPlus before clinical or research use.")
