import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


class DataPipeline: 
    """ A reusable data processing pipeline"""
    
    EXPECTED_COLUMNS = [
        "employee_id", "name", "department", "office_location", "salary",
        "years_experience", "satisfaction_score", "survey_date", "comments",
    ]
    DEPARTMENTS = {
        "eng": "Engineering", "engineering": "Engineering",
        "fin": "Finance", "finance": "Finance", "mktg": "Marketing", "marketing": "Marketing",
        "hr": "HR", "h.r.": "HR", "human resources": "HR", "sales": "Sales", 
    }
    LOCATIONS = {
        "new york": "New York", "nyc": "New York", "chicago": "Chicago",
        "chi": "Chicago", "seattle": "Seattle", "sea": "Seattle", "austin": "Austin",
        "austin, tx": "Austin", "atx": "Austin", "remote": "Remote", "work from home":
        "Remote",
    }
    SCORE_RANGE =(1, 10)
    MAX_EXPERIENCE = 50
    
    def __init__(self, filepath):
        self.filepath = filepath 
        self.df = pd.DataFrame()
        self.raw_shape = (0, 0)
        self.cleaning_log = []
        self.missing_strategy = {}
        self.cleaning_summary = ""
        self._cleaned = False
        self.summary = {}
        self._load()
        
    def _load(self):
        """Read CSV as txt (fixed in clean() reporting problems)"""
        try:
            try:
                self.df = pd.read_csv(self.filepath, dtype=str)
            except UnicodeDecodeError:
                print("WARNING: file is not UTF-8; retrying with latin-1 encoding.")
                self.df = pd.read_csv(self.filepath, dtype=str, encoding="latin-1")
            self.raw_shape = self.df.shape
            print(f"Loaded {self.raw_shape[0]} rows and {self.raw_shape[1]} columns "
                  f"from '{self.filepath}'.")
            if self.df.empty:
                print("WARNING: the file has a header but no data rows.")
        except FileNotFoundError:
            print(f"ERROR: file '{self.filepath}' was not found"
                  f"Check the path (current folder: {os.getcwd()})")
        except pd.errors.EmptyDataError:
            print(f"ERROR: '{self.filepath}' is empty.")
        except PermissionError:
            print(f"ERROR: no permission to read '{self.filepath}'. Is it open in another program?")
        except Exception as exc:
            print(f"ERROR: could not read '{self.filepath}': {exc}")
            
    # ----------------- Clean
    def clean(self):
        """Run all cleaning steps. Returns self for chaining."""
        if self.df.empty:
            print("nothing to clean: no data was loaded.")
            return self
        
        df = self.df.copy()
        df.columns = df.columns.str.strip().str.lower()
        for col in df.columns:
            df[col] = df[col].str.strip().replace("", np.nan)
            
        #Unexpected structure: add any missing expected column so later steps still run
        for col in self.EXPECTED_COLUMNS:
            if col not in df.columns:
                print(f"WARNING: column '{col}' not found; continuing without its data.")
                if col == "employee_id":
                    df[col] = pd.Series(range(1, len(df) + 1), index=df.index).astype(str)
                else:
                    df[col] = pd.Series([pd.NA] * len(df), index=df.index, dtype="string")
                    
        missing_fixed = 0               # genuinely blank values we filled
        invalid_fixed = 0               # bad values we corrected or replaced
        made_na = {"salary": 0, "years_experience": 0, "satisfaction_score": 0}     
        
        # 1. Remove duplicates based on employee_id (keep first)
        no_id = int(df["employee_id"].isna().sum())
        df = df.dropna(subset=["employee_id"])
        before = len(df)
        df = df.drop_duplicates(subset="employee_id", keep="first")
        duplicates = before - len(df)
        df["employee_id"] = pd.to_numeric(df["employee_id"], errors="coerce") 
        
        # 2. Standardize text columns (whitespace + consistant casing)
        missing_fixed += int(df["name"].isna().sum())
        df["name"] = df["name"].str.split().str.join(" ").str.title().fillna("Unknown")
        
        # 3 & 4. Normalize department names and office locations
        for col, mapping in[("department", self.DEPARTMENTS),
                            ("office_location", self.LOCATIONS)]:
            blank = int(df[col].isna().sum())      
            mapped = df[col].str.lower().map(mapping)
            unmapped = int(mapped.isna().sum()) - blank
            if unmapped:
                print(f"WARNING: {unmapped} unrecognized {col} value(s) set to 'Unknown'.")
            df[col] = mapped.fillna("Unknown")
            missing_fixed += blank
            invalid_fixed += unmapped 
            
        # 5. Salary -> numeric (removed $ and commas, non-numeric becomes missing)
        try:
            before_na = int(df["salary"].isna().sum())
            df["salary"] = pd.to_numeric(
                df["salary"].str.replace(r"[$,]","", regex=True), errors="coerce")
            made_na["salary"] = int(df["salary"].isna().sum()) - before_na
            invalid_fixed += made_na["salary"]
            negative = int((df["salary"] < 0).sum())
            df["salary"] = df["salary"].abs()           # negative salary = sign error
            invalid_fixed += negative
        except Exception as exc:
            print(f"WARNING: could not convert salary to numbers ({exc}); setting it to missing.")
            df["salary"] = np.nan
            
        # OTher numeric columns
        for col in ["years_experience", "satisfaction_score"]:
            try:
                before_na = int(df[col].isna().sum())
                df[col] = pd.to_numeric(df[col], errors="coerce")
                made_na[col] = int(df[col].isna().sum()) - before_na
                invalid_fixed += made_na[col]
            except Exception as exc:
                print(f"WARNING: could not vencert {col} to numbers ({exc}); setting it to missing.")
                df[col] = np.nan
            
        # 6. Survey date -> datetime (YYYY-MM-DD, MM/DD/YYYY, DD-MM-YYYY)
        try:
            d = df["survey_date"]
            parsed = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
            iso = d.str.match(r"^\d{4}-\d{2}-\d{2}$", na=False)
            slash = d.str.contains("/", na=False)
            dash = d.str.match(r"^\d{2}-\d{2}-\d{4}$", na=False)
            parsed[iso] = pd.to_datetime(d[iso], format="%Y-%m-%d", errors="coerce")
            parsed[slash] = pd.to_datetime(d[slash], format="%m/%d/%Y", errors="coerce")
            parsed[dash] = pd.to_datetime(d[dash], format="%d-%m-%Y", errors="coerce")
            unparseable = int(parsed.isna().sum()) - int(d.isna().sum())
            if unparseable:
                print(f"WARNING: {unparseable} survey_date value(s) could not be parsed.")
            invalid_fixed += unparseable
            df["survey_date"] = parsed
        except Exception as exc:
            print(f"WARNING: could not parse survey_date ({exc}); leaving it blank.")
            df["survey_date"] = pd.NaT
            
        # 8. Invalid values -> missing (then filled below)
        lo, hi = self.SCORE_RANGE
        bad_exp = (df["years_experience"] < 0) | (df["years_experience"] > self.MAX_EXPERIENCE)
        bad_score = df["satisfaction_score"].notna() & ~df["satisfaction_score"].between(lo, hi)
        invalid_fixed += int(bad_exp.sum()) + int(bad_score.sum())
        made_na["years_experience"] += int(bad_exp.sum())
        made_na["satisfaction_score"] += int(bad_score.sum())
        df.loc[bad_exp, "years_experience"] = np.nan
        df.loc[bad_score, "satisfaction_score"] = np.nan 
        
        # 7. Missing values (stategy per column)
        missing_fixed += int(df["comments"].isna().sum())
        df["comments"] = df["comments"].fillna("No comment")
        for col in ["salary", "years_experience", "satisfaction_score"]:
            n_na = int(df[col].isna().sum())
            df[col] = df[col].fillna(df.groupby("department")[col].transform("median"))
            df[col] = df[col].fillna(df[col].median())
            missing_fixed += n_na - made_na[col]
        for col in ["years_experience", "satisfaction_score"]:
            if df[col].notna().all():
                df[col] = df[col].round().astype(int)
                
        self.missing_strategy = {
            "employee_id": "row dropped if missing",
            "name": "filled with 'Unknown'",
            "department": "filled with 'Unknown'",
            "office_location": "filled with 'Unknown'",
            "salary": "filled with department median",
            "years_experience": "filled with department median",
            "satisfaction_score": "filled with department median",
            "survey_date": "left blank (no sensible estimate)",
            "comments": "filled with 'No comment'",
        }
        
        self.cleaning_summary = (
            f"Removed {duplicates + no_id} duplicates, fixed {missing_fixed} missing values, "
            f"corrected {invalid_fixed} invalid values "
            f"(negative salaries made positive, experience outside 0-{self.MAX_EXPERIENCE} "
            f"and satisfaction outside {lo}-{hi} replaced, unrecognized labels set to 'Unknown')."
        )
        self.cleaning_log = [self.cleaning_summary] + [
            f"Missing {c}: {s}" for c, s in self.missing_strategy.items()]
        print(self.cleaning_summary)
        
        self.df = df.reset_index(drop=True)
        self._cleaned = True
        return self
    
    # ----- Analyze -----
    def analyze(self):
        """Perfrom analysis and return a summart dictionary."""
        if not self._cleaned:
            self.clean()
        if not self._cleaned or self.df.empty:
            print("Nothing to analyze: no cleaned data available.")
            return {} 
        df = self.df
        
        def safe(label, fn):
            try:
                return fn()
            except Exception as exc:
                print(f"WARNING: could not compute '{label}': {exc}")
                return None
            
        num = ["salary", "years_experience", "satisfaction_score"]
        
        def outliers():
            q1, q3 = df["salary"].quantile([0.25, 0.75])
            iqr = q3 - q1
            return int(((df["salary"] < q1 - 1.5 * iqr) | (df["salary"] > q3 + 1.5 * iqr)).sum())
            
        def insights():
            remote = df["office_location"] == "Remote"
            return {
                "salary_satisfaction_correlation": round(float(df["salary"].corr(df["satisfaction_score"])), 3),
                "avg_satisfaction_remote_vs_in_office": {
                    "Remote": round(float(df.loc[remote, "satisfaction_score"].mean()), 2),
                    "In office": round(float(df.loc[~remote, "satisfaction_score"].mean()), 2),
                },
                "pct_requesting_remote_flexibility": round(float(df["comments"].str.contains("remote flexibility").mean() * 100), 1),
                "pct_dissatisfied_(score<=3)": round(float((df["satisfaction_score"] <=3).mean() *100), 1),
            }  
        self.summary = {
            "raw_shape": self.raw_shape,
            "clean_shape": df.shape,
            "cleaning_log": self.cleaning_log,
            "statistics": safe("statistics", lambda: df[num].describe().round(2).to_dict()),
            "avg_salary_by_department": safe("avg salary by department",
                                             lambda: df.groupby("department")["salary"].mean().round(2).to_dict()),
            "avg_satisfaction_by_department": safe("avg satisfaction by department",
                                                   lambda: df.groupby("department")["satisfaction_score"].mean().round(2).to_dict()),
            "avg_satisfaction_by_office": safe("avg satisfaction by office",
                                               lambda: df.groupby("office_location")["satisfaction_score"].mean().round(2).to_dict()),
            "headcount_by_office": safe("headcount by office",
                                        lambda: df["office_location"].value_counts().to_dict()),
            "experience_salary_correlation": safe("experience/salary correlation",
                                                  lambda: round(float(df["years_experience"].corr(df["salary"])), 3)),
            "correlations": safe("correlation matrix", lambda: df[num].corr().round(3).to_dict()),
            "additional_insights": safe("additional insights", insights),
            "top_comments": safe("comment counts", lambda: df["comments"].value_counts().to_dict()),
            "responses_by_year": safe("responses by year",
                                      lambda: {int(y): int(n) for y, n in
                                               df["survey_date"].dt.year.value_counts().sort_index().items()}),
            "salary_outliers": safe("salary outliers", outliers),
        }
        return self.summary 
    
    # ---- Visualize ----
    def visualize(self, output_path="output/charts.png"):
        """Generate and save visualizations. Returns the saved path (or None on failure)."""
        if not self._cleaned:
            self.clean()
        if not self._cleaned or self.df.empty:
            print("Nothing to visualize: no cleaned data available.")
            return None
        df = self.df
        
        def avg_salary(ax):
            df.groupby("department")["salary"].mean().sort_values().plot.barh(ax=ax)
            ax.set_title("Average Salary by Department"); ax.set_xlabel("Salary ($)")
            
        def sat_hist(ax):
            ax.hist(df["satisfaction_score"].dropna(), bins=range(1, 12), align="left", edgecolor="white")
            ax.set_title("Satisfaction Score Distribution")
            ax.set_xlabel("Score"); ax.set_ylabel("Employees")
            
        def scatter(ax):
            ax.scatter(df["years_experience"], df["salary"], alpha=0.6)
            ax.set_title("Salary vs. Years of Experience")
            ax.set_xlabel("Years of experience"); ax.set_ylabel("Salary ($)")
            
        def sat_dept(ax):
            df.groupby("department")["satisfaction_score"].mean().sort_values().plot.barh(ax=ax)
            ax.set_title("Average Satisfaction by Department"); ax.set_xlabel("Score")
            
        def headcount(ax):
            df["office_location"].value_counts().plot.bar(ax=ax)
            ax.set_title("Headcount by Office"); ax.tick_params(axis="x", rotation=30)
            
        def comments(ax):
            df["comments"].value_counts().sort_values().plot.barh(ax=ax)
            ax.set_title("Survey Comments")
            
        charts = [avg_salary, sat_hist, scatter, sat_dept, headcount, comments]
        fig, axes = plt.subplots(2, 3, figsize=(17, 9))
        for ax, draw in zip(axes.ravel(), charts):
            try:
                draw(ax)
            except Exception as exc:
                print(f"WARNING: chart '{draw.__name__}' could not be drawn: {exc}")
                ax.text(0.5, 0.5, "Chart unavailable", ha="center", va="center")
                ax.set_axis_off()
        fig.tight_layout()
        try:
            self._ensure_dir(output_path)
            fig.savefig(output_path, dpi=150)
            print(f"Saved charts to '{output_path}'.")
        except OSError as exc:
            print(f"ERROR: could not save charts to '{output_path}': {exc}")
            output_path = None
        finally: 
            plt.close(fig)
        return output_path 
    
    # ---- Export ----
    def export(self, output_path="output/clean_data.csv"):
        """Export the cleaned data to new CSV file. Returns the path (None on Failure)."""
        if not self._cleaned:
            self.clean()
        if not self._cleaned or self.df.empty:
            print("Nothing to export: no cleaned data available.")
            return None
        try:
            self._ensure_dir(output_path)
            self.df.to_csv(output_path, index=False)
            print(f"Saved cleaned data to '{output_path}'.")
            return output_path
        except PermissionError:
            print(f"ERROR: no permission to write '{output_path}'. Close it, if it's open in Excel.")
        except OSError as exc:
            print(f"ERROR: could not write '{output_path}': {exc}")
        return None 
    
    # ---- Run ----
    def run(self):
        """Execute the full pipeline: clean -> analyze -> visualize -> export.
        
        Returns the analysis summary dictionary ({} if nothing could be processed)."""
        if self.df.empty:
            print("Pipeline stopped: there is no data to process.")
            return {}
        results = {}
        for name, step in [("clean", self.clean), ("analyze", self.analyze),
                           ("visualize", self.visualize), ("export", self.export)]:
            try:
                out = step()
                if name == "analyze":
                    results = out or {}
            except Exception as exc:    # the last line of defence: never crash whole run
                print(f"ERROR: step '{name}' failed unexpectedly: {exc}")
        return results 
    
    @staticmethod
    def _ensure_dir(path):
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)
            
        