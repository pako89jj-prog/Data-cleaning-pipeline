# Data-cleaning-pipeline
Final Project Data Cleaning Pipeline
A reusable Python pipeline that cleans, analyzes, visualizes, and exports a messy employee survey dataset. It is built around a single DataPipeline class so the same steps can be run on any CSV with the same columns.

---What it does---

Given messy_employee_survey.csv (200 rows, 9 columns), the pipeline:

1. Loads the CSV and reports any file problems clearly.
2. Cleans the data: removes duplicates, standardizes text, normalizes departments and offices, converts salary and dates, fixes invalid values, and fills missing values.
3. Analyzes the cleaned data and returns a summary dictionary.
4. Visualizes the results as six charts in one image.
5. Exports the cleaned data to a new CSV.

---How to Run---
1. Install the dependencies: 
  pip install pandas matplotlib
2. From Project folder run main_clean.py

The Terminal will run a cleaning summary, followed by the analysis results. The clean CSV 
  and charts will be saved under output/

---The DataPipeline class---
__init__(filepath) -Loads the CSV as txt, handles missing, empty, unreadable, or wrongly encoded files.
clean() -Runs all the cleaning steps and returns "self" for chaining. Prints a cleaning summary.
analyze() -Calculates the required statistics and returns summary dictionary.
visualize(output_path) -Saves the 6-panel chart to output/charts.png
export(output_path) -Saves the cleaned data to output/clean_data.csv
run() -Runs clean, analyze, visualize, and export in order; returns the analysis dictionary.

---Cleaning steps and decisions---
Problem in raw data	How it is handled
Repeated employee_id values	Keep the first row for each ID and drop the rest (10 rows removed).
Extra spaces and inconsistent casing in names	Trim whitespace, collapse repeated spaces, convert to Title Case.
Department variants (Eng, ENGINEERING, Mktg, H.R., Human Resources, ...)	Mapped to five names: Engineering, Finance, Marketing, HR, Sales.
Office variants (NYC, new york, CHI, ATX, Austin, TX, Work From Home, ...)	Mapped to five names: New York, Chicago, Seattle, Austin, Remote.
Salary stored as text ($87,122.30)	Remove $ and commas with a regular expression, then convert to a number. Non-numeric text becomes missing.
Negative salaries	Treated as sign errors and made positive.
years_experience below 0 or above 50	Treated as invalid and replaced (see missing values below).
satisfaction_score outside 1-10	Treated as invalid and replaced (see missing values below).
Three date formats in survey_date	YYYY-MM-DD, MM/DD/YYYY (slashes), and DD-MM-YYYY (dashes) are each parsed and converted to datetime.

---Missing-value strategy (per column)---
Column	Strategy	Why
employee_id	Drop the row	A record without an ID cannot be identified or de-duplicated.
name, department, office_location	Fill with "Unknown"	Keeps the row without inventing a value.
salary, years_experience, satisfaction_score	Fill with the median of the employee's department	Keeps rows that are otherwise good. The median is not pulled around by extreme values, and pay varies by department.
survey_date	Leave blank	There is no sensible estimate for a date.
comments	Fill with "No comment"	A blank comment means the person left none.

Results

Cleaning the provided dataset gave:

Rows: 200 raw, 190 after cleaning (10 duplicates removed), 9 columns.
Missing values filled: 71. Invalid values corrected: 23.

---Analysis highlights---

Measure	Result
Average salary by department	HR $102,781, Marketing $102,320, Sales $99,961, Engineering $97,955, Finance $88,315
Average satisfaction by department	Marketing 6.39, HR 5.80, Engineering 5.63, Finance 5.49, Sales 4.77
Headcount by office	Austin 50, Seattle 42, Remote 38, New York 36, Chicago 24
Correlation: experience vs. salary	0.016 (essentially none)

---Additional insights---

Remote workers are less satisfied. Average satisfaction is 4.87 for remote employees vs. 5.88 for in-office employees, and about 14% of comments ask for more remote flexibility.
Satisfaction is not tied to pay. The correlation between salary and satisfaction is -0.002.
About 26% of employees are dissatisfied (score of 3 or lower).
Responses are evenly split between 2023 (95) and 2024 (95).

---Visualizations---

output/charts.png contains six charts:

Average salary by department (bar)
Satisfaction score distribution (histogram)
Salary vs. years of experience (scatter)
Average satisfaction by department (bar)
Headcount by office (bar)
Survey comment counts (bar)

---Error handling---

The pipeline is designed not to crash on unexpected data and prints a helpful message instead:

Missing, empty, or unreadable file: clear error message, the run stops cleanly and returns an empty result.
Wrong text encoding: retries with latin-1.
Missing columns: warns about each one and continues with the rest.
Non-numeric salary or unparseable dates: counted as invalid and handled, with a warning.
Unrecognized department or office labels: set to "Unknown" with a warning.
A chart or metric that fails: reported, and the rest of the run still completes.
Output file cannot be written (for example, open in Excel): message explains the problem.


---Debugging log---

Problems found while building and testing, and how each was resolved:

Symptom	Cause	Fix
'DataFrame' object has no attribute 'empyt'	Misspelled .empty	Corrected the attribute name.
KeyError: 'emplyoee_id' in clean()	Misspelled column name	Corrected the name to employee_id.
'set' object is not callable	Missing values in the department and office dictionaries turned them into sets, which .map() tried to call	Gave every key a value, so each entry is "key": "value".
cannot access local variable 'misisng_fixed'	Misspelled counter variable	Renamed to missing_fixed throughout.
Salary average was nan for every department	A comma instead of a period (.isna(),sum()) caused the salary conversion to fail and every salary to be set to missing	Corrected to .isna().sum(); salary statistics then showed 190 valid values.
Headcount chart showed "Chart unavailable"	Misspelled column name office_loaction	Corrected to office_location; all six charts drew.
Can only use .dt accessor with datetimelike values	Dates were stored in a misspelled column, so survey_date was never converted	Corrected the column name; responses_by_year worked and the output had 9 columns again.

---Techniques used---
OOP: a single DataPipeline class with separate methods for each stage.
Regular expressions: stripping $ and commas from salary, and detecting each date format.
Functional patterns: dictionary .map() for normalizing labels, and small helper functions and lambdas for safely computing each analysis result.
pandas: grouping, aggregation, median fills, correlations, and datetime parsing.
matplotlib: a six-panel figure saved to a file.


---Limitations---
Filling missing values with department medians slightly reduces the natural spread in the data.
Keeping only the first row for each employee_id assumes repeated IDs are duplicates. If they are actually different employees, the duplicate step should be changed.
Ambiguous dates such as 07-09-2023 rely on the format rules above.
