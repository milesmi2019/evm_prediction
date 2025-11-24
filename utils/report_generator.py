import json
from pathlib import Path
from datetime import datetime


class ReportGenerator:
    def __init__(self):
        self.report_dir = "devops_reports"
        Path(self.report_dir).mkdir(exist_ok=True)
        self.report_path = f"{self.report_dir}/test_report_{datetime.now().strftime('%Y%m%d')}.json"

    def append_result(self, result):
        """Generate JSON test report (for DevOps integration)"""
        try:
            with open(self.report_path, "r") as f:
                reports = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            reports = []

        reports.append({
            "timestamp": datetime.now().isoformat(),
            "result": result
        })

        with open(self.report_path, "w") as f:
            json.dump(reports, f, indent=2)