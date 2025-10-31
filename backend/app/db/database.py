
import sqlite3
import json
from datetime import datetime
from typing import List, Optional, Dict, Any
from pathlib import Path
import logging

from app.models.conversation import Conversation, Message, ConversationWithMessages

logger = logging.getLogger(__name__)


class Database:
    """SQLite database handler for conversations and messages"""
    
    def __init__(self, db_path: str = "data/agent.db"):
        """
        Initialize database connection and create tables if they don't exist
        
        Args:
            db_path: Path to SQLite database file
        """
        # Ensure directory exists
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        
        self.db_path = db_path
        self.connection = sqlite3.connect(db_path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self._create_tables()
        logger.info(f"Database initialized at {db_path}")
    
    def _create_tables(self):
        """Create database tables if they don't exist"""
        cursor = self.connection.cursor()
        
        # Conversations table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Messages table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                tool_calls TEXT,
                tool_call_id TEXT,
                name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            )
        """)
        
        self.connection.commit()
        logger.info("Database tables created successfully")
    
    def create_conversation(self, title: str = "New Conversation") -> Conversation:
        """
        Create a new conversation
        
        Args:
            title: Conversation title
            
        Returns:
            Created Conversation object
        """
        cursor = self.connection.cursor()
        cursor.execute(
            "INSERT INTO conversations (title) VALUES (?)",
            (title,)
        )
        self.connection.commit()
        
        conversation_id = cursor.lastrowid
        return self.get_conversation(conversation_id)
    
    def get_conversation(self, conversation_id: int) -> Optional[Conversation]:
        """
        Get a conversation by ID
        
        Args:
            conversation_id: Conversation ID
            
        Returns:
            Conversation object or None if not found
        """
        cursor = self.connection.cursor()
        cursor.execute(
            "SELECT * FROM conversations WHERE id = ?",
            (conversation_id,)
        )
        row = cursor.fetchone()
        
        if row:
            return Conversation(
                id=row["id"],
                title=row["title"],
                created_at=datetime.fromisoformat(row["created_at"]),
                updated_at=datetime.fromisoformat(row["updated_at"])
            )
        return None
    
    def get_all_conversations(self) -> List[Conversation]:
        """
        Get all conversations ordered by updated_at DESC
        
        Returns:
            List of Conversation objects
        """
        cursor = self.connection.cursor()
        cursor.execute(
            "SELECT * FROM conversations ORDER BY updated_at DESC"
        )
        rows = cursor.fetchall()
        
        return [
            Conversation(
                id=row["id"],
                title=row["title"],
                created_at=datetime.fromisoformat(row["created_at"]),
                updated_at=datetime.fromisoformat(row["updated_at"])
            )
            for row in rows
        ]
    
    def update_conversation_title(self, conversation_id: int, title: str) -> bool:
        """
        Update conversation title
        
        Args:
            conversation_id: Conversation ID
            title: New title
            
        Returns:
            True if successful, False otherwise
        """
        cursor = self.connection.cursor()
        cursor.execute(
            "UPDATE conversations SET title = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (title, conversation_id)
        )
        self.connection.commit()
        return cursor.rowcount > 0
    
    def delete_conversation(self, conversation_id: int) -> bool:
        """
        Delete a conversation and all its messages
        
        Args:
            conversation_id: Conversation ID
            
        Returns:
            True if successful, False otherwise
        """
        cursor = self.connection.cursor()
        cursor.execute(
            "DELETE FROM conversations WHERE id = ?",
            (conversation_id,)
        )
        self.connection.commit()
        return cursor.rowcount > 0
    
    def add_message(
        self,
        conversation_id: int,
        role: str,
        content: str,
        tool_calls: Optional[List[Dict[str, Any]]] = None,
        tool_call_id: Optional[str] = None,
        name: Optional[str] = None
    ) -> Message:
        """
        Add a message to a conversation
        
        Args:
            conversation_id: Conversation ID
            role: Message role ('user', 'assistant', 'system', 'tool')
            content: Message content
            tool_calls: Optional list of tool calls
            tool_call_id: Optional tool call ID for tool responses
            name: Optional name (e.g., tool name)
            
        Returns:
            Created Message object
        """
        cursor = self.connection.cursor()
        
        # Serialize tool_calls if provided
        tool_calls_json = json.dumps(tool_calls) if tool_calls else None
        
        cursor.execute(
            """
            INSERT INTO messages (conversation_id, role, content, tool_calls, tool_call_id, name)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (conversation_id, role, content, tool_calls_json, tool_call_id, name)
        )
        self.connection.commit()
        
        # Update conversation's updated_at timestamp
        cursor.execute(
            "UPDATE conversations SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (conversation_id,)
        )
        self.connection.commit()
        
        message_id = cursor.lastrowid
        return self.get_message(message_id)
    
    def get_message(self, message_id: int) -> Optional[Message]:
        """
        Get a message by ID
        
        Args:
            message_id: Message ID
            
        Returns:
            Message object or None if not found
        """
        cursor = self.connection.cursor()
        cursor.execute(
            "SELECT * FROM messages WHERE id = ?",
            (message_id,)
        )
        row = cursor.fetchone()
        
        if row:
            return Message(
                id=row["id"],
                conversation_id=row["conversation_id"],
                role=row["role"],
                content=row["content"],
                tool_calls=row["tool_calls"],
                tool_call_id=row["tool_call_id"],
                name=row["name"],
                created_at=datetime.fromisoformat(row["created_at"])
            )
        return None
    
    def get_conversation_messages(self, conversation_id: int) -> List[Message]:
        """
        Get all messages for a conversation
        
        Args:
            conversation_id: Conversation ID
            
        Returns:
            List of Message objects
        """
        cursor = self.connection.cursor()
        cursor.execute(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
            (conversation_id,)
        )
        rows = cursor.fetchall()
        
        return [
            Message(
                id=row["id"],
                conversation_id=row["conversation_id"],
                role=row["role"],
                content=row["content"],
                tool_calls=row["tool_calls"],
                tool_call_id=row["tool_call_id"],
                name=row["name"],
                created_at=datetime.fromisoformat(row["created_at"])
            )
            for row in rows
        ]
    
    def get_conversation_with_messages(self, conversation_id: int) -> Optional[ConversationWithMessages]:
        """
        Get a conversation with all its messages
        
        Args:
            conversation_id: Conversation ID
            
        Returns:
            ConversationWithMessages object or None if not found
        """
        conversation = self.get_conversation(conversation_id)
        if not conversation:
            return None
        
        messages = self.get_conversation_messages(conversation_id)
        
        return ConversationWithMessages(
            **conversation.model_dump(),
            messages=messages
        )
    
    def close(self):
        """Close database connection"""
        self.connection.close()
        logger.info("Database connection closed")
