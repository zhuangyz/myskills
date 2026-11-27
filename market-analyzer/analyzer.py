import datetime
import os
from config import KEYWORDS, REPORT_DIR

def run_analysis(temp_keywords=""):
    today = datetime.date.today().strftime("%Y-%m-%d")
    report_path = os.path.join(REPORT_DIR, f"{today}-market-report.md")
    
    print(f"Report will be generated at: {report_path}")
    return report_path

if __name__ == "__main__":
    run_analysis()
