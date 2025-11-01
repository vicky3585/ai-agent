import { useState, useEffect } from 'react';
import { X, Rocket, Loader } from 'lucide-react';
import { templatesService } from '../services/templates';
import './TemplateSelectionModal.css';

function TemplateSelectionModal({ isOpen, onClose, onSuccess }) {
  const [templates, setTemplates] = useState([]);
  const [selectedTemplate, setSelectedTemplate] = useState(null);
  const [projectName, setProjectName] = useState('');
  const [initGit, setInitGit] = useState(true);
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState(null);
  const [report, setReport] = useState(null);

  useEffect(() => {
    if (isOpen) {
      loadTemplates();
    }
  }, [isOpen]);

  const loadTemplates = async () => {
    try {
      setLoading(true);
      const data = await templatesService.listTemplates();
      setTemplates(data);
    } catch (err) {
      setError('Failed to load templates');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleGenerate = async () => {
    if (!selectedTemplate || !projectName.trim()) {
      setError('Please select a template and enter a project name');
      return;
    }

    try {
      setGenerating(true);
      setError(null);
      
      const result = await templatesService.generateTemplate(
        selectedTemplate.id,
        projectName,
        initGit
      );

      if (result.success) {
        setReport(result.report);
        if (onSuccess) {
          onSuccess(result);
        }
      } else {
        setError(result.error || 'Failed to generate template');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to generate template');
      console.error(err);
    } finally {
      setGenerating(false);
    }
  };

  const handleClose = () => {
    setSelectedTemplate(null);
    setProjectName('');
    setError(null);
    setReport(null);
    onClose();
  };

  if (!isOpen) return null;

  return (
    <div className="modal-overlay" onClick={handleClose}>
      <div className="modal-content template-modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>🚀 Start with Template</h2>
          <button className="close-btn" onClick={handleClose}>
            <X size={24} />
          </button>
        </div>

        {error && (
          <div className="error-banner">
            {error}
          </div>
        )}

        {report ? (
          <div className="generation-report">
            <div className="success-header">
              <Rocket size={48} />
              <h3>Template Generated Successfully!</h3>
            </div>
            <pre className="report-content">{report}</pre>
            <button className="btn btn-primary" onClick={handleClose}>
              Close
            </button>
          </div>
        ) : (
          <>
            <div className="modal-body">
              {loading ? (
                <div className="loading-state">
                  <Loader className="spinner" size={32} />
                  <p>Loading templates...</p>
                </div>
              ) : (
                <>
                  <div className="templates-grid">
                    {templates.map((template) => (
                      <div
                        key={template.id}
                        className={`template-card ${selectedTemplate?.id === template.id ? 'selected' : ''}`}
                        onClick={() => setSelectedTemplate(template)}
                      >
                        <h3>{template.name}</h3>
                        <p className="template-description">{template.description}</p>
                        <div className="template-tech">
                          <strong>Tech Stack:</strong>
                          <span>{template.tech_stack}</span>
                        </div>
                      </div>
                    ))}
                  </div>

                  {selectedTemplate && (
                    <div className="project-config">
                      <h3>Configure Project</h3>
                      
                      <div className="form-group">
                        <label>Project Name *</label>
                        <input
                          type="text"
                          value={projectName}
                          onChange={(e) => setProjectName(e.target.value)}
                          placeholder="my-awesome-project"
                        />
                      </div>

                      <div className="form-group checkbox">
                        <label>
                          <input
                            type="checkbox"
                            checked={initGit}
                            onChange={(e) => setInitGit(e.target.checked)}
                          />
                          Initialize Git repository
                        </label>
                      </div>
                    </div>
                  )}
                </>
              )}
            </div>

            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={handleClose}>
                Cancel
              </button>
              <button
                className="btn btn-primary"
                onClick={handleGenerate}
                disabled={!selectedTemplate || !projectName.trim() || generating}
              >
                {generating ? (
                  <>
                    <Loader className="spinner" size={16} />
                    Generating...
                  </>
                ) : (
                  'Generate Project'
                )}
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}

export default TemplateSelectionModal;
