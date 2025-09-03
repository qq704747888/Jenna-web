"""
GenSpark AI Developer - Chat Service
====================================

This module provides AI-powered chat functionality for the GenSpark AI Developer platform.
Supports multiple AI models including OpenAI GPT, Anthropic Claude, and local models.
"""

import asyncio
import json
import logging
from typing import Dict, List, Optional, AsyncGenerator, Union
from datetime import datetime
import openai
from anthropic import Anthropic
import aiohttp

logger = logging.getLogger(__name__)


class ChatService:
    """
    Advanced AI Chat Service with support for multiple providers and real-time streaming.
    """
    
    def __init__(self, config: Dict):
        """
        Initialize the chat service with configuration.
        
        Args:
            config: Configuration dictionary containing API keys and model settings
        """
        self.config = config
        self.openai_client = None
        self.anthropic_client = None
        self.conversation_history = {}
        
        # Initialize AI clients based on configuration
        self._initialize_clients()
        
    def _initialize_clients(self):
        """Initialize AI service clients based on configuration."""
        if self.config.get('openai_api_key'):
            openai.api_key = self.config['openai_api_key']
            self.openai_client = openai
            logger.info("OpenAI client initialized")
            
        if self.config.get('anthropic_api_key'):
            self.anthropic_client = Anthropic(api_key=self.config['anthropic_api_key'])
            logger.info("Anthropic client initialized")
    
    async def generate_response(
        self, 
        message: str, 
        user_id: str,
        model: str = "gpt-4",
        stream: bool = False,
        context: Optional[Dict] = None
    ) -> Union[str, AsyncGenerator[str, None]]:
        """
        Generate AI response for a user message.
        
        Args:
            message: User input message
            user_id: Unique user identifier
            model: AI model to use
            stream: Whether to stream the response
            context: Additional context for the conversation
            
        Returns:
            AI response string or async generator for streaming
        """
        try:
            # Add message to conversation history
            self._add_to_history(user_id, "user", message)
            
            # Get conversation context
            conversation = self._get_conversation_context(user_id)
            
            # Generate response based on model type
            if model.startswith('gpt'):
                response = await self._generate_openai_response(
                    conversation, model, stream, context
                )
            elif model.startswith('claude'):
                response = await self._generate_anthropic_response(
                    conversation, model, stream, context
                )
            else:
                raise ValueError(f"Unsupported model: {model}")
            
            if not stream:
                self._add_to_history(user_id, "assistant", response)
                
            return response
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return "I apologize, but I encountered an error. Please try again."
    
    async def _generate_openai_response(
        self, 
        conversation: List[Dict], 
        model: str, 
        stream: bool,
        context: Optional[Dict]
    ) -> Union[str, AsyncGenerator[str, None]]:
        """Generate response using OpenAI models."""
        if not self.openai_client:
            raise RuntimeError("OpenAI client not initialized")
        
        messages = [
            {"role": "system", "content": self._get_system_prompt(context)},
            *conversation
        ]
        
        if stream:
            return self._stream_openai_response(messages, model)
        else:
            response = await self.openai_client.ChatCompletion.acreate(
                model=model,
                messages=messages,
                max_tokens=2048,
                temperature=0.7,
            )
            return response.choices[0].message.content
    
    async def _generate_anthropic_response(
        self, 
        conversation: List[Dict], 
        model: str, 
        stream: bool,
        context: Optional[Dict]
    ) -> Union[str, AsyncGenerator[str, None]]:
        """Generate response using Anthropic Claude models."""
        if not self.anthropic_client:
            raise RuntimeError("Anthropic client not initialized")
        
        # Format conversation for Anthropic
        prompt = self._format_anthropic_prompt(conversation, context)
        
        if stream:
            return self._stream_anthropic_response(prompt, model)
        else:
            response = await self.anthropic_client.completions.create(
                model=model,
                prompt=prompt,
                max_tokens_to_sample=2048,
                temperature=0.7,
            )
            return response.completion
    
    async def _stream_openai_response(
        self, 
        messages: List[Dict], 
        model: str
    ) -> AsyncGenerator[str, None]:
        """Stream OpenAI response."""
        response = await self.openai_client.ChatCompletion.acreate(
            model=model,
            messages=messages,
            max_tokens=2048,
            temperature=0.7,
            stream=True
        )
        
        async for chunk in response:
            if chunk.choices[0].delta.get('content'):
                yield chunk.choices[0].delta.content
    
    async def _stream_anthropic_response(
        self, 
        prompt: str, 
        model: str
    ) -> AsyncGenerator[str, None]:
        """Stream Anthropic response."""
        response = await self.anthropic_client.completions.create(
            model=model,
            prompt=prompt,
            max_tokens_to_sample=2048,
            temperature=0.7,
            stream=True
        )
        
        async for chunk in response:
            if hasattr(chunk, 'completion'):
                yield chunk.completion
    
    def _get_system_prompt(self, context: Optional[Dict] = None) -> str:
        """Get system prompt for AI assistant."""
        base_prompt = """You are GenSpark AI Developer, an advanced AI assistant specialized in software development, 
        code generation, debugging, and technical problem-solving. You have expertise in multiple programming languages, 
        frameworks, and development tools. Always provide accurate, helpful, and detailed responses while being concise 
        when appropriate."""
        
        if context and context.get('specialized_mode'):
            base_prompt += f"\n\nSpecialized mode: {context['specialized_mode']}"
            
        return base_prompt
    
    def _format_anthropic_prompt(self, conversation: List[Dict], context: Optional[Dict]) -> str:
        """Format conversation for Anthropic Claude."""
        prompt = self._get_system_prompt(context) + "\n\n"
        
        for message in conversation:
            role = message['role'].upper()
            content = message['content']
            prompt += f"{role}: {content}\n\n"
            
        prompt += "ASSISTANT: "
        return prompt
    
    def _add_to_history(self, user_id: str, role: str, content: str):
        """Add message to conversation history."""
        if user_id not in self.conversation_history:
            self.conversation_history[user_id] = []
            
        self.conversation_history[user_id].append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
        
        # Keep only last 20 messages to manage memory
        if len(self.conversation_history[user_id]) > 20:
            self.conversation_history[user_id] = self.conversation_history[user_id][-20:]
    
    def _get_conversation_context(self, user_id: str) -> List[Dict]:
        """Get conversation context for user."""
        if user_id not in self.conversation_history:
            return []
            
        return [
            {"role": msg["role"], "content": msg["content"]}
            for msg in self.conversation_history[user_id]
        ]
    
    def clear_history(self, user_id: str):
        """Clear conversation history for user."""
        if user_id in self.conversation_history:
            del self.conversation_history[user_id]
            logger.info(f"Cleared conversation history for user {user_id}")
    
    def get_conversation_summary(self, user_id: str) -> Dict:
        """Get conversation summary and statistics."""
        if user_id not in self.conversation_history:
            return {"message_count": 0, "last_activity": None}
            
        history = self.conversation_history[user_id]
        return {
            "message_count": len(history),
            "last_activity": history[-1]["timestamp"] if history else None,
            "user_messages": len([msg for msg in history if msg["role"] == "user"]),
            "assistant_messages": len([msg for msg in history if msg["role"] == "assistant"])
        }


