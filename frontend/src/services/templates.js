
import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export const templatesService = {
  /**
   * Get list of available templates
   */
  async listTemplates() {
    const response = await axios.get(`${API_BASE_URL}/api/templates/list`);
    return response.data;
  },

  /**
   * Get details of a specific template
   */
  async getTemplate(templateId) {
    const response = await axios.get(`${API_BASE_URL}/api/templates/${templateId}`);
    return response.data;
  },

  /**
   * Generate a new project from template
   */
  async generateTemplate(templateId, projectName, initGit = true) {
    const response = await axios.post(`${API_BASE_URL}/api/templates/generate`, {
      template: templateId,
      project_name: projectName,
      init_git: initGit
    });
    return response.data;
  },

  /**
   * List projects in workspace
   */
  async listWorkspaceProjects() {
    const response = await axios.get(`${API_BASE_URL}/api/templates/workspace/projects`);
    return response.data;
  }
};
