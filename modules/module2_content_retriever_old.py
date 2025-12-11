"""
Module 2: Content Retriever Enhanced
Retrieves relevant content for all 4 post types with different strategies
"""

import requests
import arxiv
from newsapi import NewsApiClient
from typing import Dict, List, Optional, Tuple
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
    from sentence_transformers import SentenceTransformer, util
    ST_AVAILABLE = True
except ImportError:
    ST_AVAILABLE = False
    print("⚠️  sentence-transformers not available - Extractive summarization disabled")

# Optional abstractive summarization
HF_AVAILABLE = False
try:
    from transformers import pipeline  # type: ignore
    HF_AVAILABLE = True
except Exception:
    HF_AVAILABLE = False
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

        # Lazy sentence-transformer embedder and storage
        self._embedder = None  # initialized on first use if available
        self._hf_summarizer = None
        self.use_abstractive = use_abstractive and HF_AVAILABLE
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

            # If a general URL is provided (e.g., project docs, blog), fetch and attach
            if url:
                ext_text = self.fetch_url_content(url)
                if ext_text:
                    content['user_provided']['project']['external_content'] = {
                        'url': url,
                        'content': ext_text
                    }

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
        # Generate per-item mini-summaries for UI and prompts
        content['item_summaries'] = self.generate_item_summaries(content)

        print(f"\n✅ Retrieval complete:")
        print(f"   • External sources: {sum(len(v) for v in content['sources'].values())} items")
        print(f"   • User content: {len(content['user_provided'])} item(s)")

        return content

    def generate_item_summaries(self, content: Dict) -> List[Dict]:
        """Create per-item extractive mini-summaries for UI and prompts.
        Returns list of {source, title?, url?, summary}.
        """
        items: List[Dict] = []

        def add(source: str, title: str, url: str, text: str):
            summ = self._extractive_summary(text, max_sentences=2)
            if summ:
                items.append({
                    'source': source,
                    'title': title or None,
                    'url': url or None,
                    'summary': summ
                })

        src = content.get('sources', {})
        pt = content.get('post_type')

        # News articles
        for a in (src.get('news') or [])[:5]:
            title = a.get('title', '')
            desc = a.get('description', '')
            url = a.get('url', '')
            add('news', title, url, f"{title}. {desc}")

        # arXiv papers
        for p in (src.get('arxiv') or [])[:5]:
            title = p.get('title', '')
            summ = p.get('summary', '')
            url = p.get('url', '')
            add('arxiv', title, url, f"{title}. {summ}")

        # Hacker News stories (titles only)
        for h in (src.get('hackernews') or [])[:3]:
            title = h.get('title', '')
            url = h.get('url', '')
            add('hackernews', title, url, title)

        # Career Learning: document or URL
        doc_obj = (content.get('user_provided', {}).get('document') or {})
        doc = doc_obj.get('content', '')
        doc_url = doc_obj.get('url', '')
        if doc:
            add('document', 'Learning Resource', doc_url or '', doc)
        elif doc_url:
            # If content extraction failed, at least surface the link
            items.append({ 'source': 'document', 'title': 'Learning Resource', 'url': doc_url, 'summary': 'See linked resource' })

        # Project Update: README
        project = (content.get('user_provided', {}).get('project') or {})
        readme = project.get('readme', '')
        if readme:
            add('readme', 'Project README', '', readme)
        # Project Update: external content link
        ext = (project.get('external_content') or {})
        ext_url = ext.get('url', '')
        ext_text = ext.get('content', '')
        if ext_text:
            add('project_link', 'Project Link', ext_url or '', ext_text)
        elif ext_url:
            items.append({ 'source': 'project_link', 'title': 'Project Link', 'url': ext_url, 'summary': 'See project reference' })

        # Personal Insight
        insight = (content.get('user_provided', {}).get('insight') or {}).get('content', '')
        if insight:
            add('insight', 'Personal Insight', '', insight)

        return items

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

        if not repo_url:
            return {'readme': '', 'metadata': {}}

        repo_path = repo_url.replace('https://github.com/', '').strip('/')
        print(f"📗 Fetching repo: {repo_path}")

        # Try PyGithub first if available
        if GITHUB_AVAILABLE and self.github_client:
            try:
                repo = self.github_client.get_repo(repo_path)
                readme = repo.get_readme().decoded_content.decode('utf-8')
                return {
                    'readme': self._clean_markdown(readme),
                    'metadata': {
                        'name': repo.name,
                        'description': repo.description,
                        'stars': repo.stargazers_count,
                        'language': repo.language
                    }
                }
            except Exception as e:
                print(f"⚠️  PyGithub failed: {e}, trying raw URL")

        # Fallback: fetch raw README via HTTPS
        try:
            raw_url = f"https://raw.githubusercontent.com/{repo_path}/main/README.md"
            headers = {'User-Agent': 'Mozilla/5.0'}
            response = requests.get(raw_url, timeout=10, headers=headers)
            if response.status_code == 404:
                # Try 'master' branch
                raw_url = f"https://raw.githubusercontent.com/{repo_path}/master/README.md"
                response = requests.get(raw_url, timeout=10, headers=headers)
            response.raise_for_status()
            readme = response.text
            print(f"✅ Fetched README via raw URL")
            return {
                'readme': self._clean_markdown(readme),
                'metadata': {'source': 'raw_github'}
            }
        except Exception as e:
            print(f"❌ Error fetching GitHub README: {e}")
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
            headers = {
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
            }
            response = requests.get(url, timeout=20, headers=headers, allow_redirects=True)
            response.raise_for_status()
            html = response.content if isinstance(response.content, (bytes, bytearray)) else response.text
            soup = BeautifulSoup(html, 'html.parser')
            
            for script in soup(["script", "style"]):
                script.decompose()

            # Remove common navigation/aside/footer elements if present
            for tag in soup.find_all(["nav", "aside", "footer"]):
                tag.decompose()
            
            # Prefer main/article containers to avoid navigation noise
            container = (
                soup.find("article")
                or soup.find("main")
                or soup.find(attrs={"role": "main"})
                or soup.find("div", id=re.compile(r"content|main|post", re.I))
                or soup
            )

            # Extract paragraphs and headings from the container
            parts: List[str] = []
            for tag in container.find_all(["h1", "h2", "h3", "p", "li"], recursive=True):
                txt = (tag.get_text(separator=" ") or "").strip()
                # Skip very short boilerplate
                if len(txt.split()) >= 4:
                    parts.append(txt)
            # Fallback to whole-document text if container yields too little
            if len(" ".join(parts).split()) < 80:
                raw_text = soup.get_text(separator=" ")
                lines = (line.strip() for line in raw_text.splitlines())
                chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
                parts = [chunk for chunk in chunks if chunk]

            text = "\n".join(parts)

            # If extremely short, try meta description as fallback
            if len(text.split()) < 50:
                desc = ""
                m = soup.find("meta", attrs={"name": "description"})
                if m and m.get("content"):
                    desc = m["content"].strip()
                text = (desc + "\n" + text).strip()

            # Limit to avoid oversized payloads
            return text[:10000]

        except Exception as e:
            print(f"❌ Error fetching URL: {e}")
            return ""

    # -----------------------------
    # Sentence-Transformer Summarization (Extractive)
    # -----------------------------
    def _ensure_embedder(self):
        if self._embedder is None and ST_AVAILABLE:
            # Small, fast, good quality
            try:
                self._embedder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
                print("✅ SentenceTransformer loaded: all-MiniLM-L6-v2")
            except Exception as e:
                print(f"❌ Failed to load SentenceTransformer: {e}")
                self._embedder = None

    def _clean_markdown(self, text: str) -> str:
        """Remove markdown code blocks, HTML, and common prompt artifacts before summarization."""
        if not text:
            return ""
        # Remove code blocks (```...```)
        text = re.sub(r"```[\s\S]*?```", "", text)
        # Remove inline code (`...`)
        text = re.sub(r"`[^`]+`", "", text)
        # Remove HTML tags
        text = re.sub(r"<[^>]+>", "", text)
        # Remove markdown links but keep text: [text](url) -> text
        text = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", text)
        # Remove image markdown
        text = re.sub(r"!\[[^\]]*\]\([^\)]+\)", "", text)
        # Remove markdown headers (## Header)
        text = re.sub(r"^#+\s+", "", text, flags=re.MULTILINE)
        # Remove bullet/numbered list markers
        text = re.sub(r"^\s*[-*+\d\.]\s+", "", text, flags=re.MULTILINE)
        # Remove common prompt patterns (e.g., "Analyze the following...")
        text = re.sub(r"(?i)(analyze the following|provide a detailed critique|your critique should be)", "", text)
        # Collapse multiple whitespace
        text = re.sub(r"\s+", " ", text).strip()
        return text

    def _split_sentences(self, text: str) -> List[str]:
        # Simple splitter; avoids heavy dependencies
        text = re.sub(r"\s+", " ", (text or "").strip())
        # Split on punctuation boundaries
        parts = re.split(r"(?<=[.!?])\s+", text)
        # Filter overly short/long
        clean = []
        for s in parts:
            w = len(s.split())
            if 6 <= w <= 40:
                clean.append(s.strip())
        return clean[:200]  # cap

    def _extractive_summary(self, text: str, max_sentences: int = 4) -> str:
        if not text:
            return ""
        self._ensure_embedder()
        sents = self._split_sentences(text)
        if not sents:
            # fallback to truncate
            return text[:400]
        if not self._embedder:
            # If embedder missing, pick first k sentences
            return " ".join(sents[:max_sentences])

        # Embed sentences and select by centrality
        emb = self._embedder.encode(sents, convert_to_tensor=True, normalize_embeddings=True)
        centroid = emb.mean(dim=0, keepdim=True)
        sims = util.cos_sim(emb, centroid).squeeze(1)
        # Indices of top sentences
        top_idx = sims.topk(k=min(max_sentences, len(sents))).indices.tolist()
        # Keep original order for readability
        top_idx_sorted = sorted(top_idx)
        sel = [sents[i] for i in top_idx_sorted]
        return " ".join(sel)

    def _ensure_hf_summarizer(self):
        if self._hf_summarizer is None and HF_AVAILABLE and self.use_abstractive:
            try:
                # Use the requested summarization model
                self._hf_summarizer = pipeline("summarization", model="facebook/bart-large-cnn")
                print("✅ HF summarizer loaded: facebook/bart-large-cnn")
            except Exception as e:
                print(f"❌ Failed to load HF summarizer: {e}")
                self._hf_summarizer = None

    def _build_corpus_for_news(self, content: Dict) -> str:
        parts: List[str] = []
        news = content.get('sources', {}).get('news', []) or []
        for a in news:
            tt = a.get('title') or ''
            dd = a.get('description') or ''
            parts.append(f"{tt}. {dd}")
        arx = content.get('sources', {}).get('arxiv', []) or []
        for p in arx:
            parts.append(f"{p.get('title','')}. {p.get('summary','')}")
        hn = content.get('sources', {}).get('hackernews', []) or []
        for h in hn:
            parts.append(h.get('title',''))
        return " \n".join([p for p in parts if p])

    def _build_corpus_for_learning(self, content: Dict) -> str:
        doc = (content.get('user_provided', {}).get('document') or {}).get('content', '')
        return doc

    def _build_corpus_for_project(self, content: Dict) -> str:
        project = (content.get('user_provided', {}).get('project') or {})
        readme = project.get('readme', '')
        external = (project.get('external_content') or {}).get('content', '')
        # Optionally append paper titles for context
        arx = content.get('sources', {}).get('arxiv', []) or []
        extra = ". ".join([p.get('title','') for p in arx[:3]])
        corpus_parts = [readme, external, extra]
        corpus = "\n".join([p for p in corpus_parts if p]).strip()
        return corpus

    def _build_corpus_for_insight(self, content: Dict) -> str:
        return (content.get('user_provided', {}).get('insight') or {}).get('content', '')

    def generate_context_summary(self, content: Dict) -> str:
        """Generate a post-type-aware extractive summary using SentenceTransformer."""
        pt = content.get('post_type')
        # Build corpus based on post type
        corpus = ""
        if pt == "AI Trend / News":
            corpus = self._build_corpus_for_news(content)
        elif pt == "Career Learning":
            corpus = self._build_corpus_for_learning(content)
        elif pt == "Project Update":
            corpus = self._build_corpus_for_project(content)
        elif pt == "Personal Insight":
            corpus = self._build_corpus_for_insight(content)

        # Extractive summary with minimum word enforcement
        summary_text = self._extractive_summary(corpus, max_sentences=4)
        def word_count(s: str) -> int:
            return len((s or "").split())
        # If too short, attempt to expand by increasing number of sentences
        if word_count(summary_text) < 50:
            summary_text = self._extractive_summary(corpus, max_sentences=6)
        if word_count(summary_text) < 50:
            summary_text = self._extractive_summary(corpus, max_sentences=8)
        # Try HF abstractive summarization if available and still short
        if word_count(summary_text) < 50 and self.use_abstractive and corpus:
            self._ensure_hf_summarizer()
            if self._hf_summarizer:
                try:
                    # Limit corpus length to avoid overlong inputs
                    truncated = " ".join(corpus.split()[:1200])
                    out = self._hf_summarizer(truncated, max_length=220, min_length=90, do_sample=False)
                    if out and isinstance(out, list) and out[0].get('summary_text'):
                        summary_text = out[0]['summary_text']
                except Exception as e:
                    print(f"❌ HF summarization failed: {e}")
        # Final fallback: if still short, append more from corpus directly
        if word_count(summary_text) < 50 and corpus:
            extra = " ".join(self._split_sentences(corpus)[0:10])
            # Avoid duplication
            if extra:
                combined = (summary_text + " " + extra).strip()
                # Keep to a reasonable size
                summary_text = " ".join(combined.split()[:200])

        # Add lightweight counts to the header for context visibility
        counts = []
        for source_name, items in content.get('sources', {}).items():
            if items:
                counts.append(f"{source_name.title()}: {len(items)} items")
        counts_line = (" | ".join(counts)) if counts else None

        if summary_text:
            if counts_line:
                return f"{summary_text}\n\n({counts_line})"
            return summary_text

        # Fallback minimal message
        # Always include reference links if available for link-driven types,
        # even when there are no external sources (counts_line is empty).
        pt = content.get('post_type')
        link_lines: List[str] = []
        if pt in ("Career Learning", "Project Update"):
            doc_obj = (content.get('user_provided', {}).get('document') or {})
            if doc_obj.get('url'):
                link_lines.append(f"Resource: {doc_obj.get('url')}")
            project = (content.get('user_provided', {}).get('project') or {})
            ext = (project.get('external_content') or {})
            if ext.get('url'):
                link_lines.append(f"Project link: {ext.get('url')}")
        links = ("\n".join(link_lines)).strip()
        if counts_line and links:
            return f"{links}\n({counts_line})"
        if counts_line:
            return f"({counts_line})"
        if links:
            return links
        return "No content retrieved"

    # Pretty summary for test harness or logs (AURA.ipynb style)
    def get_content_summary(self, content: Dict) -> str:
        lines: List[str] = []
        lines.append("Summary\n" + (content.get('context_summary') or "No content retrieved"))
        # Add references
        pt = content.get('post_type')
        if pt in ("Career Learning", "Project Update"):
            doc_obj = (content.get('user_provided', {}).get('document') or {})
            if doc_obj.get('url'):
                lines.append(f"Resource: {doc_obj.get('url')}")
            project = (content.get('user_provided', {}).get('project') or {})
            ext = (project.get('external_content') or {})
            if ext.get('url'):
                lines.append(f"Project link: {ext.get('url')}")
        return "\n".join(lines)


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