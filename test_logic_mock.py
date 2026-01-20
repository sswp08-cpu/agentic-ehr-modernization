"""
Local verification script for MCP Server logic.
Mocks the database layer to test MCP server handlers, validation, and error paths
without requiring active Docker/PostgreSQL.
"""

import asyncio
import unittest
from unittest.mock import MagicMock, patch, AsyncMock
from mcp_server import _handle_get_patient_by_id, _handle_search_patients
from database import ValidationError, DatabaseError, ConnectionError, QueryError

class TestMCPServerLogic(unittest.IsolatedAsyncioTestCase):
    
    async def test_get_patient_validation(self):
        """Test validation for get_patient_by_id"""
        # Test empty ID
        with self.assertRaisesRegex(ValidationError, "patient_id is required"):
            await _handle_get_patient_by_id({})
            
    async def test_search_patients_validation(self):
        """Test validation for search_patients"""
        # Test empty query
        with self.assertRaisesRegex(ValidationError, "name_fragment is required"):
            await _handle_search_patients({})
            
    @patch('mcp_server.get_database')
    async def test_get_patient_success(self, mock_get_db):
        """Test successful patient retrieval"""
        # Setup mock db
        mock_db = AsyncMock()
        mock_db.get_patient_by_id.return_value = {
            "patient_id": "P001",
            "first_name": "John",
            "last_name": "Doe"
        }
        mock_get_db.return_value = mock_db
        
        # Execute
        result = await _handle_get_patient_by_id({"patient_id": "P001"})
        
        # Verify
        self.assertTrue(result["success"])
        self.assertEqual(result["data"]["patient_id"], "P001")
        mock_db.get_patient_by_id.assert_called_with("P001")

    @patch('mcp_server.get_database')
    async def test_search_patients_success(self, mock_get_db):
        """Test successful search"""
        # Setup mock db
        mock_db = AsyncMock()
        expected_data = [
            {"patient_id": "P001", "first_name": "John", "last_name": "Doe"}
        ]
        mock_db.search_patients.return_value = expected_data
        mock_get_db.return_value = mock_db
        
        # Execute
        result = await _handle_search_patients({"name_fragment": "John"})
        
        # Verify
        self.assertTrue(result["success"])
        self.assertEqual(len(result["data"]), 1)
        self.assertEqual(result["count"], 1)
        mock_db.search_patients.assert_called_with("John", 10) # default limit

    @patch('mcp_server.get_database')
    async def test_database_connection_error(self, mock_get_db):
        """Test handling of DB connection errors"""
        mock_get_db.side_effect = ConnectionError("DB is down")
        
        # We expect the exception to bubble up to the tool handler wrapper
        with self.assertRaises(ConnectionError):
            await _handle_get_patient_by_id({"patient_id": "P001"})

if __name__ == '__main__':
    unittest.main()
