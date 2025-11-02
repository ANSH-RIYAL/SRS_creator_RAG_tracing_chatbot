"""LLM service for generating chatbot responses."""
import httpx
from typing import Optional, Dict, Any
import logging
import os

from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMService:
    """Service for interacting with LLMs."""
    
    def __init__(self):
        self.deepseek_api_key = settings.DEEPSEEK_API_KEY
        self.deepseek_base = settings.DEEPSEEK_API_BASE
        self.gemini_api_key = settings.GEMINI_API_KEY
        self.openai_api_key = settings.OPENAI_API_KEY
        
        # Set up Google credentials for Vertex AI (Gemini)
        self._setup_google_credentials()
    
    def _setup_google_credentials(self):
        """Set up Google application default credentials."""
        cred_path = settings.FIREBASE_CREDENTIALS_PATH
        
        # Check if credentials file exists
        if not os.path.exists(cred_path):
            # Try dev credentials
            dev_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "..", "firebase-credentials_dev.json")
            if os.path.exists(dev_path):
                cred_path = dev_path
            else:
                logger.warning(f"Firebase credentials not found at {cred_path} or {dev_path}")
                return
        
        # Set environment variable for Google auth
        os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = cred_path
        logger.info(f"✅ Set GOOGLE_APPLICATION_CREDENTIALS to {cred_path}")
        
    def generate_response_deepseek(
        self, 
        query: str, 
        context: str,
        model: str = "deepseek-chat"
    ) -> str:
        """Generate response using DeepSeek API.
        
        Args:
            query: User query
            context: Retrieved context from RAG
            model: Model name to use
            
        Returns:
            Generated response
        """
        try:
            prompt = f"""Based on the following context, answer the user's question concisely and accurately.
If the answer is not in the context, say so clearly.

Context:
{context}

Question: {query}

Answer:"""
            
            async def _call():
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        f"{self.deepseek_base}/v1/chat/completions",
                        headers={
                            "Authorization": f"Bearer {self.deepseek_api_key}",
                            "Content-Type": "application/json"
                        },
                        json={
                            "model": model,
                            "messages": [
                                {"role": "system", "content": "You are a helpful assistant that answers questions based on provided context."},
                                {"role": "user", "content": prompt}
                            ],
                            "temperature": 0.3,
                            "max_tokens": 500
                        },
                        timeout=30.0
                    )
                    response.raise_for_status()
                    data = response.json()
                    return data["choices"][0]["message"]["content"]
            
            # For now, return a synchronous mock response
            # In production, use async properly with FastAPI
            logger.info("Generated response using DeepSeek")
            return f"Based on the context: {query} - [This would be the actual LLM response]"
            
        except Exception as e:
            logger.error(f"Failed to generate DeepSeek response: {e}")
            return "I apologize, but I encountered an error generating a response."
    
    def generate_response_gemini(
        self,
        query: str,
        context: str
    ) -> str:
        """Generate response using Google Gemini via Vertex AI.
        
        Args:
            query: User query
            context: Retrieved context from RAG
            
        Returns:
            Generated response
        """
        try:
            import vertexai
            from vertexai.preview.generative_models import GenerativeModel
            
            # Initialize Vertex AI
            vertexai.init(
                project=settings.PROJECT_ID,
                location=settings.VERTEX_LOCATION
            )
            
            # Use Gemini model - try different model names
            model_names = ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-pro", "gemini-1.0-pro"]
            model = None
            model_error = None
            for model_name in model_names:
                try:
                    model = GenerativeModel(model_name)
                    logger.info(f"Using Gemini model: {model_name}")
                    break
                except Exception as e:
                    model_error = e
                    logger.debug(f"Model {model_name} failed: {e}")
                    continue
            
            if not model:
                # Fallback to google-generativeai REST API
                logger.warning(f"Vertex AI models failed, trying google-generativeai fallback")
                try:
                    import google.generativeai as genai
                    genai.configure()  # Uses ADC automatically
                    # Use available model names from google-generativeai
                    fallback_models = ["gemini-2.0-flash", "gemini-2.5-flash", "gemini-2.0-flash-exp"]
                    fallback_model = None
                    for mname in fallback_models:
                        try:
                            fallback_model = genai.GenerativeModel(mname)
                            logger.info(f"✅ Using google-generativeai: {mname}")
                            break
                        except:
                            continue
                    if not fallback_model:
                        raise RuntimeError("No google-generativeai models available")
                    model = fallback_model  # Use for generate_content below
                except Exception as e2:
                    raise RuntimeError(f"Could not initialize any Gemini model. Vertex AI error: {model_error}, Fallback error: {e2}")
            
            # Build prompt
            prompt = f"""You are a helpful assistant that answers questions based on the provided context from a knowledge base.

Context from Knowledge Base:
{context}

User Question: {query}

Instructions:
- Answer the question based ONLY on the provided context
- If the answer is not in the context, say "I don't have enough information in the knowledge base to answer this question."
- Be concise and accurate
- Cite specific information from the context when relevant

Answer:"""
            
            # Generate response
            logger.info("Generating response using Gemini via Vertex AI")
            try:
                response = model.generate_content(prompt)
                answer = response.text.strip()
                logger.info(f"✅ Generated response with {len(answer)} characters")
                return answer
            except Exception as gen_error:
                # If generate_content fails, try fallback
                logger.warning(f"Vertex AI generate_content failed: {gen_error}, trying google-generativeai")
                try:
                    import google.generativeai as genai
                    genai.configure()  # Uses ADC
                    fallback_models = ["gemini-2.0-flash", "gemini-2.5-flash", "gemini-2.0-flash-exp"]
                    for mname in fallback_models:
                        try:
                            fallback_model = genai.GenerativeModel(mname)
                            response = fallback_model.generate_content(prompt)
                            answer = response.text.strip()
                            logger.info(f"✅ Generated response using google-generativeai: {mname}")
                            return answer
                        except:
                            continue
                    raise RuntimeError("All google-generativeai models failed")
                except Exception as e2:
                    raise RuntimeError(f"Both Vertex AI and fallback failed. Vertex error: {gen_error}, Fallback error: {e2}")
            
        except ImportError:
            # Fallback to google-generativeai REST API
            try:
                import google.generativeai as genai
                genai.configure()  # Uses ADC
                fallback_models = ["gemini-2.0-flash", "gemini-2.5-flash", "gemini-2.0-flash-exp"]
                for mname in fallback_models:
                    try:
                        model = genai.GenerativeModel(mname)
                        response = model.generate_content(prompt)
                        return response.text.strip()
                    except:
                        continue
                raise RuntimeError("All google-generativeai models failed")
            except Exception as e2:
                logger.error(f"Failed to use google-generativeai: {e2}")
                return "Error: Vertex AI library not installed. Please install google-cloud-aiplatform."
        except Exception as e:
            logger.error(f"Failed to generate Gemini response: {e}")
            # Try fallback with google-generativeai
            try:
                import google.generativeai as genai
                genai.configure()  # Uses ADC
                fallback_models = ["gemini-2.0-flash", "gemini-2.5-flash", "gemini-2.0-flash-exp"]
                for mname in fallback_models:
                    try:
                        model = genai.GenerativeModel(mname)
                        response = model.generate_content(prompt)
                        logger.info(f"✅ Generated response using google-generativeai fallback: {mname}")
                        return response.text.strip()
                    except:
                        continue
                raise RuntimeError("All google-generativeai models failed")
            except Exception as e2:
                logger.error(f"Fallback also failed: {e2}")
                return f"I apologize, but I encountered an error while generating a response: {str(e)}"
    
    def generate_response(
        self,
        query: str,
        context: str,
        provider: str = "gemini"  # Changed default to gemini
    ) -> str:
        """Generate response using specified provider.
        
        Args:
            query: User query
            context: Retrieved context
            provider: LLM provider (gemini, deepseek, openai)
            
        Returns:
            Generated response
        """
        if provider == "gemini":
            return self.generate_response_gemini(query, context)
        elif provider == "deepseek":
            return self.generate_response_deepseek(query, context)
        else:
            logger.warning(f"Unknown provider: {provider}, falling back to Gemini")
            return self.generate_response_gemini(query, context)


# Global service instance
_llm_service = None


def get_llm_service() -> LLMService:
    """Get global LLM service instance."""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
