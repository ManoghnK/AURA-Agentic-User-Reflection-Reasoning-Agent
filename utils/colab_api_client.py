"""
Colab API Client
Helper functions to call the Colab compute backend
All prompts and parameters are defined locally
"""

import requests
from typing import Optional
import config


class ColabAPIClient:
    """
    Client for communicating with Colab compute server.
    Colab is just a dumb GPU - all intelligence is local!
    """
    
    def __init__(self, api_url: Optional[str] = None):
        self.api_url = api_url or config.COLAB_API_URL
        
        if not self.api_url:
            raise ValueError(
                "COLAB_API_URL not configured!\n"
                "Run the Colab notebook and copy the ngrok URL to your .env file"
            )
        
        # Remove trailing slash
        self.api_url = self.api_url.rstrip('/')
    
    def health_check(self) -> dict:
        """Check if Colab API is healthy"""
        try:
            # Add ngrok header to bypass browser warning
            headers = {'ngrok-skip-browser-warning': 'true'}
            response = requests.get(f"{self.api_url}/health", headers=headers, timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {'status': 'unhealthy', 'error': str(e)}
    
    def generate(
        self,
        prompt: str,
        task_type: str = "questions"
    ) -> str:
        """
        Generate text using Colab GPU.
        
        All prompts are built locally - Colab just does the compute!
        
        Args:
            prompt: Complete prompt with instructions (built locally)
            task_type: Type of task - determines which params to use
                      "questions" | "followups" | "draft" | "refinement"
            
        Returns:
            Generated text
        """
        # Get generation parameters from local config
        params = config.GENERATION_PARAMS.get(task_type, config.GENERATION_PARAMS['questions'])
        # Resolve model id to actual repo/name for transparency
        model_id = params.get('model_id', 'reflection')
        resolved_model = config.MODEL_NAMES.get(model_id, model_id)
        
        try:
            # Add ngrok header to bypass browser warning
            headers = {'ngrok-skip-browser-warning': 'true'}
            
            response = requests.post(
                f"{self.api_url}/api/generate",
                headers=headers,
                json={
                    "prompt": prompt,
                    "max_tokens": params['max_tokens'],
                    "temperature": params['temperature'],
                    "top_p": params['top_p'],
                    "model_id": model_id,
                    "resolved_model": resolved_model,
                    "task_type": task_type,
                    "do_sample": True
                },
                timeout=90  # 90 second timeout for long generations
            )
            
            response.raise_for_status()
            result = response.json()
            
            return result.get('generated_text', '')
            
        except requests.exceptions.Timeout:
            raise Exception(
                "Colab API timeout - generation took too long.\n"
                "This might happen for complex prompts. Try again."
            )
        except requests.exceptions.ConnectionError:
            raise Exception(
                "Cannot connect to Colab API!\n"
                "Make sure:\n"
                "1. Colab notebook is running\n"
                "2. ngrok tunnel is active\n"
                "3. COLAB_API_URL in .env is correct"
            )
        except Exception as e:
            raise Exception(f"Colab API error: {str(e)}")


# Singleton instance
_client = None

def get_client() -> ColabAPIClient:
    """Get or create API client singleton"""
    global _client
    if _client is None:
        _client = ColabAPIClient()
    return _client


# Test function
if __name__ == "__main__":
    print("\n" + "="*70)
    print("🧪 TESTING COLAB API CLIENT")
    print("="*70)
    
    try:
        client = get_client()
        
        # Health check
        print("\n🏥 Health check...")
        health = client.health_check()
        print(f"   Status: {health.get('status')}")
        print(f"   Models: {health.get('models_loaded')}")
        
        # Test generation
        print("\n🤖 Testing generation...")
        test_prompt = "<s>[INST] Say hello in one sentence. [/INST]"
        
        result = client.generate(test_prompt, task_type='questions')
        print(f"   Generated: {result[:100]}")
        
        print("\n✅ API client working!")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nMake sure:")
        print("1. Colab notebook is running")
        print("2. COLAB_API_URL is set in .env")
    
    print("="*70)