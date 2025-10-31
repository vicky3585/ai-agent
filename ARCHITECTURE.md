
# AI Agent Framework - Architecture Documentation

## Overview

This document describes the architecture and design decisions of the AI Agent Framework.

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         Frontend (React)                     │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────────┐   │
│  │  Sidebar    │  │ ChatInterface│  │  API Service     │   │
│  │  Component  │  │  Component   │  │  (axios)         │   │
│  └─────────────┘  └──────────────┘  └──────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                            │ HTTP/REST
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                      Backend (FastAPI)                       │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              API Layer (Routers)                     │    │
│  │  ┌──────────────────┐    ┌──────────────────────┐  │    │
│  │  │ Conversations    │    │     Chat             │  │    │
│  │  │ Endpoints        │    │     Endpoints        │  │    │
│  │  └──────────────────┘    └──────────────────────┘  │    │
│  └─────────────────────────────────────────────────────┘    │
│                            │                                 │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              Core Agent Logic                        │    │
│  │  ┌─────────────────────────────────────────────┐   │    │
│  │  │        AIAgent (OpenAI Integration)         │   │    │
│  │  │  - Message formatting                       │   │    │
│  │  │  - Tool calling coordination                │   │    │
│  │  │  - Response handling                        │   │    │
│  │  └─────────────────────────────────────────────┘   │    │
│  └─────────────────────────────────────────────────────┘    │
│                            │                                 │
│  ┌─────────────────────────────────────────────────────┐    │
│  │           Tool System (Plugin Architecture)          │    │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────────────┐  │    │
│  │  │FileSystem│  │Code Exec │  │  Web Search      │  │    │
│  │  │   Tool   │  │  Tool    │  │    Tool          │  │    │
│  │  └──────────┘  └──────────┘  └──────────────────┘  │    │
│  │                  ToolRegistry                        │    │
│  └─────────────────────────────────────────────────────┘    │
│                            │                                 │
│  ┌─────────────────────────────────────────────────────┐    │
│  │            Database Layer (SQLite)                   │    │
│  │  - Conversations                                     │    │
│  │  - Messages                                          │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
                     ┌─────────────┐
                     │   OpenAI    │
                     │     API     │
                     └─────────────┘
```

## Component Details

### Frontend

#### Components
- **App.jsx**: Main application component, manages state and routing
- **Sidebar.jsx**: Conversation list and management
- **ChatInterface.jsx**: Main chat UI with message display and input

#### Services
- **api.js**: Axios-based API client for backend communication

#### State Management
- React hooks (useState, useEffect) for local state
- Prop drilling for component communication
- Can be extended with Context API or Redux for complex state

### Backend

#### API Layer (FastAPI)

**Conversations Router** (`api/conversations.py`)
- `POST /api/conversations/` - Create conversation
- `GET /api/conversations/` - List all conversations
- `GET /api/conversations/{id}` - Get conversation with messages
- `PUT /api/conversations/{id}` - Update conversation
- `DELETE /api/conversations/{id}` - Delete conversation

**Chat Router** (`api/chat.py`)
- `POST /api/chat/` - Send message and get response
- Handles tool calling loop
- Manages message persistence

#### Core Logic

**AIAgent** (`api/agent.py`)
The central coordinator that:
1. Formats messages for OpenAI
2. Sends requests with tool definitions
3. Receives responses with potential tool calls
4. Coordinates tool execution
5. Sends tool results back to OpenAI
6. Returns final response

**Message Flow**:
```
User Message → Database → AIAgent → OpenAI
                                        ↓
                                  Tool Calls?
                                        ↓
                                   Yes / No
                                    ↓       ↓
                            Tool Execution  Final Response
                                    ↓           ↓
                            Tool Results → OpenAI
                                            ↓
                                    Final Response
                                            ↓
                                        Database
```

#### Tool System

**Base Tool** (`tools/base.py`)
Abstract base class defining:
- `name`: Tool identifier
- `description`: What the tool does
- `parameters`: JSON Schema for parameters
- `execute()`: Tool execution logic
- `to_openai_function()`: Convert to OpenAI format

**Tool Registry** (`tools/tool_registry.py`)
- Manages available tools
- Provides tools to OpenAI
- Routes execution requests
- Easy plugin system

**Built-in Tools**:

1. **FileSystemTool**: Sandboxed file operations
   - Operations: read, write, list, delete, mkdir
   - Base directory: `/tmp/agent_files`
   - Path validation to prevent escape

2. **CodeExecutionTool**: Python code execution
   - Timeout protection
   - Output capture (stdout/stderr)
   - Restricted environment
   - Error handling

3. **WebSearchTool**: DuckDuckGo search
   - Query-based search
   - Result formatting
   - Configurable result count

#### Database Layer

**Database** (`db/database.py`)
SQLite wrapper providing:
- Connection management
- Conversation CRUD operations
- Message CRUD operations
- Automatic timestamps
- Foreign key constraints

**Schema**:
```sql
conversations (
    id INTEGER PRIMARY KEY,
    title TEXT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
)

