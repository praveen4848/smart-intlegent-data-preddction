import { useState, useEffect } from "react";
import "@/App.css";
import axios from "axios";
import { Upload, Database, BarChart3, Brain, Download, TrendingUp, FileText, Sparkles, CheckCircle2, LogOut } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Checkbox } from "@/components/ui/checkbox";
import { toast } from "sonner";
import { useAuth } from "@/contexts/AuthContext";
import AgentInterface from "@/components/agent/AgentInterface";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function MainApp() {
  const { user, logout } = useAuth();
  const [datasets, setDatasets] = useState([]);
  const [selectedDataset, setSelectedDataset] = useState(null);
  const [datasetPreview, setDatasetPreview] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [variableAnalysis, setVariableAnalysis] = useState(null);
  const [selectedVariable, setSelectedVariable] = useState("");
  const [modelResults, setModelResults] = useState(null);
  const [comparisonResults, setComparisonResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState("upload");
  
  // Preprocessing options
  const [preprocessOptions, setPreprocessOptions] = useState({
    remove_missing: false,
    missing_method: "Mean",
    remove_outliers: false,
    scale_features: false
  });
  
  // Model training options
  const [modelOptions, setModelOptions] = useState({
    feature_columns: [],
    target_column: "",
    model_type: "Random Forest",
    perform_cv: false,
    tune_hyperparameters: false
  });

  const loadDatasets = async () => {
    try {
      const response = await axios.get(`${API}/datasets`);
      setDatasets(response.data);
    } catch (error) {
      console.error("Error loading datasets:", error);
    }
  };

  useEffect(() => {
    loadDatasets();
  }, []);

  const handleFileUpload = async (event) => {
    const file = event.target.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    setLoading(true);
    try {
      const response = await axios.post(`${API}/upload`, formData, {
        headers: { "Content-Type": "multipart/form-data" }
      });
      toast.success("Dataset uploaded successfully!");
      setSelectedDataset(response.data.id);
      await loadDatasets();
      setActiveTab("explore");
    } catch (error) {
      toast.error("Failed to upload dataset");
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  const loadDatasetPreview = async (datasetId) => {
    setLoading(true);
    try {
      const response = await axios.get(`${API}/dataset/${datasetId}/preview`);
      setDatasetPreview(response.data);
    } catch (error) {
      toast.error("Failed to load dataset");
    } finally {
      setLoading(false);
    }
  };

  const analyzeDataset = async () => {
    if (!selectedDataset) return;
    
    setLoading(true);
    try {
      const response = await axios.get(`${API}/dataset/${selectedDataset}/analyze`);
      setAnalysis(response.data);
      toast.success("Analysis complete!");
    } catch (error) {
      toast.error("Analysis failed");
    } finally {
      setLoading(false);
    }
  };

  const preprocessDataset = async () => {
    if (!selectedDataset) return;
    
    setLoading(true);
    try {
      await axios.post(`${API}/dataset/${selectedDataset}/preprocess`, preprocessOptions);
      toast.success("Preprocessing complete!");
      await loadDatasetPreview(selectedDataset);
    } catch (error) {
      toast.error("Preprocessing failed");
    } finally {
      setLoading(false);
    }
  };

  const analyzeVariable = async (column) => {
    if (!selectedDataset || !column) return;
    
    setLoading(true);
    try {
      const response = await axios.get(`${API}/dataset/${selectedDataset}/variable/${column}`);
      setVariableAnalysis(response.data);
      setSelectedVariable(column);
      toast.success(`Analysis for ${column} complete!`);
    } catch (error) {
      toast.error("Variable analysis failed");
    } finally {
      setLoading(false);
    }
  };

  const trainModel = async () => {
    if (!selectedDataset || !modelOptions.target_column || modelOptions.feature_columns.length === 0) {
      toast.error("Please select target and feature columns");
      return;
    }
    
    setLoading(true);
    try {
      const response = await axios.post(`${API}/train`, {
        dataset_id: selectedDataset,
        ...modelOptions
      });
      setModelResults(response.data);
      toast.success("Model trained successfully!");
      setActiveTab("results");
    } catch (error) {
      toast.error("Model training failed");
    } finally {
      setLoading(false);
    }
  };

  const compareModels = async () => {
    if (!selectedDataset || !modelOptions.target_column || modelOptions.feature_columns.length === 0) {
      toast.error("Please select target and feature columns");
      return;
    }
    
    setLoading(true);
    try {
      const response = await axios.post(`${API}/compare-models`, null, {
        params: {
          dataset_id: selectedDataset,
          feature_columns: modelOptions.feature_columns.join(','),
          target_column: modelOptions.target_column
        }
      });
      setComparisonResults(response.data);
      toast.success("Model comparison complete!");
    } catch (error) {
      toast.error("Model comparison failed");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (selectedDataset) {
      loadDatasetPreview(selectedDataset);
    }
  }, [selectedDataset]);

  return (
    <div className="app-container">
      <div className="hero-section">
        <div className="hero-content">
          <div className="hero-icon">
            <Sparkles size={48} />
          </div>
          <h1 className="hero-title">AI Data Science Assistant</h1>
          <p className="hero-subtitle">
            Upload, analyze, visualize, and build machine learning models with AI agent
          </p>
          <div className="user-info">
            <span>Welcome, {user?.name}</span>
            <Button variant="ghost" size="sm" onClick={logout} data-testid="btn-logout">
              <LogOut size={16} />
              Logout
            </Button>
          </div>
        </div>
      </div>

      <div className="main-content">
        <Tabs value={activeTab} onValueChange={setActiveTab} className="tabs-container">
          <TabsList className="tabs-list">
            <TabsTrigger value="upload" data-testid="tab-upload">
              <Upload className="tab-icon" />
              Upload
            </TabsTrigger>
            <TabsTrigger value="explore" data-testid="tab-explore">
              <Database className="tab-icon" />
              Explore
            </TabsTrigger>
            <TabsTrigger value="analyze" data-testid="tab-analyze">
              <BarChart3 className="tab-icon" />
              Analyze
            </TabsTrigger>
            <TabsTrigger value="model" data-testid="tab-model">
              <Brain className="tab-icon" />
              Model
            </TabsTrigger>
            <TabsTrigger value="agent" data-testid="tab-agent">
              <Sparkles className="tab-icon" />
              AI Agent
            </TabsTrigger>
            <TabsTrigger value="results" data-testid="tab-results">
              <TrendingUp className="tab-icon" />
              Results
            </TabsTrigger>
          </TabsList>

          <TabsContent value="upload" className="tab-content">
            <Card className="upload-card">
              <CardHeader>
                <CardTitle data-testid="upload-title">Upload Your Dataset</CardTitle>
                <CardDescription>Upload a CSV file to begin your data science journey</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="upload-zone">
                  <input
                    type="file"
                    accept=".csv"
                    onChange={handleFileUpload}
                    id="file-upload"
                    className="file-input"
                    data-testid="file-input"
                  />
                  <label htmlFor="file-upload" className="upload-label">
                    <Upload size={48} />
                    <p>Click to upload or drag and drop</p>
                    <span>CSV files only</span>
                  </label>
                </div>

                {datasets.length > 0 && (
                  <div className="datasets-list">
                    <h3>Your Datasets</h3>
                    {datasets.map((dataset) => (
                      <div
                        key={dataset.id}
                        className={`dataset-item ${selectedDataset === dataset.id ? 'active' : ''}`}
                        onClick={() => {
                          setSelectedDataset(dataset.id);
                          setActiveTab("explore");
                        }}
                        data-testid={`dataset-${dataset.id}`}
                      >
                        <FileText size={20} />
                        <div>
                          <p className="dataset-name">{dataset.filename}</p>
                          <p className="dataset-info">{dataset.rows} rows × {dataset.columns} columns</p>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="explore" className="tab-content">
            {datasetPreview && (
              <div className="explore-section">
                <Card>
                  <CardHeader>
                    <CardTitle data-testid="explore-title">Dataset Preview</CardTitle>
                    <CardDescription>
                      {datasetPreview.shape[0]} rows × {datasetPreview.shape[1]} columns
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="table-container">
                      <table className="data-table">
                        <thead>
                          <tr>
                            {datasetPreview.columns.map((col) => (
                              <th key={col}>{col}</th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {datasetPreview.head.map((row, idx) => (
                            <tr key={idx}>
                              {datasetPreview.columns.map((col) => (
                                <td key={col}>{row[col]?.toString() || 'N/A'}</td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </CardContent>
                </Card>

                <Card className="preprocess-card">
                  <CardHeader>
                    <CardTitle data-testid="preprocess-title">Data Preprocessing</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="preprocess-options">
                      <div className="option-row">
                        <Checkbox
                          checked={preprocessOptions.remove_missing}
                          onCheckedChange={(checked) =>
                            setPreprocessOptions({ ...preprocessOptions, remove_missing: checked })
                          }
                          data-testid="checkbox-remove-missing"
                        />
                        <label>Remove Missing Values</label>
                      </div>
                      
                      {preprocessOptions.remove_missing && (
                        <Select
                          value={preprocessOptions.missing_method}
                          onValueChange={(value) =>
                            setPreprocessOptions({ ...preprocessOptions, missing_method: value })
                          }
                        >
                          <SelectTrigger data-testid="select-missing-method">
                            <SelectValue />
                          </SelectTrigger>
                          <SelectContent>
                            <SelectItem value="Mean">Mean</SelectItem>
                            <SelectItem value="Median">Median</SelectItem>
                            <SelectItem value="Mode">Mode</SelectItem>
                            <SelectItem value="KNN">K-Nearest Neighbors</SelectItem>
                          </SelectContent>
                        </Select>
                      )}

                      <div className="option-row">
                        <Checkbox
                          checked={preprocessOptions.remove_outliers}
                          onCheckedChange={(checked) =>
                            setPreprocessOptions({ ...preprocessOptions, remove_outliers: checked })
                          }
                          data-testid="checkbox-remove-outliers"
                        />
                        <label>Remove Outliers</label>
                      </div>

                      <div className="option-row">
                        <Checkbox
                          checked={preprocessOptions.scale_features}
                          onCheckedChange={(checked) =>
                            setPreprocessOptions({ ...preprocessOptions, scale_features: checked })
                          }
                          data-testid="checkbox-scale-features"
                        />
                        <label>Scale Features</label>
                      </div>

                      <Button onClick={preprocessDataset} disabled={loading} data-testid="btn-preprocess">
                        Apply Preprocessing
                      </Button>
                    </div>

                    <div className="missing-values">
                      <h4>Missing Values</h4>
                      <div className="missing-grid">
                        {Object.entries(datasetPreview.missing_values)
                          .filter(([_, count]) => count > 0)
                          .map(([col, count]) => (
                            <div key={col} className="missing-item">
                              <span>{col}</span>
                              <span className="count">{count}</span>
                            </div>
                          ))}
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </div>
            )}
          </TabsContent>

          <TabsContent value="analyze" className="tab-content">
            <div className="analyze-section">
              {!analysis ? (
                <Card>
                  <CardHeader>
                    <CardTitle data-testid="analyze-dataset-title">Analyze Dataset</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <Button onClick={analyzeDataset} disabled={loading || !selectedDataset} data-testid="btn-analyze">
                      <BarChart3 size={20} />
                      Start Analysis
                    </Button>
                  </CardContent>
                </Card>
              ) : (
                <>
                  <Card>
                    <CardHeader>
                      <CardTitle data-testid="visualizations-title">Visualizations</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="analysis-success">
                        <CheckCircle2 size={48} className="success-icon" />
                        <h3>Analysis Complete!</h3>
                        <p>Dataset successfully analyzed. Statistics and visualizations generated.</p>
                      </div>
                      
                      {analysis.statistics && (
                        <div className="statistics-section">
                          <h4>Statistical Summary</h4>
                          <div className="stats-table">
                            <table className="data-table">
                              <thead>
                                <tr>
                                  <th>Column</th>
                                  <th>Count</th>
                                  <th>Mean</th>
                                  <th>Std</th>
                                  <th>Min</th>
                                  <th>Max</th>
                                </tr>
                              </thead>
                              <tbody>
                                {Object.entries(analysis.statistics).slice(0, 5).map(([col, stats]) => (
                                  <tr key={col}>
                                    <td>{col}</td>
                                    <td>{stats.count?.toFixed(0) || 'N/A'}</td>
                                    <td>{stats.mean?.toFixed(2) || 'N/A'}</td>
                                    <td>{stats.std?.toFixed(2) || 'N/A'}</td>
                                    <td>{stats.min?.toFixed(2) || 'N/A'}</td>
                                    <td>{stats.max?.toFixed(2) || 'N/A'}</td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        </div>
                      )}
                    </CardContent>
                  </Card>

                  <Card>
                    <CardHeader>
                      <CardTitle data-testid="variable-study-title">Variable Study</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <Select value={selectedVariable} onValueChange={analyzeVariable}>
                        <SelectTrigger data-testid="select-variable">
                          <SelectValue placeholder="Select a variable" />
                        </SelectTrigger>
                        <SelectContent>
                          {datasetPreview?.columns.map((col) => (
                            <SelectItem key={col} value={col}>
                              {col}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>

                      {variableAnalysis && (
                        <div className="variable-analysis">
                          <div className="stats-grid">
                            <div className="stat-card">
                              <span className="stat-label">Median</span>
                              <span className="stat-value">{variableAnalysis.median.toFixed(2)}</span>
                            </div>
                            <div className="stat-card">
                              <span className="stat-label">Std Dev</span>
                              <span className="stat-value">{variableAnalysis.std_dev.toFixed(2)}</span>
                            </div>
                            <div className="stat-card">
                              <span className="stat-label">Skewness</span>
                              <span className="stat-value">{variableAnalysis.skewness.toFixed(2)}</span>
                            </div>
                            <div className="stat-card">
                              <span className="stat-label">Outliers</span>
                              <span className="stat-value">{variableAnalysis.outlier_count}</span>
                            </div>
                          </div>

                          <div className="correlations-section">
                            <h5>Top Correlations</h5>
                            <div className="correlations-list">
                              {Object.entries(variableAnalysis.correlations || {})
                                .slice(0, 5)
                                .map(([col, corr]) => (
                                  <div key={col} className="correlation-item">
                                    <span>{col}</span>
                                    <span className="correlation-value">
                                      {typeof corr === 'number' ? corr.toFixed(3) : 'N/A'}
                                    </span>
                                  </div>
                                ))}
                            </div>
                          </div>
                        </div>
                      )}
                    </CardContent>
                  </Card>
                </>
              )}
            </div>
          </TabsContent>

          <TabsContent value="model" className="tab-content">
            <Card>
              <CardHeader>
                <CardTitle data-testid="model-training-title">Train Machine Learning Model</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="model-config">
                  <div className="form-group">
                    <label>Feature Columns</label>
                    <div className="multi-select">
                      {datasetPreview?.columns.map((col) => (
                        <div key={col} className="checkbox-row">
                          <Checkbox
                            checked={modelOptions.feature_columns.includes(col)}
                            onCheckedChange={(checked) => {
                              if (checked) {
                                setModelOptions({
                                  ...modelOptions,
                                  feature_columns: [...modelOptions.feature_columns, col]
                                });
                              } else {
                                setModelOptions({
                                  ...modelOptions,
                                  feature_columns: modelOptions.feature_columns.filter(c => c !== col)
                                });
                              }
                            }}
                            data-testid={`checkbox-feature-${col}`}
                          />
                          <label>{col}</label>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div className="form-group">
                    <label>Target Column</label>
                    <Select
                      value={modelOptions.target_column}
                      onValueChange={(value) => setModelOptions({ ...modelOptions, target_column: value })}
                    >
                      <SelectTrigger data-testid="select-target">
                        <SelectValue placeholder="Select target column" />
                      </SelectTrigger>
                      <SelectContent>
                        {datasetPreview?.columns.map((col) => (
                          <SelectItem key={col} value={col}>
                            {col}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>

                  <div className="form-group">
                    <label>Model Type</label>
                    <Select
                      value={modelOptions.model_type}
                      onValueChange={(value) => setModelOptions({ ...modelOptions, model_type: value })}
                    >
                      <SelectTrigger data-testid="select-model-type">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="Linear Regression">Linear Regression</SelectItem>
                        <SelectItem value="Random Forest">Random Forest</SelectItem>
                        <SelectItem value="Gradient Boosting">Gradient Boosting</SelectItem>
                        <SelectItem value="Support Vector Regression">Support Vector Regression</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  <div className="option-row">
                    <Checkbox
                      checked={modelOptions.perform_cv}
                      onCheckedChange={(checked) =>
                        setModelOptions({ ...modelOptions, perform_cv: checked })
                      }
                      data-testid="checkbox-cv"
                    />
                    <label>Perform Cross-Validation</label>
                  </div>

                  <div className="option-row">
                    <Checkbox
                      checked={modelOptions.tune_hyperparameters}
                      onCheckedChange={(checked) =>
                        setModelOptions({ ...modelOptions, tune_hyperparameters: checked })
                      }
                      data-testid="checkbox-tune"
                    />
                    <label>Tune Hyperparameters</label>
                  </div>

                  <div className="button-group">
                    <Button onClick={trainModel} disabled={loading} data-testid="btn-train-model">
                      <Brain size={20} />
                      Train Model
                    </Button>
                    <Button onClick={compareModels} disabled={loading} variant="outline" data-testid="btn-compare">
                      Compare All Models
                    </Button>
                  </div>

                  {comparisonResults && (
                    <div className="comparison-results">
                      <h4>Model Comparison</h4>
                      <div className="comparison-grid">
                        {Object.entries(comparisonResults.results).map(([model, metrics]) => (
                          <div key={model} className="comparison-card">
                            <h5>{model}</h5>
                            <p>RMSE: {metrics.rmse.toFixed(4)}</p>
                            <p>R²: {metrics.r2.toFixed(4)}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="agent" className="tab-content">
            <AgentInterface />
          </TabsContent>

          <TabsContent value="results" className="tab-content">
            {modelResults ? (
              <div className="results-section">
                <Card>
                  <CardHeader>
                    <CardTitle data-testid="results-title">Model Performance</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="metrics-grid">
                      <div className="metric-card">
                        <span className="metric-label">Train RMSE</span>
                        <span className="metric-value">{modelResults.train_rmse.toFixed(4)}</span>
                      </div>
                      <div className="metric-card">
                        <span className="metric-label">Test RMSE</span>
                        <span className="metric-value">{modelResults.test_rmse.toFixed(4)}</span>
                      </div>
                      <div className="metric-card">
                        <span className="metric-label">Train R²</span>
                        <span className="metric-value">{modelResults.train_r2.toFixed(4)}</span>
                      </div>
                      <div className="metric-card">
                        <span className="metric-label">Test R²</span>
                        <span className="metric-value">{modelResults.test_r2.toFixed(4)}</span>
                      </div>
                    </div>

                    {modelResults.cv_scores && (
                      <div className="cv-results">
                        <h4>Cross-Validation RMSE</h4>
                        <p className="cv-score">{modelResults.cv_scores.toFixed(4)}</p>
                      </div>
                    )}

                    {modelResults.best_params && (
                      <div className="best-params">
                        <h4>Best Hyperparameters</h4>
                        <pre>{JSON.stringify(modelResults.best_params, null, 2)}</pre>
                      </div>
                    )}

                    <div className="model-success">
                      <CheckCircle2 size={32} className="success-icon" />
                      <p>Model trained successfully! Review metrics and predictions above.</p>
                    </div>

                    <div className="predictions-table">
                      <h4>Sample Predictions</h4>
                      <table className="data-table">
                        <thead>
                          <tr>
                            <th>Actual</th>
                            <th>Predicted</th>
                            <th>Error</th>
                          </tr>
                        </thead>
                        <tbody>
                          {modelResults.sample_predictions.map((pred, idx) => (
                            <tr key={idx}>
                              <td>{pred.actual.toFixed(4)}</td>
                              <td>{pred.predicted.toFixed(4)}</td>
                              <td>{Math.abs(pred.actual - pred.predicted).toFixed(4)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>

                    <Button
                      onClick={() => window.open(`${API}/download-model/${modelResults.model_id}`, '_blank')}
                      data-testid="btn-download-model"
                    >
                      <Download size={20} />
                      Download Model
                    </Button>
                  </CardContent>
                </Card>
              </div>
            ) : (
              <Card>
                <CardHeader>
                  <CardTitle>No Results Yet</CardTitle>
                  <CardDescription>Train a model to see results here</CardDescription>
                </CardHeader>
              </Card>
            )}
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}

export default MainApp;