class CodeAnalysisService:
    """Service for AI-powered code analysis and generation."""
    
    def __init__(self, chat_service: ChatService):
        self.chat_service = chat_service
        
    async def analyze_code(self, code: str, language: str = "python") -> Dict:
        """
        Analyze code for issues, improvements, and suggestions.
        
        Args:
            code: Code to analyze
            language: Programming language
            
        Returns:
            Analysis results including issues, suggestions, and metrics
        """
        prompt = f"""
        Please analyze the following {language} code and provide:
        1. Code quality assessment
        2. Potential bugs or issues
        3. Performance optimization suggestions
        4. Best practices recommendations
        5. Security considerations

        Code:
        ```{language}
        {code}
        ```
        
        Please format your response as JSON with the following structure:
        {{
            "quality_score": 1-10,
            "issues": ["list of issues"],
            "suggestions": ["list of suggestions"],
            "security_notes": ["security considerations"],
            "performance_tips": ["performance improvements"]
        }}
        """
        
        response = await self.chat_service.generate_response(
            message=prompt,
            user_id="code_analysis",
            context={"specialized_mode": "code_analysis"}
        )
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {"error": "Failed to parse analysis response", "raw_response": response}
    
    async def generate_code(self, description: str, language: str = "python") -> str:
        """
        Generate code based on description.
        
        Args:
            description: Description of what the code should do
            language: Target programming language
            
        Returns:
            Generated code
        """
        prompt = f"""
        Generate {language} code that {description}.
        
        Requirements:
        - Include proper error handling
        - Add meaningful comments
        - Follow best practices for {language}
        - Make the code production-ready
        
        Please provide only the code without additional explanation.
        """
        
        return await self.chat_service.generate_response(
            message=prompt,
            user_id="code_generation",
            context={"specialized_mode": "code_generation"}
        )
    
    async def debug_code(self, code: str, error_message: str, language: str = "python") -> Dict:
        """
        Help debug code with error message.
        
        Args:
            code: Code that has issues
            error_message: Error message received
            language: Programming language
            
        Returns:
            Debugging suggestions and fixed code
        """
        prompt = f"""
        Help debug this {language} code that's producing an error:
        
        Code:
        ```{language}
        {code}
        ```
        
        Error message:
        {error_message}
        
        Please provide:
        1. Explanation of what's causing the error
        2. Step-by-step solution
        3. Corrected code
        4. Prevention tips for similar issues
        
        Format as JSON:
        {{
            "error_explanation": "explanation",
            "solution_steps": ["step1", "step2"],
            "fixed_code": "corrected code",
            "prevention_tips": ["tip1", "tip2"]
        }}
        """
        
        response = await self.chat_service.generate_response(
            message=prompt,
            user_id="code_debugging",
            context={"specialized_mode": "debugging"}
        )
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {"error": "Failed to parse debug response", "raw_response": response}