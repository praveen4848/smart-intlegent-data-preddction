import React, { useState } from 'react';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Textarea } from '@/components/ui/textarea';
import { Brain, Loader2, FileText, Download, Sparkles, CheckCircle2 } from 'lucide-react';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const AgentInterface = () => {
  const [task, setTask] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [analyzingAll, setAnalyzingAll] = useState(false);
  const [allResults, setAllResults] = useState(null);

  const handleExecuteTask = async () => {
    if (!task.trim()) {
      toast.error('Please enter a task');
      return;
    }

    setLoading(true);
    try {
      const response = await axios.post(`${API}/agent/execute`, { task });
      setResult(response.data);
      
      if (response.data.success) {
        toast.success('Task completed successfully!');
      } else {
        toast.error('Task failed: ' + response.data.error);
      }
    } catch (error) {
      toast.error('Failed to execute task');
      console.error(error);
      setResult({ success: false, error: error.message });
    } finally {
      setLoading(false);
    }
  };

  const handleAnalyzeAll = async () => {
    setAnalyzingAll(true);
    try {
      const response = await axios.get(`${API}/agent/analyze-all`);
      setAllResults(response.data);
      toast.success(`Analyzed ${response.data.datasets_analyzed} datasets!`);
    } catch (error) {
      toast.error('Failed to analyze datasets');
      console.error(error);
    } finally {
      setAnalyzingAll(false);
    }
  };

  const handleGenerateReport = async () => {
    if (!result || !result.success) {
      toast.error('No successful analysis to generate report from');
      return;
    }

    try {
      const response = await axios.post(
        `${API}/agent/generate-report`,
        {
          analysis_data: result
        },
        {
          responseType: 'blob'
        }
      );

      // Create download link
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `report_${Date.now()}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();

      toast.success('Report downloaded!');
    } catch (error) {
      toast.error('Failed to generate report');
      console.error(error);
    }
  };

  const exampleTasks = [
    "List all available datasets and summarize them",
    "Analyze all CSVs and find correlations between variables",
    "Search the web for best practices in data preprocessing",
    "Read the first dataset and provide insights on missing values",
    "Compare different datasets and identify common patterns"
  ];

  return (
    <div className="agent-interface">
      <Card className="agent-card">
        <CardHeader>
          <div className="agent-header">
            <Brain className="agent-icon" size={32} />
            <div>
              <CardTitle data-testid="agent-title">AI Agent Mode</CardTitle>
              <CardDescription>
                Autonomous agent that can read files, run code, search the web, and generate reports
              </CardDescription>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <div className="agent-content">
            <div className="quick-actions">
              <h4>Quick Actions</h4>
              <Button
                onClick={handleAnalyzeAll}
                disabled={analyzingAll}
                variant="outline"
                data-testid="btn-analyze-all"
                className="quick-action-btn"
              >
                {analyzingAll ? (
                  <>
                    <Loader2 className="animate-spin" size={18} />
                    Analyzing...
                  </>
                ) : (
                  <>
                    <Sparkles size={18} />
                    Auto-Analyze All Datasets
                  </>
                )}
              </Button>
            </div>

            <div className="task-input-section">
              <h4>Custom Task</h4>
              <Textarea
                placeholder="Enter your task here... (e.g., 'Analyze all CSVs and create a summary report')"
                value={task}
                onChange={(e) => setTask(e.target.value)}
                rows={4}
                data-testid="textarea-task"
                className="task-textarea"
              />
              
              <div className="task-actions">
                <Button
                  onClick={handleExecuteTask}
                  disabled={loading}
                  data-testid="btn-execute-task"
                >
                  {loading ? (
                    <>
                      <Loader2 className="animate-spin" size={18} />
                      Processing...
                    </>
                  ) : (
                    <>
                      <Brain size={18} />
                      Execute Task
                    </>
                  )}
                </Button>

                {result && result.success && (
                  <Button
                    onClick={handleGenerateReport}
                    variant="outline"
                    data-testid="btn-generate-report"
                  >
                    <Download size={18} />
                    Download PDF Report
                  </Button>
                )}
              </div>
            </div>

            <div className="example-tasks">
              <h4>Example Tasks</h4>
              <div className="examples-list">
                {exampleTasks.map((example, idx) => (
                  <button
                    key={idx}
                    onClick={() => setTask(example)}
                    className="example-task-btn"
                    data-testid={`example-task-${idx}`}
                  >
                    {example}
                  </button>
                ))}
              </div>
            </div>

            {result && (
              <div className={`result-container ${result.success ? 'success' : 'error'}`}>
                <div className="result-header">
                  {result.success ? (
                    <>
                      <CheckCircle2 size={24} className="success-icon" />
                      <h4>Task Completed</h4>
                    </>
                  ) : (
                    <h4>Task Failed</h4>
                  )}
                </div>
                <div className="result-content">
                  <pre>{JSON.stringify(result, null, 2)}</pre>
                </div>
              </div>
            )}

            {allResults && (
              <div className="all-results-container">
                <h4>Auto-Analysis Results</h4>
                <p className="results-summary">
                  Analyzed {allResults.datasets_analyzed} datasets
                </p>
                {allResults.results && allResults.results.map((item, idx) => (
                  <Card key={idx} className="dataset-result-card">
                    <CardHeader>
                      <CardTitle className="dataset-title">
                        <FileText size={18} />
                        {item.dataset}
                      </CardTitle>
                    </CardHeader>
                    <CardContent>
                      <pre className="analysis-output">
                        {JSON.stringify(item.analysis, null, 2)}
                      </pre>
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default AgentInterface;
