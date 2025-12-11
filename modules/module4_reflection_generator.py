"""
Module 4: Adaptive Reflection Generator
AURA - Agentic User-Reflection Reasoning Assistant
Generates personalized reflection questions adapted to post type
"""

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from typing import Dict, List, Optional
import json
import re


class AdaptiveReflectionGeneratorEnhanced:
    """
    Generates personalized reflection questions for ALL post types.
    
    WORKFLOW:
    1. generate_initial_questions() - Creates 3-6 base questions
    2. User answers each question (via add_answer)
    3. generate_follow_up_questions() - Creates 2 follow-ups per answer
    4. User answers follow-ups (via add_followup_answer)
    5. Repeat for all questions
    6. get_all_answers() - Export for Module 5
    """

    def __init__(
        self,
        model_name: str = "mistralai/Mistral-7B-Instruct-v0.2",
        load_in_4bit: bool = True
    ):
        """Initialize the reflection generator."""
        print(f"🔧 Initializing Reflection Generator...")
        
        self.model_name = model_name
        self.use_colab_api = False
        
        # Check if using Colab API
        try:
            import config
            if config.USE_COLAB_API:
                from utils.colab_api_client import get_client
                self.api_client = get_client()
                self.use_colab_api = True
                print(f"✅ Using Colab API for compute")
                
                # Test connection
                health = self.api_client.health_check()
                if health.get('status') == 'healthy':
                    print(f"   ✅ Colab API connected: {health.get('models_loaded')}")
                else:
                    print(f"   ⚠️  Colab API unhealthy: {health.get('error', 'Unknown')}")
            else:
                self._load_local_model(model_name, load_in_4bit)
        except Exception as e:
            print(f"⚠️  Config not found, loading local model: {e}")
            self._load_local_model(model_name, load_in_4bit)

        # Store conversation history
        self.reflection_history = []
        self.current_question_index = -1

    def _load_local_model(self, model_name: str, load_in_4bit: bool):
        """Load model locally (fallback when not using Colab API)"""
        print(f"📦 Loading local model: {model_name}")
        
        if load_in_4bit:
            bnb_config = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_compute_dtype=torch.float16,
                bnb_4bit_use_double_quant=True,
                bnb_4bit_quant_type="nf4"
            )
        else:
            bnb_config = None

        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.tokenizer.pad_token = self.tokenizer.eos_token

        self.model = AutoModelForCausalLM.from_pretrained(
            model_name,
            quantization_config=bnb_config,
            device_map="auto",
            trust_remote_code=True
        )

        print(f"✅ Local model loaded")

    def generate_initial_questions(
        self,
        topic: str,
        post_type: str,
        complexity_analysis: Dict,
        retrieved_content: Dict,
        user_background: Optional[str] = None,
        additional_context: Optional[str] = None
    ) -> List[str]:
        """Generate initial reflection questions adapted to post type."""
        
        print(f"\n💭 Generating reflection questions")
        print(f"   Topic: '{topic}'")
        print(f"   Post Type: {post_type}")
        print("-" * 70)

        question_count = complexity_analysis.get('question_count', 4)
        keywords = complexity_analysis.get('top_content_keywords', [])[:5]
        keyword_list = [kw[0] for kw in keywords]

        # Build context from retrieved content to ground questions in actual articles
        context_snippets = []
        try:
            ctx_sum = (retrieved_content or {}).get('context_summary', '') if isinstance(retrieved_content, dict) else ''
            if ctx_sum:
                context_snippets.append(ctx_sum)
            items = (retrieved_content or {}).get('item_summaries', []) if isinstance(retrieved_content, dict) else []
            for it in items[:3]:
                title = it.get('title') or ''
                summ = it.get('summary') or ''
                if title and summ:
                    context_snippets.append(f"- {title}: {summ}")
                elif summ:
                    context_snippets.append(f"- {summ}")
        except Exception:
            pass
        context_block = "\n".join(context_snippets).strip()

        # Build prompt (now includes context)
        prompt = self._build_initial_question_prompt(
            topic=topic,
            post_type=post_type,
            question_count=question_count,
            keywords=keyword_list,
            user_background=user_background,
            context=context_block
        )

        print(f"   Generating {question_count} questions...")

        # Generate
        questions = self._generate_from_prompt(prompt, max_length=800)
        parsed_questions = self._parse_questions(questions, question_count)

        # Initialize history
        self.reflection_history = [
            {
                'question': q,
                'answer': None,
                'follow_ups': []
            }
            for q in parsed_questions
        ]

        print(f"✅ Generated {len(parsed_questions)} questions")

        return parsed_questions

    def add_answer(self, question_index: int, user_answer: str) -> bool:
        """Store user's answer to an initial question."""
        if question_index < 0 or question_index >= len(self.reflection_history):
            return False

        self.reflection_history[question_index]['answer'] = user_answer
        self.current_question_index = question_index
        return True

    def generate_follow_up_questions(
        self,
        question_index: int,
        num_follow_ups: int = 2
    ) -> List[str]:
        """Generate follow-up questions based on user's answer."""
        
        num_follow_ups = min(num_follow_ups, 2)  # Max 2

        if question_index < 0 or question_index >= len(self.reflection_history):
            return []

        item = self.reflection_history[question_index]

        if not item['answer']:
            return []

        original_question = item['question']
        user_answer = item['answer']

        print(f"\n🔄 Generating follow-up questions for Question {question_index + 1}")

        # Build prompt
        prompt = self._build_follow_up_prompt(
            original_question=original_question,
            user_answer=user_answer,
            num_follow_ups=num_follow_ups
        )

        # Generate
        follow_ups = self._generate_from_prompt(prompt, max_length=400)
        parsed_follow_ups = self._parse_questions(follow_ups, num_follow_ups)

        # Store
        self.reflection_history[question_index]['follow_ups'] = [
            {'question': fq, 'answer': None}
            for fq in parsed_follow_ups
        ]

        print(f"✅ Generated {len(parsed_follow_ups)} follow-up questions")

        return parsed_follow_ups

    def add_followup_answer(
        self,
        question_index: int,
        followup_index: int,
        user_answer: str
    ) -> bool:
        """Store user's answer to a follow-up question."""
        if question_index < 0 or question_index >= len(self.reflection_history):
            return False

        follow_ups = self.reflection_history[question_index]['follow_ups']

        if followup_index < 0 or followup_index >= len(follow_ups):
            return False

        follow_ups[followup_index]['answer'] = user_answer
        return True

    def get_all_answers(self) -> List[Dict]:
        """Get all Q&A for Module 5 draft generation."""
        return self.reflection_history

    def get_progress(self) -> Dict:
        """Get current progress through Q&A."""
        total_questions = len(self.reflection_history)
        answered_questions = sum(1 for item in self.reflection_history if item['answer'])

        total_followups = sum(len(item['follow_ups']) for item in self.reflection_history)
        answered_followups = sum(
            sum(1 for fu in item['follow_ups'] if fu['answer'])
            for item in self.reflection_history
        )

        all_complete = (
            answered_questions == total_questions and
            answered_followups == total_followups and
            total_followups > 0
        )

        return {
            'total_questions': total_questions,
            'answered_questions': answered_questions,
            'total_followups': total_followups,
            'answered_followups': answered_followups,
            'all_complete': all_complete,
            'completion_percentage': (
                ((answered_questions + answered_followups) /
                 (total_questions + total_followups) * 100)
                if (total_questions + total_followups) > 0 else 0
            )
        }

    def _generate_from_prompt(self, prompt: str, max_length: int = 512) -> str:
        """Generate text from prompt - uses Colab API or local model"""
        
        # Use Colab API if available
        if self.use_colab_api:
            try:
                # Determine task type from max_length
                if max_length >= 600:
                    task_type = 'questions'
                else:
                    task_type = 'followups'
                
                return self.api_client.generate(prompt, task_type=task_type)
            
            except Exception as e:
                print(f"⚠️  Colab API failed: {e}")
                print("   Falling back to local generation...")
                # Fall through to local generation
        
        # Local generation (fallback or when USE_COLAB_API=false)
        try:
            inputs = self.tokenizer(prompt, return_tensors="pt", truncation=True, max_length=2048)
            inputs = {k: v.to(self.model.device) for k, v in inputs.items()}

            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=max_length,
                    temperature=0.7,
                    top_p=0.9,
                    do_sample=True,
                    pad_token_id=self.tokenizer.eos_token_id
                )

            generated = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Extract only the generated part (after [/INST])
            if "[/INST]" in generated:
                generated = generated.split("[/INST]")[-1].strip()

            return generated

        except Exception as e:
            print(f"❌ Generation error: {e}")
            return ""

    def _parse_questions(self, text: str, expected_count: int) -> List[str]:
        """Parse numbered questions from generated text."""
        questions = []
        
        lines = text.split('\n')
        current_question = []
        
        for line in lines:
            line = line.strip()
            
            # Check if line starts with number pattern
            if re.match(r'^\d+[\.\)]\s+', line):
                # Save previous question
                if current_question:
                    q_text = ' '.join(current_question).strip()
                    if len(q_text) > 10:
                        questions.append(q_text)
                
                # Start new question
                current_question = [re.sub(r'^\d+[\.\)]\s+', '', line)]
            elif line and current_question:
                current_question.append(line)
        
        # Save last question
        if current_question:
            q_text = ' '.join(current_question).strip()
            if len(q_text) > 10:
                questions.append(q_text)

        return questions[:expected_count]

    def _build_initial_question_prompt(
        self,
        topic: str,
        post_type: str,
        question_count: int,
        keywords: List[str],
        user_background: Optional[str],
        context: Optional[str] = None
    ) -> str:
        """Build prompt for initial questions."""
        
        context_section = f"\nCONTEXT (from retrieved articles and sources):\n{context}\n" if context else "\n"

        prompt = f"""<s>[INST] You are an expert at creating thoughtful reflection questions for LinkedIn posts.

TASK: Generate {question_count} reflection questions about "{topic}" for a {post_type} post.

REQUIREMENTS:
1. Questions should be personalized and context-aware
2. Elicit authentic opinions and experiences
3. Be conversational and natural
4. Number each question (1., 2., 3., etc.)
5. Generate EXACTLY {question_count} questions

Use the provided CONTEXT to ground the questions in the specific content (articles, summaries, README, or insight).
Avoid generic questions.

{context_section}

DO NOT include any preamble. ONLY output the numbered questions.

Generate {question_count} questions: [/INST]

"""
        return prompt

    def _build_follow_up_prompt(
        self,
        original_question: str,
        user_answer: str,
        num_follow_ups: int
    ) -> str:
        """Build prompt for follow-up questions."""
        
        prompt = f"""<s>[INST] You are an expert at asking insightful follow-up questions.

ORIGINAL QUESTION:
{original_question}

USER'S ANSWER:
{user_answer}

TASK: Generate {num_follow_ups} follow-up questions that:
1. Build on specific points in the answer
2. Encourage deeper thinking
3. Help clarify or expand interesting ideas
4. Are natural and conversational
5. Are numbered (1., 2., etc.)

DO NOT include any preamble. ONLY output the numbered questions.

Generate exactly {num_follow_ups} follow-up questions: [/INST]

"""
        return prompt


# Test function
if __name__ == "__main__":
    print("\n" + "="*70)
    print("💭 TESTING MODULE 4: REFLECTION GENERATOR")
    print("="*70)
    print("\n⚠️  This requires GPU and takes ~30 seconds to load")
    print("="*70)