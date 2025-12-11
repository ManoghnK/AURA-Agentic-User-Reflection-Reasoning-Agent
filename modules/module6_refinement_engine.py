"""
Module 6: Iterative Refinement Engine
AURA - Agentic User-Reflection Reasoning Assistant
Refines LinkedIn posts based on natural language instructions
"""

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from typing import Dict, List, Optional
import re


class IterativeRefinementEngine:
    """
    Iterative refinement using fine-tuned AURA model.
    Reuses globally loaded model for memory efficiency.
    """

    def __init__(self, model=None, tokenizer=None, use_finetuned=True):
        """
        Initialize refinement engine.
        Automatically uses Colab API if configured.
        """
        self.use_finetuned = use_finetuned
        self.refinement_history = []
        self.use_colab_api = False

        # Check if using Colab API
        try:
            import config
            if config.USE_COLAB_API:
                from utils.colab_api_client import get_client
                self.api_client = get_client()
                self.use_colab_api = True
                print("✅ Refinement engine using Colab API")
                return
        except Exception as e:
            print(f"⚠️  Colab API not available: {e}")

        # Load local model (fallback)
        if use_finetuned:
            if 'global_finetuned_model' in globals():
                self.model = globals()['global_finetuned_model']
                self.tokenizer = globals()['global_finetuned_tokenizer']
                print("✅ Using global fine-tuned model (local)")
            else:
                if model and tokenizer:
                    self.model = model
                    self.tokenizer = tokenizer
                    print("✅ Using passed model (local)")
                else:
                    print("🎨 Loading fine-tuned model...")
                    MODEL_REPO = "Manoghn/voicecraft-mistral-7b"
                    
                    self.model = AutoModelForCausalLM.from_pretrained(
                        MODEL_REPO,
                        torch_dtype=torch.float16,
                        device_map="auto"
                    )
                    
                    self.tokenizer = AutoTokenizer.from_pretrained(MODEL_REPO)
                    self.tokenizer.pad_token = self.tokenizer.eos_token
                    print("✅ Model loaded (local)")
        else:
            self.model = model
            self.tokenizer = tokenizer
            print("ℹ️  Using base model (local)")

    def refine_draft(self, draft: str, instruction: str) -> str:
        """
        Refine draft - uses Colab API or local model.
        All prompts built locally!
        """
        
        print(f"\n🔄 Refining draft...")
        print(f"   Instruction: {instruction}")

        # Map common instructions (ALL LOGIC LOCAL)
        instruction_map = {
            'shorter': 'Make this post more concise while keeping the key message',
            'longer': 'Add more detail and expand on the main points',
            'professional': 'Make the tone more formal and professional',
            'casual': 'Make the tone more relaxed and conversational',
            'stats': 'Include more specific data, numbers, or statistics',
            'enthusiasm': 'Add more energy and enthusiasm to the writing'
        }
        
        refined_instruction = instruction_map.get(instruction.lower(), instruction)

        # Build prompt locally
        prompt = f"""<s>[INST] You are AURA, an AI assistant that refines LinkedIn posts.

Current Draft:
{draft}

Refinement Instruction: {refined_instruction}

Generate an improved version following the instruction while maintaining the original style and key message. Keep it 150-200 words. [/INST]

"""

        # Use Colab API if available
        if self.use_colab_api:
            try:
                refined = self.api_client.generate(prompt, task_type='refinement')
            except Exception as e:
                print(f"⚠️  Colab API failed: {e}")
                raise
        else:
            # Local generation
            inputs = self.tokenizer(prompt, return_tensors="pt", truncation=True, max_length=2048)
            inputs = {k: v.to(self.model.device) for k, v in inputs.items()}

            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=350,
                    temperature=0.75,
                    top_p=0.9,
                    do_sample=True,
                    pad_token_id=self.tokenizer.eos_token_id
                )

            refined = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Extract generated part
            if "[/INST]" in refined:
                refined = refined.split("[/INST]")[-1].strip()

        refined = self._clean_draft(refined)

        # Track refinement
        self.refinement_history.append({
            'instruction': instruction,
            'original_length': len(draft.split()),
            'refined_length': len(refined.split())
        })

        word_count = len(refined.split())
        print(f"✅ Refinement complete ({word_count} words)")

        return refined

    def _clean_draft(self, draft: str) -> str:
        """Clean and format the refined draft."""
        
        # Remove unwanted patterns
        draft = re.sub(r'^(Here\'s|Here is).*?:\s*', '', draft, flags=re.IGNORECASE)
        draft = re.sub(r'\[INST\].*?\[/INST\]', '', draft)
        draft = draft.strip()
        
        return draft

    def get_refinement_history(self) -> List[Dict]:
        """Get history of all refinements."""
        return self.refinement_history


# Test function
if __name__ == "__main__":
    print("\n" + "="*70)
    print("✨ TESTING MODULE 6: REFINEMENT ENGINE")
    print("="*70)
    print("\n⚠️  This requires fine-tuned model to be loaded")
    print("="*70)