# final project
import os
from pipeline import DataPipeline

# Looks in data/ first, then in current folder
path = "data/messy_employee_survey.csv"
if not os.path.exists(path):
    path = "messy_employee_survey.csv"
    
pipeline = DataPipeline(path)
results = pipeline.run()

print("\n=== Analysis Results ===")
for key, value in results.items():
    print(f"{key}: {value}")
