

import { useState, useEffect } from 'react'
import { Panel, PanelGroup, PanelResizeHandle } from 'react-resizable-panels'
import { Folder, File, FolderOpen, Save } from 'lucide-react'
import Editor from '@monaco-editor/react'
import { filesAPI } from '../services/api'
import '../styles/FileTreePane.css'

function FileTreePane({ selectedFile, fileContent, onFileSelect, onFileSave }) {
  const [fileTree, setFileTree] = useState([])
  const [expandedFolders, setExpandedFolders] = useState(new Set(['src']))
  const [editorContent, setEditorContent] = useState('')
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false)

  useEffect(() => {
    loadFileTree()
  }, [])

  useEffect(() => {
    setEditorContent(fileContent)
    setHasUnsavedChanges(false)
  }, [fileContent])

  const loadFileTree = async () => {
    try {
      const data = await filesAPI.getTree()
      setFileTree(data)
    } catch (error) {
      console.error('Failed to load file tree:', error)
    }
  }

  const toggleFolder = (path) => {
    const newExpanded = new Set(expandedFolders)
    if (newExpanded.has(path)) {
      newExpanded.delete(path)
    } else {
      newExpanded.add(path)
    }
    setExpandedFolders(newExpanded)
  }

  const handleEditorChange = (value) => {
    setEditorContent(value || '')
    setHasUnsavedChanges(value !== fileContent)
  }

  const handleSave = () => {
    if (hasUnsavedChanges && onFileSave) {
      onFileSave(editorContent)
      setHasUnsavedChanges(false)
    }
  }

  const renderFileNode = (node, depth = 0) => {
    const isFolder = node.type === 'directory'
    const isExpanded = expandedFolders.has(node.path)
    const isSelected = selectedFile === node.path
    
    return (
      <div key={node.path} className="file-node">
        <div
          className={`file-item ${isSelected ? 'selected' : ''}`}
          style={{ paddingLeft: `${depth * 20 + 8}px` }}
          onClick={() => {
            if (isFolder) {
              toggleFolder(node.path)
            } else {
              onFileSelect(node.path)
            }
          }}
        >
          <div className="file-icon">
            {isFolder ? (
              isExpanded ? <FolderOpen size={16} /> : <Folder size={16} />
            ) : (
              <File size={16} />
            )}
          </div>
          <span className="file-name">{node.name}</span>
          {!isFolder && node.size && (
            <span className="file-size">{formatFileSize(node.size)}</span>
          )}
        </div>
        
        {isFolder && isExpanded && node.children && (
          <div className="folder-children">
            {node.children.map(child => renderFileNode(child, depth + 1))}
          </div>
        )}
      </div>
    )
  }

  const formatFileSize = (bytes) => {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`
    return `${Math.round(bytes / (1024 * 1024))} MB`
  }

  return (
    <div className="file-tree-pane">
      <PanelGroup direction="vertical">
        {/* File Tree */}
        <Panel defaultSize={40} minSize={25}>
          <div className="file-tree-section">
            <div className="pane-header">
              <div className="header-title">
                <Folder size={16} />
                <span>File Explorer</span>
              </div>
            </div>
            
            <div className="file-tree-content">
              {fileTree.length > 0 ? (
                fileTree.map(node => renderFileNode(node))
              ) : (
                <div className="empty-state">
                  <Folder size={32} />
                  <p>No files found</p>
                </div>
              )}
            </div>
          </div>
        </Panel>

        <PanelResizeHandle className="resize-handle-vertical" />

        {/* Code Editor */}
        <Panel defaultSize={60} minSize={35}>
          <div className="editor-section">
            <div className="pane-header">
              <div className="header-title">
                <File size={16} />
                <span>{selectedFile || 'No file selected'}</span>
              </div>
              {hasUnsavedChanges && selectedFile && (
                <button
                  className="save-button"
                  onClick={handleSave}
                  title="Save file"
                >
                  <Save size={16} />
                  Save
                </button>
              )}
            </div>
            
            <div className="editor-content">
              {selectedFile ? (
                <Editor
                  height="100%"
                  defaultLanguage="python"
                  value={editorContent}
                  onChange={handleEditorChange}
                  theme="vs-dark"
                  options={{
                    minimap: { enabled: false },
                    fontSize: 14,
                    lineNumbers: 'on',
                    wordWrap: 'on',
                    automaticLayout: true,
                  }}
                />
              ) : (
                <div className="editor-placeholder">
                  <File size={48} />
                  <h3>No File Selected</h3>
                  <p>Select a file from the file tree to view and edit its contents</p>
                </div>
              )}
            </div>
          </div>
        </Panel>
      </PanelGroup>
    </div>
  )
}

export default FileTreePane

