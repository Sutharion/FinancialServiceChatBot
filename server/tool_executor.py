"""
Clean Tool Executor for Financial Services Assistant
Only handles the new intelligent query system
"""

import json
import logging
from typing import Dict, Any

from .tools.query_tools import QueryTools

logger = logging.getLogger(__name__)

class ToolExecutor:
    def __init__(self):
        self.query_tools = QueryTools()
    
    async def execute_tool(self, tool_name: str, parameters: Dict[str, Any], postgres_client) -> Dict[str, Any]:
        """Execute a tool with the given parameters"""
        logger.info(f"🔧 Executing tool: {tool_name} with parameters: {parameters}")
        
        try:
            result = None
            
            if tool_name == "process_user_query":
                result = await self.query_tools.process_user_query(
                    parameters.get("user_query"),
                    postgres_client
                )
            else:
                raise ValueError(f"Unknown tool: {tool_name}")
            
            return {
                "success": True,
                "tool_name": tool_name,
                "data": result,
                "timestamp": str(__import__("asyncio").get_event_loop().time())
            }
            
        except Exception as error:
            logger.error(f"Error executing tool {tool_name}: {error}")
            return {
                "success": False,
                "tool_name": tool_name,
                "error": str(error),
                "timestamp": str(__import__("asyncio").get_event_loop().time())
            }
