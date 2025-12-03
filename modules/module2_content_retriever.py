"""
Module 2: Content Retriever Enhanced
Retrieves relevant content for all 4 post types with different strategies
"""

import requests
import arxiv
from newsapi import NewsApiClient
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import json
import time
from bs4 import BeautifulSoup
import re

# Optional dependencies
try:
    from github import Github, GithubException
    GITHUB_AVAILABLE = True
except ImportError:
    GITHUB_AVAILABLE = False
    print("⚠️  PyGithub not available - GitHub integration disabled")

try:
    from transformers import pipeline
    SUMMARIZATION_AVAILABLE = True
except ImportError:
    SUMMARIZATION_AVAILABLE = False
    print("⚠️  Transformers not available - Summarization disabled")


class ContentRetrieverEnhanced:
    """
    Enhanced content retriever supporting all 4 post types:
    1. AI Trend / News - External news, papers, discussions
    2. Career Learning - User documents, uploaded content
    3. Project Update - GitHub repos, project docs, tech papers
    4. Personal Insight - User input + light external context
    """

    def __init__(
        self,
        newsapi_key: Optional[str] = None,
        github_token: Optional[str] = None
    ):
        """Initialize retriever with API keys."""
        self.newsapi_key = newsapi_key
        self.github_token = github_token

        # Initialize NewsAPI
        if newsapi_key and len(newsapi_key.strip()) > 0:
            try:
                self.newsapi_client = NewsApiClient(api_key=newsapi_key.strip())
                print("✅ NewsAPI client initialized")
            except Exception as e:
                print(f"⚠️  NewsAPI initialization error: {e}")
                self.newsapi_client = None
        else:
            self.newsapi_client = None

        # Initialize GitHub
        if GITHUB_AVAILABLE and github_token:
            try:
                self.github_client = Github(github_token)
                print("✅ GitHub client initialized")
            except Exception as e:
                print(f"⚠️  GitHub initialization error: {e}")
                self.github_client = None
        else:
            self.github_client = None

        # Initialize Summarizer (lazy loading)
        self.summarizer = None
        self.retrieved_content = []

    def retrieve_for_topic(
        self,
        topic: str,
        post_type: str,
        max_per_source: int = 3,
        user_content: str = None,
        file_path: str = None,
        url: str = None,
        github_repo: str = None
    ) -> Dict:
        """
        Main retrieval function for ALL post types.
        
        Returns: Dictionary with all retrieved content
        """
        print(f"\n🔍 Retrieving content for: '{topic}'")
        print(f"📋 Post type: {post_type}")
        print("-" * 70)

        content = {
            'topic': topic,
            'post_type': post_type,
            'retrieved_at': datetime.now().isoformat(),
            'sources': {},
            'user_provided': {}
        }

        # STRATEGY 1: AI Trend / News
        if post_type == "AI Trend / News":
            content['sources']['news'] = self.fetch_news(topic, max_per_source)
            time.sleep(0.5)
            content['sources']['arxiv'] = self.fetch_arxiv(topic, max_per_source)
            time.sleep(0.5)
            content['sources']['hackernews'] = self.fetch_hackernews(topic, max_per_source)

        # STRATEGY 2: Career Learning
        elif post_type == "Career Learning":
            user_doc = self.process_user_document(
                content=user_content,
                url=url
            )
            content['user_provided']['document'] = user_doc

        # STRATEGY 3: Project Update
        elif post_type == "Project Update":
            project_data = self.fetch_github_repo(
                repo_url=github_repo,
                readme_content=user_content
            )
            content['user_provided']['project'] = project_data

            if project_data.get('readme'):
                papers = self.fetch_arxiv_for_project(
                    project_description=project_data['readme'],
                    max_results=5
                )
                content['sources']['arxiv'] = papers

        # STRATEGY 4: Personal Insight
        elif post_type == "Personal Insight":
            if user_content:
                content['user_provided']['insight'] = {
                    'content': user_content,
                    'length': len(user_content)
                }

        # Generate summary
        content['context_summary'] = self.generate_context_summary(content)

        print(f"\n✅ Retrieval complete:")
        print(f"   • External sources: {sum(len(v) for v in content['sources'].values())} items")
        print(f"   • User content: {len(content['user_provided'])} item(s)")

        return content

    def fetch_news(self, query: str, max_results: int = 5) -> List[Dict]:
        """Fetch news articles using NewsAPI."""
        if not self.newsapi_client:
            print("⚠️  NewsAPI not configured, skipping news fetch")
            return []

        try:
            from_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
            response = self.newsapi_client.get_everything(
                q=query,
                language='en',
                sort_by='relevancy',
                from_param=from_date,
                page_size=max_results
            )

            articles = []
            for article in response.get('articles', [])[:max_results]:
                articles.append({
                    'source': article.get('source', {}).get('name', 'Unknown'),
                    'title': article.get('title', ''),
                    'description': article.get('description', ''),
                    'url': article.get('url', ''),
                    'published_at': article.get('publishedAt', '')
                })

            print(f"✅ Fetched {len(articles)} news articles")
            return articles

        except Exception as e:
            print(f"❌ Error fetching news: {e}")
            return []

    def fetch_arxiv(self, query: str, max_results: int = 5, years_back: int = 2) -> List[Dict]:
        """Fetch relevant arXiv papers."""
        try:
            cutoff_date = datetime.now() - timedelta(days=365 * years_back)
            search = arxiv.Search(
                query=query,
                max_results=max_results * 2,
                sort_by=arxiv.SortCriterion.Relevance
            )

            papers = []
            for result in search.results():
                if result.published.replace(tzinfo=None) >= cutoff_date:
                    papers.append({
                        'title': result.title,
                        'authors': [author.name for author in result.authors],
                        'summary': result.summary[:300],
                        'published': result.published.strftime('%Y-%m-%d'),
                        'url': result.entry_id
                    })

                if len(papers) >= max_results:
                    break

            print(f"✅ Fetched {len(papers)} arXiv papers")
            return papers

        except Exception as e:
            print(f"❌ Error fetching arXiv: {e}")
            return []

    def fetch_hackernews(self, query: str, max_results: int = 5) -> List[Dict]:
        """Fetch relevant Hacker News stories."""
        try:
            url = "http://hn.algolia.com/api/v1/search"
            params = {'query': query, 'tags': 'story', 'hitsPerPage': max_results}
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            stories = []
            for hit in data.get('hits', [])[:max_results]:
                stories.append({
                    'title': hit.get('title', ''),
                    'url': hit.get('url', f"https://news.ycombinator.com/item?id={hit.get('objectID')}"),
                    'points': hit.get('points', 0),
                    'num_comments': hit.get('num_comments', 0)
                })

            print(f"✅ Fetched {len(stories)} HackerNews stories")
            return stories

        except Exception as e:
            print(f"❌ Error fetching HackerNews: {e}")
            return []

    def fetch_github_repo(self, repo_url: str = None, readme_content: str = None) -> Dict:
        """Fetch and analyze GitHub repository."""
        if readme_content:
            return {'readme': readme_content, 'metadata': {'source': 'user_provided'}}

        if not repo_url or not GITHUB_AVAILABLE or not self.github_client:
            return {'readme': '', 'metadata': {}}

        try:
            repo_path = repo_url.replace('https://github.com/', '').strip('/')
            print(f"📗 Fetching repo: {repo_path}")
            
            repo = self.github_client.get_repo(repo_path)
            readme = repo.get_readme().decoded_content.decode('utf-8')

            return {
                'readme': readme,
                'metadata': {
                    'name': repo.name,
                    'description': repo.description,
                    'stars': repo.stargazers_count,
                    'language': repo.language
                }
            }

        except Exception as e:
            print(f"❌ Error fetching GitHub repo: {e}")
            return {'readme': '', 'metadata': {}}

    def fetch_arxiv_for_project(self, project_description: str, max_results: int = 5) -> List[Dict]:
        """Fetch relevant arXiv papers for project."""
        words = project_description.split()[:100]
        search_query = " ".join(words[:20])
        return self.fetch_arxiv(query=search_query, max_results=max_results, years_back=5)

    def process_user_document(self, content: str = None, url: str = None) -> Dict:
        """Process user-provided document or URL."""
        if url:
            text = self.fetch_url_content(url)
            return {'content': text, 'source': 'url', 'url': url}
        elif content:
            return {'content': content, 'source': 'direct_input'}
        return {'content': '', 'source': 'none'}

    def fetch_url_content(self, url: str) -> str:
        """Fetch and extract text from URL."""
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            for script in soup(["script", "style"]):
                script.decompose()
            
            text = soup.get_text()
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = '\n'.join(chunk for chunk in chunks if chunk)
            
            return text[:5000]  # Limit to 5000 chars

        except Exception as e:
            print(f"❌ Error fetching URL: {e}")
            return ""

    def generate_context_summary(self, content: Dict) -> str:
        """Generate a summary of retrieved content."""
        summary_parts = []
        
        # External sources
        for source_name, items in content.get('sources', {}).items():
            if items:
                summary_parts.append(f"**{source_name.title()}:** {len(items)} items")
        
        # User content
        if content.get('user_provided'):
            for key, value in content['user_provided'].items():
                if isinstance(value, dict) and 'content' in value:
                    length = len(value['content'])
                    summary_parts.append(f"**{key.title()}:** {length} characters")
        
        if not summary_parts:
            return "No content retrieved"
        
        return "\n".join(summary_parts)


# Test function
if __name__ == "__main__":
    print("\n" + "="*70)
    print("🔍 TESTING MODULE 2: CONTENT RETRIEVAL")
    print("="*70)
    
    retriever = ContentRetrieverEnhanced()
    
    result = retriever.retrieve_for_topic(
        topic="Machine learning",
        post_type="AI Trend / News",
        max_per_source=2
    )
    
    print(f"\n✅ Retrieved: {result['context_summary']}")
    print("="*70)