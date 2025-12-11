"""
Module 2: Content Retriever Enhanced
Retrieves relevant content for all 4 post types with different strategies
"""

import requests
import arxiv
from newsapi import NewsApiClient
from typing import Dict, List, Optional
from datetime import datetime, timedelta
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
    import PyPDF2
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    print("⚠️  PyPDF2 not available - PDF reading disabled")

try:
    import docx
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    print("⚠️  python-docx not available - DOCX reading disabled")

try:
    from transformers import pipeline
    SUMMARIZATION_AVAILABLE = True
except ImportError:
    SUMMARIZATION_AVAILABLE = False
    print("⚠️  transformers not available - Abstractive summarization disabled")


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
        github_token: Optional[str] = None,
        use_abstractive: bool = False
    ):
        """
        Initialize retriever with API keys.

        Args:
            newsapi_key: NewsAPI key (for AI Trend/News)
            github_token: GitHub personal access token (for private repos)
            use_abstractive: Enable abstractive summarization
        """
        self.newsapi_key = newsapi_key
        self.github_token = github_token
        self.use_abstractive = use_abstractive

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

    # ========================================================================
    # EXISTING METHODS - AI TREND / NEWS
    # ========================================================================

    def fetch_news(self, query: str, max_results: int = 5) -> List[Dict]:
        """Fetch recent tech news articles using NewsAPI."""
        if not self.newsapi_client:
            print("⚠️  NewsAPI client not initialized.")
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

    # ========================================================================
    # DOCUMENT PROCESSING (Career Learning)
    # ========================================================================

    def process_user_document(
        self,
        content: str = None,
        file_path: str = None,
        url: str = None
    ) -> Dict:
        """
        Process user-provided content for Career Learning.

        Args:
            content: Direct text input
            file_path: Path to uploaded file (PDF, DOCX, TXT)
            url: URL to fetch content from

        Returns:
            Processed content dictionary
        """
        print("\n📄 Processing user content...")

        processed = {
            'source': 'User Content',
            'content': '',
            'metadata': {}
        }

        # Priority 1: Direct text
        if content:
            processed['content'] = content.strip()
            processed['metadata']['input_type'] = 'text'
            print(f"✅ Processed text input ({len(content)} chars)")

        # Priority 2: File upload
        elif file_path:
            processed['content'] = self._read_file(file_path)
            processed['metadata']['input_type'] = 'file'
            processed['metadata']['file_path'] = file_path
            print(f"✅ Processed file ({len(processed['content'])} chars)")

        # Priority 3: URL
        elif url:
            processed['content'] = self.fetch_url_content(url)
            processed['metadata']['input_type'] = 'url'
            processed['metadata']['url'] = url
            print(f"✅ Fetched URL content ({len(processed['content'])} chars)")

        return processed

    def _read_file(self, file_path: str) -> str:
        """Read content from uploaded file."""
        ext = file_path.lower().split('.')[-1]

        try:
            # PDF
            if ext == 'pdf' and PDF_AVAILABLE:
                with open(file_path, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    text = ""
                    for page in reader.pages:
                        text += page.extract_text()
                    return text

            # DOCX
            elif ext in ['docx', 'doc'] and DOCX_AVAILABLE:
                doc = docx.Document(file_path)
                text = "\n".join([para.text for para in doc.paragraphs])
                return text

            # TXT or fallback
            else:
                with open(file_path, 'r', encoding='utf-8') as f:
                    return f.read()

        except Exception as e:
            print(f"❌ Error reading file: {e}")
            return ""

    def fetch_url_content(self, url: str) -> str:
        """Fetch and extract text from URL."""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            }
            response = requests.get(url, timeout=20, headers=headers, allow_redirects=True)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "aside", "footer"]):
                script.decompose()
            
            # Prefer main/article containers
            container = (
                soup.find("article")
                or soup.find("main")
                or soup.find(attrs={"role": "main"})
                or soup.find("div", id=re.compile(r"content|main|post", re.I))
                or soup
            )

            # Extract paragraphs and headings
            parts = []
            for tag in container.find_all(["h1", "h2", "h3", "p", "li"], recursive=True):
                txt = (tag.get_text(separator=" ") or "").strip()
                if len(txt.split()) >= 4:
                    parts.append(txt)
            
            # Fallback to whole-document text if too little
            if len(" ".join(parts).split()) < 80:
                raw_text = soup.get_text(separator=" ")
                lines = (line.strip() for line in raw_text.splitlines())
                chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
                parts = [chunk for chunk in chunks if chunk]

            text = "\n".join(parts)

            # Meta description fallback if extremely short
            if len(text.split()) < 50:
                meta = soup.find("meta", attrs={"name": "description"})
                if meta and meta.get("content"):
                    text = (meta["content"].strip() + "\n" + text).strip()

            return text[:10000]

        except Exception as e:
            print(f"❌ Error fetching URL: {e}")
            return ""

    # ========================================================================
    # GITHUB INTEGRATION (Project Update)
    # ========================================================================

    def fetch_github_repo(
        self,
        repo_url: str = None,
        readme_content: str = None
    ) -> Dict:
        """
        Fetch and analyze GitHub repository.

        Args:
            repo_url: GitHub repo URL (e.g., "https://github.com/user/repo")
            readme_content: Or directly pasted README content

        Returns:
            Repository analysis with README and metadata
        """
        print("\n🔍 Processing project content...")

        repo_data = {
            'source': 'GitHub Repository',
            'readme': '',
            'important_files': [],
            'tech_stack': [],
            'metadata': {}
        }

        # If README pasted directly
        if readme_content and not repo_url:
            print("📝 Using pasted README content")
            repo_data['readme'] = self._clean_markdown(readme_content)
            repo_data['metadata']['input_type'] = 'pasted_readme'
            print(f"✅ README processed ({len(readme_content)} chars)")
            return repo_data

        # If GitHub URL provided
        if not repo_url:
            return repo_data

        repo_path = repo_url.replace('https://github.com/', '').strip('/')
        print(f"📗 Fetching repo: {repo_path}")

        # Try PyGithub first if available
        if GITHUB_AVAILABLE and self.github_client:
            try:
                repo = self.github_client.get_repo(repo_path)
                readme = repo.get_readme().decoded_content.decode('utf-8')
                repo_data['readme'] = self._clean_markdown(readme)
                repo_data['metadata'] = {
                    'name': repo.name,
                    'description': repo.description,
                    'stars': repo.stargazers_count,
                    'language': repo.language
                }
                print(f"✅ Fetched via PyGithub")
                return repo_data
            except Exception as e:
                print(f"⚠️  PyGithub failed: {e}, trying raw URL")

        # Fallback: fetch raw README via HTTPS
        try:
            raw_url = f"https://raw.githubusercontent.com/{repo_path}/main/README.md"
            headers = {'User-Agent': 'Mozilla/5.0'}
            response = requests.get(raw_url, timeout=10, headers=headers)
            if response.status_code == 404:
                raw_url = f"https://raw.githubusercontent.com/{repo_path}/master/README.md"
                response = requests.get(raw_url, timeout=10, headers=headers)
            response.raise_for_status()
            readme = response.text
            repo_data['readme'] = self._clean_markdown(readme)
            repo_data['metadata'] = {'source': 'raw_github'}
            print(f"✅ Fetched README via raw URL")
            return repo_data
        except Exception as e:
            print(f"❌ Error fetching GitHub README: {e}")
            return repo_data

    def _clean_markdown(self, text: str) -> str:
        """Remove markdown code blocks, HTML, and prompt artifacts."""
        if not text:
            return ""
        # Remove code blocks
        text = re.sub(r"```[\s\S]*?```", "", text)
        # Remove inline code
        text = re.sub(r"`[^`]+`", "", text)
        # Remove HTML tags
        text = re.sub(r"<[^>]+>", "", text)
        # Remove markdown links but keep text: [text](url) -> text
        text = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", text)
        # Remove image markdown
        text = re.sub(r"!\[[^\]]*\]\([^\)]+\)", "", text)
        # Remove markdown headers
        text = re.sub(r"^#+\s+", "", text, flags=re.MULTILINE)
        # Remove bullet/numbered list markers
        text = re.sub(r"^\s*[-*+\d\.]\s+", "", text, flags=re.MULTILINE)
        # Remove common prompt patterns
        text = re.sub(r"(?i)(analyze the following|provide a detailed critique|your critique should be)", "", text)
        # Collapse whitespace
        text = re.sub(r"\s+", " ", text).strip()
        return text

    def fetch_arxiv_for_project(
        self,
        project_description: str,
        max_results: int = 5
    ) -> List[Dict]:
        """Fetch relevant arXiv papers for project (last 5 years)."""
        print(f"\n📚 Searching arXiv for related research...")
        words = project_description.split()[:100]
        search_query = " ".join(words[:20])
        return self.fetch_arxiv(query=search_query, max_results=max_results, years_back=5)

    # ========================================================================
    # LIGHT CONTEXT RETRIEVAL (Personal Insight)
    # ========================================================================

    def fetch_light_context(self, topic: str, max_results: int = 3) -> List[Dict]:
        """Fetch minimal external content for Personal Insight."""
        print(f"\n🔍 Fetching light context...")
        return self.fetch_hackernews(topic, max_results)

    # ========================================================================
    # ENHANCED ORCHESTRATION - ALL POST TYPES
    # ========================================================================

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

        Args:
            topic: The topic
            post_type: Type (AI Trend, Career Learning, Project Update, Personal Insight)
            max_per_source: Max items per source
            user_content: Direct text input
            file_path: Uploaded file path
            url: URL to fetch
            github_repo: GitHub repo URL

        Returns:
            Dictionary with all retrieved content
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

        # AI Trend / News - External content heavy
        if post_type == "AI Trend / News":
            content['sources']['news'] = self.fetch_news(topic, max_per_source)
            time.sleep(0.5)
            content['sources']['arxiv'] = self.fetch_arxiv(topic, max_per_source)
            time.sleep(0.5)
            content['sources']['hackernews'] = self.fetch_hackernews(topic, max_per_source)

        # Career Learning - User content ONLY
        elif post_type == "Career Learning":
            user_doc = self.process_user_document(
                content=user_content,
                file_path=file_path,
                url=url
            )
            content['user_provided']['document'] = user_doc
            print("✅ Using user content only (no external retrieval)")

        # Project Update - Project docs + tech papers
        elif post_type == "Project Update":
            project_data = self.fetch_github_repo(
                repo_url=github_repo,
                readme_content=user_content
            )
            content['user_provided']['project'] = project_data

            # Fetch relevant arXiv papers
            if project_data['readme']:
                papers = self.fetch_arxiv_for_project(
                    project_description=project_data['readme'],
                    max_results=5
                )
                content['sources']['arxiv'] = papers
                time.sleep(0.5)

        # Personal Insight - User input + light context
        elif post_type == "Personal Insight":
            if user_content:
                content['user_provided']['insight'] = {
                    'content': user_content,
                    'length': len(user_content)
                }
                print(f"✅ Personal insight captured ({len(user_content)} chars)")

            # Fetch minimal external content
            context_items = self.fetch_light_context(topic, max_results=2)
            content['sources']['context'] = context_items

        # Store for later use
        self.retrieved_content = content

        # Generate context summary
        content['context_summary'] = self.generate_context_summary(content)
        content['item_summaries'] = self.generate_item_summaries(content)

        total_external = sum(len(items) for items in content['sources'].values())
        total_user = len(content['user_provided'])
        print(f"\n✅ Retrieval complete:")
        print(f"   • External sources: {total_external} items")
        print(f"   • User content: {total_user} item(s)")

        return content

    # ========================================================================
    # CONTENT SUMMARIZATION
    # ========================================================================

    def _load_summarizer(self):
        """Lazy load summarization model on CPU."""
        if self.summarizer is None and SUMMARIZATION_AVAILABLE and self.use_abstractive:
            print("🔧 Loading summarization model (facebook/bart-large-cnn) on CPU...")
            try:
                self.summarizer = pipeline(
                    "summarization",
                    model="facebook/bart-large-cnn",
                    device=-1  # CPU
                )
                print("✅ Summarizer loaded (on CPU)")
            except Exception as e:
                print(f"⚠️  Summarizer loading failed: {e}")
                self.summarizer = None

    def generate_context_summary(self, content: Dict) -> str:
        """Generate a unified summary of retrieved content."""
        print("\n📝 Generating context summary...")
        
        # Load summarizer if needed
        self._load_summarizer()

        # Collect all texts
        all_texts = []
        
        # User-provided content
        if content.get('user_provided'):
            for key, data in content['user_provided'].items():
                if key == 'document':
                    all_texts.append(data['content'][:3000])
                elif key == 'project':
                    all_texts.append(data['readme'][:3000])
                elif key == 'insight':
                    all_texts.append(data['content'])

        # External sources
        if content.get('sources'):
            for source_name, items in content['sources'].items():
                for item in items[:3]:
                    text = item.get('title', '')
                    if 'description' in item:
                        text += " " + item['description']
                    elif 'summary' in item:
                        text += " " + item['summary'][:500]
                    if text.strip():
                        all_texts.append(text)

        if not all_texts:
            # Fallback: if no content but there's a URL, show that
            pt = content.get('post_type')
            if pt == "Career Learning":
                doc_obj = content.get('user_provided', {}).get('document', {})
                if doc_obj.get('url'):
                    return f"Resource: {doc_obj['url']}\n(Content could not be extracted)"
            elif pt == "Project Update":
                project = content.get('user_provided', {}).get('project', {})
                if project.get('metadata', {}).get('source') == 'raw_github' or project.get('readme'):
                    return "GitHub repository content retrieved but summarization unavailable."
            return "No content available for summarization."

        combined_text = " ".join(all_texts)

        # Attempt summarization if available
        if self.summarizer and len(combined_text) > 100:
            try:
                if len(combined_text) > 4000:
                    combined_text = combined_text[:4000]
                    
                summary_output = self.summarizer(
                    combined_text,
                    max_length=200,
                    min_length=50,
                    do_sample=False,
                    truncation=True
                )
                summary_text = summary_output[0]['summary_text']
                print("✅ Summary generated (abstractive)")
                return summary_text
            except Exception as e:
                print(f"⚠️  Summarization error: {e}, using extractive")

        # Fallback: extractive summary (first 200 words)
        words = combined_text.split()[:200]
        summary = " ".join(words)
        if not summary or len(words) < 10:
            # If summary is too short or empty, add context about the source
            pt = content.get('post_type')
            if pt == "Career Learning":
                doc_obj = content.get('user_provided', {}).get('document', {})
                if doc_obj.get('url'):
                    summary = f"Resource: {doc_obj['url']}\n(Limited content extracted)"
            elif pt == "Project Update":
                project = content.get('user_provided', {}).get('project', {})
                meta = project.get('metadata', {})
                if meta.get('name'):
                    summary = f"GitHub project: {meta['name']}\n{meta.get('description', '')}"
        print("✅ Summary generated (extractive)")
        return summary

    def generate_item_summaries(self, content: Dict) -> List[Dict]:
        """Create per-item mini-summaries for UI."""
        items = []

        def add(source: str, title: str, url: str, text: str):
            preview = " ".join(text.split()[:30])
            items.append({
                'source': source,
                'title': title or None,
                'url': url or None,
                'summary': preview
            })

        src = content.get('sources', {})

        # News articles
        for a in (src.get('news') or [])[:5]:
            add('news', a.get('title', ''), a.get('url', ''), f"{a.get('title', '')}. {a.get('description', '')}")

        # arXiv papers
        for p in (src.get('arxiv') or [])[:5]:
            add('arxiv', p.get('title', ''), p.get('url', ''), f"{p.get('title', '')}. {p.get('summary', '')}")

        # Hacker News
        for h in (src.get('hackernews') or [])[:3]:
            add('hackernews', h.get('title', ''), h.get('url', ''), h.get('title', ''))

        # Career Learning document
        doc_obj = (content.get('user_provided', {}).get('document') or {})
        doc = doc_obj.get('content', '')
        doc_url = doc_obj.get('url', '')
        if doc:
            add('document', 'Learning Resource', doc_url or '', doc)
        elif doc_url:
            items.append({'source': 'document', 'title': 'Learning Resource', 'url': doc_url, 'summary': 'See linked resource'})

        # Project Update README
        project = (content.get('user_provided', {}).get('project') or {})
        readme = project.get('readme', '')
        if readme:
            add('readme', 'Project README', '', readme)

        # Personal Insight
        insight = (content.get('user_provided', {}).get('insight') or {}).get('content', '')
        if insight:
            add('insight', 'Personal Insight', '', insight)

        return items

    def get_content_summary(self, content: Dict) -> str:
        """Generate a text summary of retrieved content."""
        if not content:
            return "No content retrieved."

        summary = f"📊 Content Summary for: {content['topic']}\n"
        summary += f"📋 Post Type: {content['post_type']}\n"
        summary += "=" * 70 + "\n\n"

        if content.get('user_provided'):
            summary += "👤 USER PROVIDED CONTENT:\n"
            for key, data in content['user_provided'].items():
                if key == 'document':
                    summary += f"   • Document: {len(data['content'])} chars\n"
                elif key == 'project':
                    summary += f"   • README: {len(data['readme'])} chars\n"
                elif key == 'insight':
                    summary += f"   • Personal insight: {data['length']} chars\n"
            summary += "\n"

        if content.get('sources'):
            summary += "🌐 EXTERNAL SOURCES:\n"
            for source_name, items in content['sources'].items():
                summary += f"   • {source_name.upper()}: {len(items)} items\n"
            summary += "\n"

        summary += "=" * 70
        return summary


# Test function
if __name__ == "__main__":
    print("\n" + "="*70)
    print("🔍 TESTING MODULE 2: CONTENT RETRIEVAL")
    print("="*70)
    
    retriever = ContentRetrieverEnhanced(use_abstractive=True)
    
    result = retriever.retrieve_for_topic(
        topic="Machine learning",
        post_type="AI Trend / News",
        max_per_source=2
    )
    
    print(f"\n✅ Context Summary:\n{result.get('context_summary', 'N/A')}")
    print("="*70)
