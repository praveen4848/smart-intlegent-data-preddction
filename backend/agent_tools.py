"""AI Agent Tools for Data Science Assistant"""
import os
import pandas as pd
import numpy as np
from pathlib import Path
from typing import List, Dict, Any
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib import colors
from datetime import datetime
import json

# Google AI imports
import google.generativeai as genai
from duckduckgo_search import DDGS
import subprocess
import sys

ROOT_DIR = Path(__file__).parent
UPLOADS_DIR = ROOT_DIR / "uploads"
REPORTS_DIR = ROOT_DIR / "reports"
REPORTS_DIR.mkdir(exist_ok=True)


class DataScienceAgent:
    """AI Agent for autonomous data science operations"""
    
    def __init__(self, user_id: str, google_api_key: str):
        self.user_id = user_id
        self.google_api_key = google_api_key
        genai.configure(api_key=google_api_key)
        self.model = genai.GenerativeModel('gemini-2.5-flash')
        self.tools = self._create_tools()
        
    def _create_tools(self) -> Dict[str, Any]:
        """Create tools for the agent"""
        
        # Tool 1: Read CSV files
        def read_csv_file(filename: str) -> str:
            """Read and analyze a CSV file. Input should be the filename."""
            try:
                # Find file in uploads directory
                files = list(UPLOADS_DIR.glob(f"*{filename}*"))
                if not files:
                    return f"No file found matching: {filename}"
                
                file_path = files[0]
                df = pd.read_csv(file_path)
                
                info = {
                    "filename": file_path.name,
                    "shape": df.shape,
                    "columns": df.columns.tolist(),
                    "dtypes": df.dtypes.astype(str).to_dict(),
                    "missing_values": df.isnull().sum().to_dict(),
                    "sample": df.head(5).to_dict(orient='records'),
                    "statistics": df.describe().to_dict() if not df.select_dtypes(include=[np.number]).empty else {}
                }
                return json.dumps(info, indent=2)
            except Exception as e:
                return f"Error reading file: {str(e)}"
        
        # Tool 2: Run Python code
        def execute_python_code(code: str) -> str:
            """Execute Python code for data analysis. Input should be valid Python code."""
            try:
                # Create a safe execution environment
                exec_globals = {
                    'pd': pd,
                    'np': np,
                    'UPLOADS_DIR': UPLOADS_DIR,
                    'result': None
                }
                
                # Execute the code
                exec(code, exec_globals)
                
                result = exec_globals.get('result', 'Code executed successfully')
                return str(result)
            except Exception as e:
                return f"Error executing code: {str(e)}"
        
        # Tool 3: Web search
        def web_search(query: str) -> str:
            """Search the web for information. Input should be a search query."""
            try:
                results = DDGS().text(query, max_results=5)
                return json.dumps(results, indent=2)
            except Exception as e:
                return f"Search error: {str(e)}"
        
        # Tool 4: List available datasets
        def list_datasets() -> str:
            """List all available CSV datasets in the system."""
            try:
                csv_files = list(UPLOADS_DIR.glob("*.csv"))
                if not csv_files:
                    return "No datasets found"
                
                datasets = []
                for file in csv_files:
                    if not file.name.endswith('_processed.csv'):
                        df = pd.read_csv(file)
                        datasets.append({
                            "filename": file.name,
                            "size": f"{file.stat().st_size / 1024:.2f} KB",
                            "shape": df.shape,
                            "columns": df.columns.tolist()[:5]  # First 5 columns
                        })
                
                return json.dumps(datasets, indent=2)
            except Exception as e:
                return f"Error listing datasets: {str(e)}"
        
        # Tool 5: Analyze dataset
        def analyze_dataset(filename: str) -> str:
            """Perform statistical analysis on a dataset. Input should be the filename."""
            try:
                files = list(UPLOADS_DIR.glob(f"*{filename}*"))
                if not files:
                    return f"No file found matching: {filename}"
                
                df = pd.read_csv(files[0])
                
                analysis = {
                    "shape": df.shape,
                    "missing_values": df.isnull().sum().to_dict(),
                    "numeric_summary": df.describe().to_dict() if not df.select_dtypes(include=[np.number]).empty else {},
                    "correlations": df.corr().to_dict() if not df.select_dtypes(include=[np.number]).empty else {},
                    "data_types": df.dtypes.astype(str).to_dict()
                }
                
                return json.dumps(analysis, indent=2)
            except Exception as e:
                return f"Error analyzing dataset: {str(e)}"
        
        return {
            "read_csv": read_csv_file,
            "execute_code": execute_python_code,
            "web_search": web_search,
            "list_datasets": list_datasets,
            "analyze_dataset": analyze_dataset
        }
    
    async def execute_task(self, task: str) -> Dict[str, Any]:
        """Execute a task and return results"""
        try:
            # Create a prompt that describes available tools
            tools_description = """
Available tools:
1. list_datasets - List all CSV files available
2. read_csv - Read and analyze a CSV file (provide filename)
3. analyze_dataset - Perform statistical analysis on a dataset (provide filename)
4. execute_code - Execute Python code for custom analysis
5. web_search - Search the web for information

Task: {task}

Based on the task above, determine what needs to be done and provide a detailed analysis.
"""
            
            prompt = tools_description.format(task=task)
            
            # Get initial response from LLM
            response = self.model.generate_content(prompt)
            result_text = response.text
            
            # Try to intelligently execute tools based on the task
            analysis_results = []
            
            # If task mentions "all datasets" or "list", list them
            if any(word in task.lower() for word in ["all", "list", "datasets"]):
                datasets = self.tools["list_datasets"]()
                analysis_results.append(f"Available Datasets:\n{datasets}")
            
            # If task mentions specific analysis or first/any dataset, analyze it
            if any(word in task.lower() for word in ["analyze", "summary", "statistics", "insight"]):
                datasets_list = json.loads(self.tools["list_datasets"]())
                if datasets_list and len(datasets_list) > 0:
                    first_dataset = datasets_list[0]["filename"]
                    analysis = self.tools["analyze_dataset"](first_dataset)
                    analysis_results.append(f"Analysis of {first_dataset}:\n{analysis}")
            
            # Combine LLM response with tool results
            final_result = f"{result_text}\n\n"
            if analysis_results:
                final_result += "Tool Execution Results:\n" + "\n\n".join(analysis_results)
            
            return {
                "success": True,
                "result": final_result,
                "task": task
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "task": task
            }
    
    def generate_report(self, analysis_data: Dict[str, Any], filename: str = None) -> str:
        """Generate a PDF report from analysis data"""
        try:
            if filename is None:
                filename = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            
            report_path = REPORTS_DIR / filename
            doc = SimpleDocTemplate(str(report_path), pagesize=letter)
            styles = getSampleStyleSheet()
            story = []
            
            # Title
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                textColor=colors.HexColor('#1a1a1a'),
                spaceAfter=30,
            )
            story.append(Paragraph("AI Data Science Report", title_style))
            story.append(Spacer(1, 0.2*inch))
            
            # Timestamp
            story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
            story.append(Spacer(1, 0.3*inch))
            
            # Analysis Results
            story.append(Paragraph("Analysis Results", styles['Heading2']))
            story.append(Spacer(1, 0.1*inch))
            
            if isinstance(analysis_data, dict):
                for key, value in analysis_data.items():
                    story.append(Paragraph(f"<b>{key}:</b> {str(value)[:500]}", styles['Normal']))
                    story.append(Spacer(1, 0.1*inch))
            else:
                story.append(Paragraph(str(analysis_data), styles['Normal']))
            
            # Build PDF
            doc.build(story)
            
            return str(report_path)
        except Exception as e:
            raise Exception(f"Error generating report: {str(e)}")


def create_agent(user_id: str, google_api_key: str) -> DataScienceAgent:
    """Factory function to create a data science agent"""
    return DataScienceAgent(user_id, google_api_key)
