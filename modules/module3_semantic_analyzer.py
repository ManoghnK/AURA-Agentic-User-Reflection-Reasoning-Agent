"""
Module 3: Semantic Complexity Analyzer
AURA - Agentic User-Reflection Reasoning Assistant
Analyzes content complexity to determine optimal question count
"""

import torch
from sentence_transformers import SentenceTransformer
from keybert import KeyBERT
from sklearn.metrics.pairwise import cosine_similarity
from typing import Dict, List, Tuple
import numpy as np
import json


class SemanticComplexityAnalyzerEnhanced:
    """
    Analyzes content complexity for all 4 post types.
    
    ADAPTATIONS:
    - AI Trend / News: Full complexity analysis (external sources)
    - Career Learning: Analyze user document complexity
    - Project Update: Analyze project scope and depth
    - Personal Insight: Minimal analysis (fixed 3-4 questions)
    """

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """Initialize with embedding model."""
        print(f"🔧 Loading semantic models...")

        self.embedding_model = SentenceTransformer(model_name, device='cpu')
        self.kw_model = KeyBERT(model=self.embedding_model)

        print(f"✅ Loaded model: {model_name}")
        self.analysis_results = None

    def extract_keywords(
        self,
        text: str,
        top_n: int = 5,
        keyphrase_ngram_range: Tuple[int, int] = (1, 2)
    ) -> List[Tuple[str, float]]:
        """Extract key concepts using KeyBERT."""
        try:
            if not text or len(text.strip()) < 10:
                return []

            keywords = self.kw_model.extract_keywords(
                text,
                keyphrase_ngram_range=keyphrase_ngram_range,
                stop_words='english',
                top_n=top_n,
                use_maxsum=True,
                nr_candidates=20,
                diversity=0.7
            )

            return keywords if keywords else []

        except Exception as e:
            print(f"⚠️  Keyword extraction error: {e}")
            return []

    def calculate_topic_relevance(
        self,
        topic: str,
        content_pieces: List[str]
    ) -> List[float]:
        """Calculate how relevant each content piece is to the topic."""
        try:
            if not content_pieces or not topic:
                return []

            topic_embedding = self.embedding_model.encode([topic])
            content_embeddings = self.embedding_model.encode(content_pieces)

            similarities = cosine_similarity(topic_embedding, content_embeddings)[0]

            return similarities.tolist()

        except Exception as e:
            print(f"⚠️  Relevance calculation error: {e}")
            return []

    def calculate_content_diversity(self, content_pieces: List[str]) -> float:
        """Measure diversity of content (higher = more varied perspectives)."""
        try:
            if not content_pieces or len(content_pieces) < 2:
                return 0.0

            embeddings = self.embedding_model.encode(content_pieces)
            similarity_matrix = cosine_similarity(embeddings)

            n = len(similarity_matrix)
            upper_triangle = []
            for i in range(n):
                for j in range(i+1, n):
                    upper_triangle.append(similarity_matrix[i][j])

            avg_similarity = np.mean(upper_triangle)
            diversity = 1.0 - avg_similarity

            return float(diversity)

        except Exception as e:
            print(f"⚠️  Diversity calculation error: {e}")
            return 0.0

    def calculate_complexity_score(
        self,
        topic: str,
        post_type: str,
        retrieved_content: Dict,
        user_context: str = None
    ) -> Dict:
        """
        Analyze complexity with post-type awareness.
        
        Returns: Complexity analysis with recommended question count
        """
        print(f"\n🧠 Analyzing complexity for: '{topic}'")
        print(f"📋 Post Type: {post_type}")
        print("-" * 70)

        # Personal Insight: Simplified analysis
        if post_type == "Personal Insight":
            print("ℹ️  Personal Insight: Using simplified analysis")
            
            user_insight = retrieved_content.get('user_provided', {}).get('insight', {})
            insight_text = user_insight.get('content', '')
            
            keywords = []
            if insight_text:
                keywords = self.extract_keywords(insight_text, top_n=5)

            return {
                'topic': topic,
                'post_type': post_type,
                'complexity_score': 0.4,
                'question_count': 3,
                'metrics': {
                    'content_count': 1,
                    'topic_keywords': keywords
                },
                'top_content_keywords': keywords
            }

        # All other types: Full analysis
        content_texts = []
        
        # Extract content from sources
        for source_name, items in retrieved_content.get('sources', {}).items():
            for item in items:
                if isinstance(item, dict):
                    text = item.get('description', '') or item.get('summary', '') or item.get('title', '')
                    if text:
                        content_texts.append(text.strip())

        # Extract from user-provided content
        for key, value in retrieved_content.get('user_provided', {}).items():
            if isinstance(value, dict):
                text = value.get('content', '') or value.get('readme', '')
                if text:
                    content_texts.append(text[:1000])

        if not content_texts:
            print("⚠️  No content to analyze")
            return {
                'topic': topic,
                'post_type': post_type,
                'complexity_score': 0.3,
                'question_count': 3,
                'error': 'No content available'
            }

        print(f"📄 Analyzing {len(content_texts)} content pieces...")

        # Run analysis
        topic_keywords = self.extract_keywords(topic, top_n=5)
        relevance_scores = self.calculate_topic_relevance(topic, content_texts)
        avg_relevance = np.mean(relevance_scores) if relevance_scores else 0.0
        diversity_score = self.calculate_content_diversity(content_texts)
        
        combined_content = " ".join(content_texts[:5])
        content_keywords = self.extract_keywords(combined_content, top_n=15)
        unique_concepts = len(set([kw[0] for kw in content_keywords]))

        # Calculate complexity score
        complexity_score = (
            0.30 * diversity_score +
            0.25 * (unique_concepts / 15.0) +
            0.20 * avg_relevance +
            0.15 * (len(content_texts) / 10.0) +
            0.10 * (len(topic_keywords) / 5.0)
        )
        
        complexity_score = min(complexity_score, 1.0)

        # Determine question count
        question_count = self._determine_question_count(
            complexity_score,
            post_type,
            len(content_texts)
        )

        # Store results
        self.analysis_results = {
            'topic': topic,
            'post_type': post_type,
            'complexity_score': round(complexity_score, 3),
            'question_count': question_count,
            'metrics': {
                'content_count': len(content_texts),
                'avg_relevance': round(avg_relevance, 3),
                'diversity_score': round(diversity_score, 3),
                'unique_concepts': unique_concepts,
                'topic_keywords': topic_keywords
            },
            'top_content_keywords': content_keywords[:10]
        }

        print(f"✅ Complexity: {complexity_score:.3f} → {question_count} questions")

        return self.analysis_results

    def _determine_question_count(
        self,
        complexity_score: float,
        post_type: str,
        content_count: int
    ) -> int:
        """
        Determine optimal number of reflection questions.
        
        HARD LIMIT: Always return 3 questions for all post types
        This ensures consistent Q&A flow: 3 main questions + 2 follow-ups each = 9 total
        """
        
        # All post types: Always return exactly 3 questions
        return 3

    def get_analysis_summary(self) -> str:
        """Get formatted analysis summary."""
        if not self.analysis_results:
            return "No analysis performed yet."

        results = self.analysis_results
        
        summary = f"""
╔══════════════════════════════════════════════════════════════════════╗
║                    SEMANTIC COMPLEXITY ANALYSIS                      ║
╚══════════════════════════════════════════════════════════════════════╝

📌 Topic: {results['topic']}
📋 Post Type: {results['post_type']}

🎯 COMPLEXITY METRICS:
   • Overall Score:      {results['complexity_score']:.3f} / 1.000
   • Question Count:     {results['question_count']}
   • Content Pieces:     {results['metrics']['content_count']}
"""

        if 'avg_relevance' in results['metrics']:
            summary += f"   • Avg Relevance:      {results['metrics']['avg_relevance']:.3f}\n"
            summary += f"   • Content Diversity:  {results['metrics']['diversity_score']:.3f}\n"
            summary += f"   • Unique Concepts:    {results['metrics']['unique_concepts']}\n"

        return summary


# Test function
if __name__ == "__main__":
    print("\n" + "="*70)
    print("🧠 TESTING MODULE 3: SEMANTIC COMPLEXITY ANALYZER")
    print("="*70)
    
    analyzer = SemanticComplexityAnalyzerEnhanced()
    
    # Mock content
    mock_content = {
        'topic': 'Machine learning',
        'post_type': 'AI Trend / News',
        'sources': {
            'news': [
                {'title': 'ML breakthrough', 'description': 'New advances in ML'},
                {'title': 'AI progress', 'description': 'AI systems improve'}
            ]
        }
    }
    
    result = analyzer.calculate_complexity_score(
        topic='Machine learning',
        post_type='AI Trend / News',
        retrieved_content=mock_content
    )
    
    print(analyzer.get_analysis_summary())
    print("="*70)