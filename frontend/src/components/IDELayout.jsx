

import { useState, useEffect } from 'react'
import { Panel, PanelGroup, PanelResizeHandle } from 'react-resizable-panels'
import { runsAPI, filesAPI } from '../services/api'
import PromptPane from './PromptPane'
import FileTreePane from './FileTreePane'
import LogsPane from './LogsPane'
import ControlToolbar from './ControlToolbar'
import ApprovalsPanel from './ApprovalsPanel'
import DeploymentPanel from './DeploymentPanel'
import RunReportsPanel from './RunReportsPanel'
import AnalyticsPanel from './AnalyticsPanel'
import TemplateSelectionModal from './TemplateSelectionModal'
import '../styles/IDELayout.css'

function IDELayout() {
  const [currentRun, setCurrentRun] = useState(null)
  const [runStatus, setRunStatus] = useState('idle')
  const [selectedFile, setSelectedFile] = useState(null)
  const [fileContent, setFileContent] = useState('')
  const [logs, setLogs] = useState([])
  const [eventSource, setEventSource] = useState(null)
  const [rightPaneTab, setRightPaneTab] = useState('logs') // logs, approvals, deployment, reports, analytics
  const [workspacePath, setWorkspacePath] = useState('/tmp/agent_workspace')
  const [showTemplateModal, setShowTemplateModal] = useState(false)

  // Cleanup event source on unmount
  useEffect(() => {
    return () => {
      if (eventSource) {
        eventSource.close()
      }
    }
  }, [eventSource])

  const handleStartRun = async (prompt) => {
    try {
      const run = await runsAPI.start(prompt)
      setCurrentRun(run)
      setRunStatus('running')
      setLogs([])
      
      // Start streaming logs
      startLogStream(run.id)
      
    } catch (error) {
      console.error('Failed to start run:', error)
    }
  }

  const startLogStream = (runId) => {
    // Close existing connection
    if (eventSource) {
      eventSource.close()
    }

    const es = runsAPI.streamLogs(runId)
    setEventSource(es)

    es.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        
        if (event.type === 'log') {
          setLogs(prev => [...prev, data])
        } else if (event.type === 'status') {
          setRunStatus(data.status)
        }
      } catch (error) {
        console.error('Error parsing stream data:', error)
      }
    }

    es.addEventListener('log', (event) => {
      try {
        const logData = JSON.parse(event.data)
        setLogs(prev => [...prev, logData])
      } catch (error) {
        console.error('Error parsing log data:', error)
      }
    })

    es.addEventListener('status', (event) => {
      try {
        const statusData = JSON.parse(event.data)
        setRunStatus(statusData.status)
        
        // Close connection when run is complete
        if (['completed', 'cancelled', 'error'].includes(statusData.status)) {
          es.close()
        }
      } catch (error) {
        console.error('Error parsing status data:', error)
      }
    })

    es.onerror = (error) => {
      console.error('EventSource error:', error)
      es.close()
    }
  }

  const handleStopRun = async () => {
    if (!currentRun) return
    
    try {
      await runsAPI.cancel(currentRun.id)
      setRunStatus('cancelled')
      
      if (eventSource) {
        eventSource.close()
      }
    } catch (error) {
      console.error('Failed to stop run:', error)
    }
  }

  const handleApprove = async (approved) => {
    if (!currentRun) return
    
    try {
      await runsAPI.approve(currentRun.id, approved)
    } catch (error) {
      console.error('Failed to approve run:', error)
    }
  }

  const handleFileSelect = async (filePath) => {
    setSelectedFile(filePath)
    
    try {
      const data = await filesAPI.getContent(filePath)
      setFileContent(data.content)
    } catch (error) {
      console.error('Failed to load file:', error)
      setFileContent('// Error loading file')
    }
  }

  const handleFileSave = async (content) => {
    if (!selectedFile) return
    
    try {
      await filesAPI.updateContent(selectedFile, content)
      setFileContent(content)
    } catch (error) {
      console.error('Failed to save file:', error)
    }
  }

  return (
    <div className="ide-layout">
      <ControlToolbar
        runStatus={runStatus}
        onStartRun={handleStartRun}
        onStopRun={handleStopRun}
        onApprove={handleApprove}
        onOpenTemplates={() => setShowTemplateModal(true)}
      />
      
      <div className="ide-content">
        <PanelGroup direction="horizontal">
          {/* Left Pane - Prompt/Plan */}
          <Panel defaultSize={25} minSize={20}>
            <PromptPane
              onStartRun={handleStartRun}
              runStatus={runStatus}
              currentRun={currentRun}
            />
          </Panel>
          
          <PanelResizeHandle className="resize-handle" />
          
          {/* Center Pane - File Tree + Editor */}
          <Panel defaultSize={45} minSize={30}>
            <FileTreePane
              selectedFile={selectedFile}
              fileContent={fileContent}
              onFileSelect={handleFileSelect}
              onFileSave={handleFileSave}
            />
          </Panel>
          
          <PanelResizeHandle className="resize-handle" />
          
          {/* Right Pane - Tabbed Interface */}
          <Panel defaultSize={30} minSize={25}>
            <div className="right-pane-container">
              <div className="right-pane-tabs">
                <button
                  className={rightPaneTab === 'logs' ? 'tab-active' : ''}
                  onClick={() => setRightPaneTab('logs')}
                >
                  📋 Logs
                </button>
                <button
                  className={rightPaneTab === 'approvals' ? 'tab-active' : ''}
                  onClick={() => setRightPaneTab('approvals')}
                >
                  ✅ Approvals
                </button>
                <button
                  className={rightPaneTab === 'deployment' ? 'tab-active' : ''}
                  onClick={() => setRightPaneTab('deployment')}
                >
                  🚀 Deploy
                </button>
                <button
                  className={rightPaneTab === 'reports' ? 'tab-active' : ''}
                  onClick={() => setRightPaneTab('reports')}
                >
                  📊 Reports
                </button>
                <button
                  className={rightPaneTab === 'analytics' ? 'tab-active' : ''}
                  onClick={() => setRightPaneTab('analytics')}
                >
                  📈 Analytics
                </button>
              </div>
              <div className="right-pane-content">
                {rightPaneTab === 'logs' && (
                  <LogsPane
                    logs={logs}
                    runStatus={runStatus}
                    onClearLogs={() => setLogs([])}
                  />
                )}
                {rightPaneTab === 'approvals' && (
                  <ApprovalsPanel 
                    runId={currentRun?.id} 
                    onApprovalChange={(id, approved) => {
                      console.log(`Approval ${id} ${approved ? 'approved' : 'rejected'}`)
                    }}
                  />
                )}
                {rightPaneTab === 'deployment' && (
                  <DeploymentPanel
                    runId={currentRun?.id}
                    workspacePath={workspacePath}
                  />
                )}
                {rightPaneTab === 'reports' && (
                  <RunReportsPanel
                    runId={currentRun?.id}
                  />
                )}
                {rightPaneTab === 'analytics' && (
                  <AnalyticsPanel />
                )}
              </div>
            </div>
          </Panel>
        </PanelGroup>
      </div>
      
      {/* Template Selection Modal */}
      <TemplateSelectionModal
        isOpen={showTemplateModal}
        onClose={() => setShowTemplateModal(false)}
        onSuccess={(result) => {
          console.log('Template generated:', result);
          setShowTemplateModal(false);
          // Optionally refresh file tree or show success message
        }}
      />
    </div>
  )
}

export default IDELayout

