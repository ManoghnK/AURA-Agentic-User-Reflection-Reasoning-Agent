"""
Module 5: Draft Post Generator
AURA - Agentic User-Reflection Reasoning Assistant
Generates LinkedIn post drafts from reflection Q&A using fine-tuned model
"""

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from typing import Dict, List, Optional
import json
import re


class DraftPostGeneratorEnhanced:
    """
    Enhanced draft generator using fine-tuned AURA model.
    """

    def __init__(self, model=None, tokenizer=None, use_finetuned=True):
        """
        Initialize draft generator.
        Automatically uses Colab API if configured, otherwise loads locally.
        """
        self.use_finetuned = use_finetuned
        self.current_draft = None
        self.use_colab_api = False

        # Check if using Colab API
        try:
            import config
            if config.USE_COLAB_API:
                from utils.colab_api_client import get_client
                self.api_client = get_client()
                self.use_colab_api = True
                print("✅ Draft generator using Colab API")
                return
        except Exception as e:
            print(f"⚠️  Colab API not available: {e}")

        # Load local model (fallback)
        if use_finetuned:
            if 'global_finetuned_model' in globals():
                self.model = globals()['global_finetuned_model']
                self.tokenizer = globals()['global_finetuned_tokenizer']
                print("✅ Using fine-tuned AURA model (local)")
            else:
                print("🎨 Loading fine-tuned AURA model...")
                MODEL_REPO = "Manoghn/voicecraft-mistral-7b"
                
                self.model = AutoModelForCausalLM.from_pretrained(
                    MODEL_REPO,
                    torch_dtype=torch.float16,
                    device_map="auto"
                )
                
                self.tokenizer = AutoTokenizer.from_pretrained(MODEL_REPO)
                self.tokenizer.pad_token = self.tokenizer.eos_token
                
                print("✅ Fine-tuned model loaded (local)")
        else:
            self.model = model
            self.tokenizer = tokenizer
            print("ℹ️  Using base model (local)")

    def generate_draft(
        self,
        topic: str,
        post_type: str,
        reflection_history: List[Dict],
        retrieved_content: Optional[Dict] = None,
        user_background: Optional[str] = None,
        target_length: str = "medium"
    ) -> str:
        """
        Generate LinkedIn post draft from reflection Q&A.
        
        Args:
            topic: Main topic
            post_type: Type of post
            reflection_history: All Q&A from Module 4
            retrieved_content: Optional content from Module 2
            user_background: Optional user background
            target_length: "short" (100-150), "medium" (150-200), "long" (200-250)
            
        Returns:
            Generated LinkedIn post
        """
        
        print(f"\n🎨 Generating draft...")
        print(f"   Model: {'Fine-tuned AURA' if self.use_finetuned else 'Base Mistral'}")
        print(f"   Post Type: {post_type}")
        print(f"   Reflections: {len(reflection_history)} main Q&A")

        if self.use_finetuned:
            draft = self._generate_with_finetuned(
                topic, post_type, reflection_history,
                user_background, target_length
            )
        else:
            draft = self._generate_with_base_model(
                topic, post_type, reflection_history,
                retrieved_content, user_background, target_length
            )

        self.current_draft = draft
        word_count = len(draft.split())
        
        print(f"\n✅ Draft generated!")
        print(f"   📏 Length: {word_count} words")

        return draft

    def _generate_with_finetuned(
        self,
        topic: str,
        post_type: str,
        reflection_history: List[Dict],
        user_background: Optional[str],
        target_length: str
    ) -> str:
        """Generate with fine-tuned model."""
        
        # Build reflection summary
        reflection_text = ""
        for i, qa in enumerate(reflection_history, 1):
            reflection_text += f"\nQ{i}: {qa['question']}\n"
            reflection_text += f"A: {qa['answer']}\n"
            
            for j, fu in enumerate(qa.get('follow_ups', []), 1):
                reflection_text += f"  Follow-up {i}.{j}: {fu.get('question', '')}\n"
                reflection_text += f"  Answer: {fu.get('answer', '')}\n"

        # Build prompt
        prompt = f"""<s>[INST] Generate a LinkedIn post.

Topic: {topic}
Post Type: {post_type}
Target: {target_length} length (150-200 words)

Reflections:
{reflection_text}

Generate an authentic LinkedIn post incorporating these reflections. Keep it 150-200 words. [/INST]

"""

        # Use Colab API if available
        if getattr(self, 'use_colab_api', False):
            try:
                generated = self.api_client.generate(prompt, task_type='draft')
                return self._clean_draft(generated)
            except Exception as e:
                print(f"⚠️  Colab API failed (draft): {e}")
                print("   Falling back to local generation...")

        # Local generation (fallback)
        inputs = self.tokenizer(prompt, return_tensors="pt", truncation=True, max_length=2048)
        inputs = {k: v.to(self.model.device) for k, v in inputs.items()}

        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=350,
                temperature=0.8,
                top_p=0.92,
                do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id
            )

        draft = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        # Extract generated part
        if "[/INST]" in draft:
            draft = draft.split("[/INST]")[-1].strip()

        return self._clean_draft(draft)

    def _generate_with_base_model(
        self,
        topic: str,
        post_type: str,
        reflection_history: List[Dict],
        retrieved_content: Optional[Dict],
        user_background: Optional[str],
        target_length: str
    ) -> str:
        """Fallback generation with base model."""
        
        # Simplified prompt
        reflection_text = ""
        for qa in reflection_history[:3]:  # Use first 3
            reflection_text += f"Q: {qa['question']}\nA: {qa['answer']}\n\n"

        prompt = f"""Generate a LinkedIn post about: {topic}

Reflections:
{reflection_text}

Post (150-200 words):"""

        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
        
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=300,
                temperature=0.7,
                do_sample=True
            )

        draft = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        return self._clean_draft(draft)

    def _clean_draft(self, draft: str) -> str:
        """Clean and format the generated draft."""
        
        # Remove common unwanted patterns
        draft = re.sub(r'^(Here\'s|Here is).*?:\s*', '', draft, flags=re.IGNORECASE)
        draft = re.sub(r'\[INST\].*?\[/INST\]', '', draft)
        draft = draft.strip()
        
        return draft

    def get_draft_preview(self) -> str:
        """Get formatted preview of current draft."""
        
        if not self.current_draft:
            return "No draft generated yet"

        word_count = len(self.current_draft.split())
        char_count = len(self.current_draft)
        hashtag_count = self.current_draft.count('#')

        return f"""
{'='*70}
📄 GENERATED DRAFT
{'='*70}

{self.current_draft}

{'='*70}
📊 Draft Stats:
   • Word count: {word_count}
   • Characters: {char_count}
   • Hashtags: {hashtag_count}
   • Length OK: {'✅' if 150 <= word_count <= 200 else '⚠️'}
{'='*70}
"""


# Test function
if __name__ == "__main__":
    print("\n" + "="*70)
    print("✍️  TESTING MODULE 5: DRAFT GENERATOR")
    print("="*70)
    print("\n⚠️  This requires fine-tuned model to be loaded")
    print("="*70)