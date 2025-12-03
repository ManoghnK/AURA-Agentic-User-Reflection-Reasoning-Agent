"""
Module 1: Topic Initializer
AURA - Agentic User-Reflection Reasoning Assistant
Handles user input collection and validation for post generation
"""

from typing import Dict, Optional
from datetime import datetime
import json


class TopicInitializer:
    """
    Handles user input collection for post generation.
    Pure backend logic - no UI dependencies.
    """

    POST_TYPES = [
        "AI Trend / News",
        "Career Learning",
        "Project Update",
        "Personal Insight"
    ]

    def __init__(self):
        self.session_data = None

    def initialize(
        self,
        post_type: str,
        topic: str,
        additional_context: Optional[str] = None,
        user_background: Optional[str] = None
    ) -> Dict:
        """
        Collects and validates user input for post generation.

        Args:
            post_type: Type of LinkedIn post to generate
            topic: Main topic or focus area
            additional_context: Optional text, URL, or file content
            user_background: Optional user background info for personalization

        Returns:
            Dictionary containing validated input data
        """

        # Validation
        if not post_type or post_type not in self.POST_TYPES:
            raise ValueError(f"Invalid post type. Must be one of: {', '.join(self.POST_TYPES)}")

        if not topic or len(topic.strip()) < 3:
            raise ValueError("Topic must be at least 3 characters long")

        # Create session data
        self.session_data = {
            'post_type': post_type,
            'topic': topic.strip(),
            'additional_context': additional_context.strip() if additional_context else None,
            'user_background': user_background.strip() if user_background else None,
            'timestamp': datetime.now().isoformat(),
            'session_id': datetime.now().strftime('%Y%m%d_%H%M%S'),
            'retrieval_strategy': self._determine_retrieval_strategy(post_type)
        }

        return self.session_data

    def _determine_retrieval_strategy(self, post_type: str) -> str:
        """Determine content retrieval strategy based on post type."""
        strategies = {
            "AI Trend / News": "fetch_news_and_articles",
            "Career Learning": "summarize_provided_content",
            "Project Update": "extract_project_details",
            "Personal Insight": "use_direct_input"
        }
        return strategies.get(post_type, "use_direct_input")

    def get_session_data(self) -> Optional[Dict]:
        """Returns current session data."""
        return self.session_data

    def to_json(self) -> str:
        """Returns session data as JSON string."""
        if not self.session_data:
            return json.dumps({"error": "No session initialized"})
        return json.dumps(self.session_data, indent=2)

    def __repr__(self) -> str:
        """String representation for debugging."""
        if not self.session_data:
            return "TopicInitializer(no active session)"

        topic_preview = self.session_data['topic'][:50]
        if len(self.session_data['topic']) > 50:
            topic_preview += "..."

        return f"""TopicInitializer(
    post_type='{self.session_data['post_type']}',
    topic='{topic_preview}',
    session_id='{self.session_data['session_id']}'
)"""


# Test function
if __name__ == "__main__":
    print("\n" + "="*70)
    print("🎯 TESTING MODULE 1: TOPIC INITIALIZATION")
    print("="*70 + "\n")

    # Test 1: AI Trend / News
    print("Test 1: AI Trend / News Post")
    print("-" * 70)

    initializer = TopicInitializer()
    data = initializer.initialize(
        post_type="AI Trend / News",
        topic="Multi-agent AI systems",
        additional_context="Recent papers from DeepMind",
        user_background="ML engineer"
    )

    print("✅ Input collected successfully!")
    print(f"📋 Post Type: {data['post_type']}")
    print(f"💡 Topic: {data['topic']}")
    print(f"📑 Retrieval Strategy: {data['retrieval_strategy']}")
    print(f"🆔 Session ID: {data['session_id']}")

    # Test 2: Validation
    print("\n\nTest 2: Validation")
    print("-" * 70)
    
    try:
        initializer2 = TopicInitializer()
        initializer2.initialize(
            post_type="Invalid Type",
            topic="Test"
        )
    except ValueError as e:
        print(f"✅ Validation working! Caught error: {e}")

    print("\n" + "="*70)
    print("✅ MODULE 1 COMPLETE!")
    print("="*70)