import os
import pandas as pd
from datetime import datetime, timedelta
import logging
from etl import extract

# Initialize Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("DataQuality")

class DataValidator:
    """A lightweight, professional data validator inspired by Great Expectations."""
    def __init__(self, df, name):
        self.df = df
        self.name = name
        self.results = []
        self.success = True

    def expect_column_to_not_be_null(self, column):
        null_count = self.df[column].isnull().sum()
        success = (null_count == 0)
        self.results.append({
            "expectation": f"expect_column_values_to_not_be_null({column})",
            "success": success,
            "unexpected_percent": (null_count / len(self.df)) * 100
        })
        if not success: self.success = False

    def expect_column_values_to_be_between(self, column, min_val, max_val):
        out_of_range = self.df[(self.df[column] < min_val) | (self.df[column] > max_val)]
        count = len(out_of_range)
        success = (count == 0)
        self.results.append({
            "expectation": f"expect_column_values_to_be_between({column}, {min_val}, {max_val})",
            "success": success,
            "unexpected_percent": (count / len(self.df)) * 100
        })
        if not success: self.success = False

    def expect_column_values_to_be_in_set(self, column, allowed_values):
        invalid = self.df[~self.df[column].isin(allowed_values)]
        count = len(invalid)
        success = (count == 0)
        self.results.append({
            "expectation": f"expect_column_values_to_be_in_set({column}, {allowed_values})",
            "success": success,
            "unexpected_percent": (count / len(self.df)) * 100
        })
        if not success: self.success = False

def run_data_quality_checks():
    logger.info("Starting Tourism Analytics Data Quality Suite...")
    
    # 1. Setup Connection
    config = extract.load_config()
    engine = extract.get_sqlalchemy_engine(config)
    dw_schema = config['database']['dw_schema']
    
    # 2. Validate fact_revenue
    logger.info("Validating dw.fact_revenue...")
    df_rev = pd.read_sql(f"SELECT * FROM {dw_schema}.fact_revenue", engine)
    val_rev = DataValidator(df_rev, "Fact Revenue")
    val_rev.expect_column_to_not_be_null("revenue_key")
    val_rev.expect_column_to_not_be_null("date_key")
    val_rev.expect_column_values_to_be_between("total_revenue", 0, 1000)
    val_rev.expect_column_values_to_be_in_set("payment_method", ["Credit Card", "Cash", "Online Wallet", "Debit Card"])
    
    # 3. Validate fact_visits
    logger.info("Validating dw.fact_visits...")
    df_vis = pd.read_sql(f"SELECT * FROM {dw_schema}.fact_visits", engine)
    val_vis = DataValidator(df_vis, "Fact Visits")
    val_vis.expect_column_to_not_be_null("visit_key")
    val_vis.expect_column_values_to_be_between("duration_minutes", 1, 1440)
    
    # 4. Freshness Check
    max_load_date = df_rev['load_timestamp'].max()
    now = datetime.now()
    freshness_success = (now - max_load_date <= timedelta(hours=24))

    # 5. Generate HTML Report
    html_content = f"""
    <html>
    <head><title>Data Quality Report</title>
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 40px; background-color: #f4f7f6; color: #333; }}
        .card {{ background: white; padding: 24px; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 24px; }}
        .success {{ color: #2ecc71; font-weight: bold; }}
        .failure {{ color: #e74c3c; font-weight: bold; }}
        table {{ border-collapse: collapse; width: 100%; margin-top: 15px; }}
        th, td {{ border: 1px solid #eee; padding: 12px; text-align: left; }}
        th {{ background-color: #fafafa; color: #666; font-size: 0.9em; text-transform: uppercase; }}
        .badge {{ padding: 4px 8px; border-radius: 4px; font-size: 0.8em; }}
        .badge-success {{ background-color: #eafaf1; color: #2ecc71; }}
        .badge-failure {{ background-color: #fdedec; color: #e74c3c; }}
    </style>
    </head>
    <body>
    <div class="card">
        <h1>Tourism Analytics: Data Quality Report</h1>
        <p><b>Pipeline Run:</b> {now.strftime('%Y-%m-%d %H:%M:%S')}</p>
        <p><b>Status:</b> {"<span class='success'>ALL SYSTEMS PASS</span>" if freshness_success and val_rev.success and val_vis.success else "<span class='failure'>ISSUES DETECTED</span>"}</p>
    </div>
    
    <div class="card">
        <h2>Freshness Check: {f"<span class='badge badge-success'>PASSED</span>" if freshness_success else "<span class='badge badge-failure'>FAILED</span>"}</h2>
        <p>Last Data Ingestion: <b>{max_load_date}</b></p>
    </div>
    """
    
    for val in [val_rev, val_vis]:
        html_content += f"""
        <div class="card">
            <h2>Asset: {val.name} - {f"<span class='badge badge-success'>PASSED</span>" if val.success else "<span class='badge badge-failure'>FAILED</span>"}</h2>
            <table>
                <tr><th>Expectation Rule</th><th>Status</th><th>Unexpected %</th></tr>
        """
        for r in val.results:
            status = "✅" if r['success'] else "❌"
            html_content += f"<tr><td>{r['expectation']}</td><td>{status}</td><td>{r['unexpected_percent']:.2f}%</td></tr>"
        html_content += "</table></div>"
        
    html_content += "</body></html>"
    
    os.makedirs('docs', exist_ok=True)
    with open('docs/ge_report.html', 'w', encoding='utf-8') as f:
        f.write(html_content)
        
    logger.info("Validation complete. Report saved to docs/ge_report.html")

if __name__ == "__main__":
    run_data_quality_checks()
