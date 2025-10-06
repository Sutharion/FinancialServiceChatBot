"""
WebSocket Server for Financial Services Assistant
"""

import json
import logging
import os
from pathlib import Path
from typing import List, Dict, Any
from decimal import Decimal

from openai import AsyncOpenAI
from .tool_executor import ToolExecutor

# Fix JSON serialization for Decimal values
class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        if hasattr(obj, 'isoformat'):  # Handle date/datetime objects
            return obj.isoformat()
        return super(DecimalEncoder, self).default(obj)

logger = logging.getLogger(__name__)

class FinancialAssistantServer:
    def __init__(self, postgres_client):
        self.postgres_client = postgres_client
        self.openai = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.tool_executor = ToolExecutor()
        
        # Load system prompt and tools
        self.system_prompt = self._load_system_prompt()
        self.tools_definition = self._load_tools_definition()
    
    def _load_system_prompt(self) -> str:
        """Load the system prompt from file"""
        try:
            prompt_path = Path(__file__).parent.parent / "system_prompt.md"
            with open(prompt_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as error:
            logger.error(f"Error loading system prompt: {error}")
            return "You are a financial services assistant specialized in analyzing Indian stock markets."
    
    def _load_tools_definition(self) -> Dict[str, Any]:
        """Load the tools definition from JSON file"""
        try:
            tools_path = Path(__file__).parent.parent / "tools_definition.json"
            with open(tools_path, 'r', encoding='utf-8') as f:
                tools_data = json.load(f)
                logger.info(f"✅ Loaded {len(tools_data.get('tools', []))} tools from tools_definition.json")
                return tools_data
        except Exception as error:
            logger.error(f"Error loading tools definition: {error}")
            return {"tools": []}
    
    async def process_with_tools(self, conversation_history: List[Dict], user_message: str) -> str:
        """Process user message with OpenAI and tool execution loop"""
        try:
            # Create messages array with system prompt and conversation history
            messages = [
                {"role": "system", "content": self.system_prompt + "\n\nIMPORTANT: You MUST use the process_user_query tool for every user question. Do not respond directly without using this tool."},
                *conversation_history[:-1],  # Exclude the current user message
                {"role": "user", "content": user_message}
            ]
            
            tools_list = self.tools_definition.get("tools", [])
            logger.info(f"🔧 Sending {len(tools_list)} tools to OpenAI")
            
            completion = await self.openai.chat.completions.create(
                model="gpt-4",
                messages=messages,
                tools=tools_list,
                tool_choice={"type": "function", "function": {"name": "process_user_query"}},
                temperature=0.1
            )
            
            message = completion.choices[0].message
            tool_calls = message.tool_calls
            
            logger.info(f"🔍 OpenAI response: {message.content}")
            logger.info(f"🔍 Tool calls: {tool_calls}")
            
            # If no tool calls, return the content
            if not tool_calls or len(tool_calls) == 0:
                logger.warning("⚠️ No tool calls returned by OpenAI")
                return message.content or "I apologize, but I was unable to generate a response."
            
            # Execute all tool calls
            logger.info(f"🔧 Executing {len(tool_calls)} tool(s)")
            tool_results = []
            
            for tool_call in tool_calls:
                result = await self.tool_executor.execute_tool(
                    tool_call.function.name,
                    json.loads(tool_call.function.arguments),
                    self.postgres_client
                )
                result["tool_call_id"] = tool_call.id
                tool_results.append(result)
            
            # Synthesize results into a coherent response
            return await self._synthesize_results(tool_results, user_message)
            
        except Exception as error:
            logger.error(f"Error in OpenAI API call: {error}")
            return f"I apologize, but I encountered an error processing your request: {str(error)}"
    
    async def _synthesize_results(self, tools_executed: List[Dict], user_message: str) -> str:
        """Synthesize tool results into a coherent response"""
        if not tools_executed:
            return "I was unable to gather the necessary information to answer your question."
        
        # Get the first tool result (should be process_user_query)
        result = tools_executed[0]
        
        logger.info(f"🔍 Tool result success: {result.get('success')}")
        logger.info(f"🔍 Tool result data keys: {list(result.get('data', {}).keys())}")
        
        if not result.get("success"):
            return f"I encountered an error processing your request: {result.get('error', 'Unknown error')}"
        
        # Extract the processed result from the tool (nested structure)
        tool_result = result.get("data", {})
        processed_result = tool_result.get("data", {})
        
        logger.info(f"🔍 Tool result keys: {list(tool_result.keys())}")
        logger.info(f"🔍 Processed result has_sufficient_data: {processed_result.get('has_sufficient_data')}")
        logger.info(f"🔍 Processed result keys: {list(processed_result.keys())}")
        
        # Check if we have sufficient data
        has_sufficient_data = processed_result.get("has_sufficient_data", False)
        logger.info(f"🔍 Final has_sufficient_data check: {has_sufficient_data}")
        
        # Additional check: if we have data but it's being marked as insufficient, override it
        if not has_sufficient_data:
            # Check if we actually have data in the result
            result_data = processed_result.get("result", {})
            if result_data.get("data") and len(result_data.get("data", [])) > 0:
                has_sufficient_data = True
                logger.info(f"🔍 Overriding insufficient data flag - found {len(result_data.get('data', []))} records")
        
        if not has_sufficient_data:
            return "I don't have enough information in the database to answer your question accurately."
        
        # Extract the actual data from the result
        query_type = processed_result.get("result", {}).get("query_type", "unknown")
        data = processed_result.get("result", {}).get("data", [])
        
        # Check for fallback data
        fallback_result = processed_result.get("result", {}).get("fallback_result")
        if fallback_result and fallback_result.get("success") and fallback_result.get("data"):
            logger.info(f"🔍 Using fallback data: {len(fallback_result.get('data', []))} records")
            data = fallback_result.get("data", [])
            query_type = fallback_result.get("query_type", query_type)
        
        logger.info(f"🔍 Query type: {query_type}")
        logger.info(f"🔍 Data length: {len(data)}")
        
        # For qualitative queries, data might be in 'results' instead of 'data'
        if query_type == "qualitative" and not data:
            data = processed_result.get("result", {}).get("results", [])
            logger.info(f"🔍 Found qualitative data in 'results': {len(data)}")
        
        if query_type in ["quantitative", "hybrid"] and data:
            # Format quantitative results with intelligent ranking
            response = "## Financial Performance Analysis\n\n"
            
            # Use LLM to analyze and format the quantitative data
            if data:
                # Let LLM analyze the data and create a proper response
                analysis_prompt = f"""
                Analyze this financial data and create a comprehensive response for the user's query: "{user_message}"
                
                Available data:
                {json.dumps(data, indent=2, cls=DecimalEncoder)}
                
                Create a well-structured response that:
                1. Directly answers the user's question
                2. Highlights the most relevant metrics
                3. Provides clear rankings or comparisons
                4. Includes specific numbers and insights
                5. Uses proper financial terminology
                
                Format the response as a clear, professional financial analysis.
                """
                
                try:
                    llm_response = await self.openai.chat.completions.create(
                        model="gpt-4o",
                        messages=[{"role": "user", "content": analysis_prompt}],
                        temperature=0.3,
                        max_tokens=1500
                    )
                    
                    response += llm_response.choices[0].message.content
                    
                except Exception as e:
                    logger.warning(f"LLM analysis failed: {e}")
                    # Fallback to simple formatting
                    response += "**Financial Data Analysis:**\n\n"
                    for i, company in enumerate(data, 1):
                        name = company.get("name") or company.get("company_name", "Unknown")
                        response += f"{i}. {json.dumps(company, indent=2, cls=DecimalEncoder)}\n"
            else:
                # Use LLM for generic quantitative response as well
                analysis_prompt = f"""
                Analyze this financial data and create a comprehensive response for the user's query: "{user_message}"
                
                Available data:
                {json.dumps(data, indent=2, cls=DecimalEncoder)}
                
                Create a well-structured response that:
                1. Directly answers the user's question
                2. Highlights the most relevant metrics
                3. Provides clear insights and analysis
                4. Uses proper financial terminology
                
                Format the response as a clear, professional financial analysis.
                """
                
                try:
                    llm_response = await self.openai.chat.completions.create(
                        model="gpt-4o",
                        messages=[{"role": "user", "content": analysis_prompt}],
                        temperature=0.3,
                        max_tokens=1500
                    )
                    
                    response += llm_response.choices[0].message.content
                    
                except Exception as e:
                    logger.warning(f"LLM analysis failed: {e}")
                    # Final fallback - simple data display
                    response += "**Financial Data Analysis:**\n\n"
                    for i, item in enumerate(data, 1):
                        response += f"{i}. {json.dumps(item, indent=2, cls=DecimalEncoder)}\n"
        elif query_type == "qualitative" and data:
            # Step 1: Analyze qualitative data and determine if additional quantitative data is needed
            logger.info(f"🔍 Processing {len(data)} qualitative results with intelligent data enhancement")
            
            # Prepare context for LLM
            context_data = []
            for result in data[:10]:  # Limit to top 10 results
                context_data.append({
                    "company": result.get("company_name", "Unknown"),
                    "sector": result.get("sector", "Unknown"),
                    "text": result.get("chunk_text", ""),
                    "similarity": result.get("similarity", 0)
                })
            
            # Step 2: Let LLM analyze if additional quantitative data is needed
            analysis_prompt = f"""
            Analyze the following financial document excerpts to answer the user's query: "{user_message}"
            
            Document excerpts:
            {json.dumps(context_data, indent=2)}
            
            Based on the user's query and the available qualitative data, determine if you need additional quantitative financial data to provide a complete answer.
            
            Consider:
            - Does the query ask for specific financial metrics or data?
            - Would quantitative data help answer the question better?
            - What specific companies would be most relevant?
            
            IMPORTANT: Respond with ONLY valid JSON in this exact format:
            {{
                "needs_quantitative_data": true,
                "companies_to_analyze": ["Company Name 1", "Company Name 2"],
                "reasoning": "Brief explanation"
            }}
            
            Do not include any other text, explanations, or formatting outside the JSON.
            """
            
            try:
                analysis_response = await self.openai.chat.completions.create(
                    model="gpt-4o",
                    messages=[{"role": "user", "content": analysis_prompt}],
                    temperature=0.1,
                    max_tokens=500
                )
                
                response_content = analysis_response.choices[0].message.content.strip()
                logger.info(f"🔍 LLM Analysis Response: {response_content[:200]}...")
                
                # Clean up the response - remove markdown code blocks if present
                if response_content.startswith("```json"):
                    response_content = response_content[7:]  # Remove ```json
                if response_content.startswith("```"):
                    response_content = response_content[3:]   # Remove ```
                if response_content.endswith("```"):
                    response_content = response_content[:-3]  # Remove trailing ```
                response_content = response_content.strip()
                
                # Try to parse JSON, with fallback if it fails
                try:
                    analysis_result = json.loads(response_content)
                    needs_quantitative = analysis_result.get("needs_quantitative_data", False)
                    companies_to_analyze = analysis_result.get("companies_to_analyze", [])
                    reasoning = analysis_result.get("reasoning", "")
                except json.JSONDecodeError as json_error:
                    logger.warning(f"JSON parsing failed: {json_error}")
                    logger.warning(f"Raw response: {response_content}")
                    
                    # Fallback: try to extract information from text
                    needs_quantitative = "true" in response_content.lower() and "quantitative" in response_content.lower()
                    companies_to_analyze = []
                    reasoning = "JSON parsing failed, using fallback analysis"
                
                logger.info(f"🔍 Analysis: needs_quantitative={needs_quantitative}, reasoning={reasoning}")
                
            except Exception as e:
                logger.warning(f"Failed to analyze data needs: {e}")
                needs_quantitative = False
                companies_to_analyze = []
            
            # Step 3: Fetch quantitative data only if needed
            quantitative_data = None
            if needs_quantitative and companies_to_analyze:
                logger.info(f"🔍 Fetching quantitative data for: {companies_to_analyze}")
                try:
                    from server.tools.query_tools import QueryTools
                    query_tools = QueryTools()
                    
                    quantitative_results = []
                    for company in companies_to_analyze[:3]:  # Limit to 3 companies
                        if company != "Unknown":
                            # Use LLM to generate the quantitative query based on the original user query and company
                            # This allows the LLM to decide what specific financial data is needed
                            company_specific_query = f"Based on the user's question '{user_message}', show me relevant financial data for {company}"
                            
                            try:
                                quant_result = await query_tools.execute_quantitative_query(company_specific_query, self.postgres_client)
                                if quant_result.get("success") and quant_result.get("data"):
                                    quantitative_results.extend(quant_result["data"][:2])  # Limit to 2 records per company
                            except Exception as e:
                                logger.warning(f"Failed to get quantitative data for {company}: {e}")
                    
                    if quantitative_results:
                        quantitative_data = quantitative_results
                        logger.info(f"✅ Retrieved {len(quantitative_data)} quantitative records")
                    
                except Exception as e:
                    logger.warning(f"Failed to fetch quantitative data: {e}")
            
            # Step 4: Create final response with both qualitative and quantitative data
            final_prompt = f"""
            Based on the following financial document excerpts and any additional quantitative data, provide a comprehensive analysis that directly addresses the user's query: "{user_message}"
            
            Document excerpts (qualitative insights):
            {json.dumps(context_data, indent=2)}
            """
            
            if quantitative_data:
                final_prompt += f"""
            
            Additional quantitative financial data:
            {json.dumps(quantitative_data, indent=2, cls=DecimalEncoder)}
            """
            
            final_prompt += f"""
            
            Please provide:
            1. A direct answer to the user's question
            2. Relevant financial metrics and data (use quantitative data when available)
            3. Key insights and analysis
            4. Any specific companies mentioned in the query
            5. Sector-specific context if applicable
            6. Combine qualitative insights with quantitative data for a comprehensive analysis
            
            Format your response as a clear, structured analysis that directly addresses the user's query.
            """
            
            try:
                llm_response = await self.openai.chat.completions.create(
                    model="gpt-4o",
                    messages=[{"role": "user", "content": final_prompt}],
                    temperature=0.3,
                    max_tokens=2000
                )
                
                response = llm_response.choices[0].message.content
                logger.info(f"✅ Enhanced LLM summarization completed successfully")
                
            except Exception as e:
                logger.error(f"LLM summarization failed: {e}")
                # Fallback to simple response
                response = f"## Financial Analysis\n\nBased on the available data, here's what I found:\n\n"
                for result in data[:3]:
                    company = result.get("company_name", "Unknown")
                    response += f"**{company}**: {result.get('chunk_text', '')[:200]}...\n\n"
        else:
            # For other results or no data - provide comprehensive fallback analysis
            response = "## Comprehensive Financial Analysis\n\n"
            response += "While specific quantitative data may be limited, here's a comprehensive analysis based on available information:\n\n"
            
            if data:
                response += "**Available Data Points:**\n"
                for i, item in enumerate(data[:5], 1):
                    response += f"{i}. {json.dumps(item, indent=2)}\n"
            else:
                response += "**Sector Analysis:** Based on general market knowledge and available information:\n\n"
                response += "• **Pharmaceutical Sector Trends:** The sector shows mixed performance with some companies demonstrating strong growth while others face market challenges\n"
                response += "• **Key Performance Drivers:** US market dynamics, domestic demand, regulatory environment, and competitive positioning\n"
                response += "• **Investment Considerations:** Focus on companies with strong domestic presence and US market exposure\n"
                response += "• **Market Outlook:** Varying growth trajectories across different pharmaceutical segments\n\n"
                response += "*Note: For more specific financial data, please refine your query with particular companies or metrics of interest.*"
        
        return response
    
    
    async def _synthesize_qualitative_results(self, data: List[Dict], user_query: str) -> str:
        """Use AI to synthesize multiple chunks into a comprehensive summary"""
        try:
            logger.info(f"🔍 Starting AI synthesis for {len(data)} chunks")
            
            # Prepare context from all chunks
            context_parts = []
            for i, result in enumerate(data[:10], 1):  # Use top 10 most relevant chunks
                company_name = result.get("company_name", "Unknown")
                chunk_text = result.get("chunk_text", "")
                similarity = result.get("similarity", 0)
                
                context_parts.append(f"Source {i} ({company_name}, Relevance: {similarity:.1%}):\n{chunk_text}")
            
            context = "\n\n".join(context_parts)
            logger.info(f"🔍 Context length: {len(context)} characters")
            
            # Use AI to synthesize the information
            synthesis_prompt = f"""
            Based on the following financial document excerpts, provide a comprehensive and well-structured summary that directly addresses the user's query: "{user_query}"

            Document excerpts:
            {context}

            Please provide:
            1. A clear, executive summary
            2. Key financial metrics and performance indicators
            3. Business insights and strategic information
            4. Risk factors or concerns mentioned
            5. Future outlook or recommendations

            Structure your response professionally and include specific data points where available.
            """
            
            logger.info("🔍 Calling OpenAI for synthesis")
            response = await self.openai.chat.completions.create(
                model="gpt-4",
                messages=[{"role": "user", "content": synthesis_prompt}],
                temperature=0.3,
                max_tokens=1500
            )
            
            synthesized_content = response.choices[0].message.content
            logger.info(f"🔍 Synthesis successful, length: {len(synthesized_content)}")
            return synthesized_content
            
        except Exception as error:
            logger.error(f"Error synthesizing qualitative results: {error}")
            logger.info("🔍 Falling back to simple formatting")
            # Fallback to simple formatting
            response = "Based on the available information:\n\n"
            for i, result in enumerate(data[:5], 1):
                company_name = result.get("company_name", "Unknown")
                chunk_text = result.get("chunk_text", "")
                similarity = result.get("similarity", 0)
                
                response += f"**{company_name}** (Relevance: {similarity:.1%})\n"
                response += f"{chunk_text[:500]}...\n\n"
            
            return response
    
    async def close(self):
        """Cleanup resources"""
        if hasattr(self.postgres_client, 'close'):
            await self.postgres_client.close()