messages (
    id INTEGER PRIMARY KEY,
    conversation_id INTEGER,
    role TEXT,
    content TEXT,
    tool_calls TEXT,
    tool_call_id TEXT,
    name TEXT,
    created_at TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id)
)
```

## Design Patterns

### Plugin Architecture (Tools)
Tools follow the plugin pattern:
1. Inherit from BaseTool
2. Implement required methods
3. Register with ToolRegistry
4. Automatically available to AI

### Repository Pattern (Database)
Database class abstracts data access:
- Encapsulates SQL queries
- Provides clean API
- Easy to swap implementations
- Testable

### Dependency Injection
Components receive dependencies:
- Database instance
- Tool registry
- OpenAI client
- Makes testing easier

## Configuration

### Environment Variables
Settings managed through Pydantic Settings:
- Type validation
- Default values
- Environment variable loading
- `.env` file support

### Logging
Structured logging:
- Multiple handlers (console, file)
- Log levels
- Component-specific loggers

## Security Considerations

### Sandboxing
- File operations restricted to specific directory
- Path validation prevents directory traversal
- Code execution has timeout limits

### Input Validation
- Pydantic models validate all inputs
- Type checking
- Required field enforcement

### Error Handling
- Try-catch blocks around critical operations
- Graceful degradation
- Error logging
- User-friendly error messages

## Scalability Considerations

### Current Limitations
- SQLite (single-file database)
- No horizontal scaling
- Single process

### Scaling Path
1. **Database**: Migrate to PostgreSQL/MySQL
2. **State**: Add Redis for session management
3. **Queue**: Add Celery for async tasks
4. **Deployment**: Multiple instances with load balancer
5. **Storage**: S3 for file operations
6. **Caching**: Add response caching

## Extension Points

### Adding New Tools
1. Create tool class inheriting BaseTool
2. Implement name, description, parameters, execute
3. Register in ToolRegistry
4. No frontend changes needed

### Adding Authentication
1. Add auth middleware to FastAPI
2. Add user table to database
3. Associate conversations with users
4. Add login/logout endpoints
5. Update frontend with auth state

### Adding Streaming
1. Update OpenAI call to stream
2. Create SSE endpoint in FastAPI
3. Update frontend to handle SSE
4. Display tokens as they arrive

### Multi-Model Support
1. Add model selection to conversation
2. Update AIAgent to use conversation's model
3. Add model selector in UI
4. Store model in database

## Testing Strategy

### Unit Tests
- Tool execution
- Database operations
- Message formatting
- Configuration loading

### Integration Tests
- API endpoints
- Tool calling flow
- Database persistence
- OpenAI integration (mocked)

### E2E Tests
- Frontend interactions
- Complete conversation flow
- Tool calling scenarios

## Performance Optimization

### Current Performance
- Fast for typical usage
- Latency depends on OpenAI API
- Database operations are quick

### Optimization Opportunities
1. **Caching**: Cache OpenAI responses
2. **Connection Pooling**: Reuse HTTP connections
3. **Lazy Loading**: Load messages on demand
4. **Pagination**: Limit message retrieval
5. **Indexing**: Add database indexes
6. **Compression**: Compress API responses

## Monitoring & Observability

### Logging
- Application logs in `logs/agent.log`
- Structured logging format
- Log levels for filtering

### Metrics (Future)
- Request duration
- Tool execution time
- Error rates
- Token usage
- Active conversations

### Tracing (Future)
- Request tracing
- Tool execution tracing
- Database query tracing

## Deployment

### Docker Deployment
- Multi-container setup
- Volume persistence
- Network isolation
- Easy updates

### Environment-Specific Config
- Development: Auto-reload, debug logs
- Production: No reload, info logs, optimizations

## Future Enhancements

### Features
- Message streaming
- Voice input/output
- Image generation tools
- Multi-modal support
- Team collaboration
- Tool marketplace

### Technical
- GraphQL API
- WebSocket support
- Message queueing
- Distributed tracing
- Automated testing
- CI/CD pipeline

---

This architecture provides a solid foundation for building and extending an AI agent system while maintaining code quality, security, and performance.
