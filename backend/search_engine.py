import re
import math
import logging
from collections import Counter
from ddgs import DDGS

logger = logging.getLogger(__name__)


class SearchEngine:
    """DuckDuckGo search with smart extractive summarization."""

    # Query type patterns for adaptive summarization
    QUERY_TYPES = {
        'who': re.compile(r'^who\b', re.I),
        'what': re.compile(r'^what\b', re.I),
        'when': re.compile(r'^when\b', re.I),
        'where': re.compile(r'^where\b', re.I),
        'how': re.compile(r'^how\b', re.I),
        'why': re.compile(r'^why\b', re.I),
        'define': re.compile(r'^(define|definition|meaning)\b', re.I),
        'compare': re.compile(r'\b(vs|versus|compared?\s+to|difference\s+between)\b', re.I),
    }

    NOISE_PATTERNS = [
        re.compile(p, re.I) for p in [
            r'About \d+[\d,]* results',
            r'^\d+\s*\.{2,}',
            r'\bRead more\b', r'\bLearn more\b', r'\bClick here\b',
            r'\bSign up\b', r'\bSubscribe\b', r'\bLog in\b',
            r'\bRelated searches\b', r'\bSee also\b',
            r'\bExplore \w+.{0,10}remark',
            r'^\w+ results for\b',
            r'\bCookies?\b.{0,30}\bprivacy\b',
            r'\bAdvertisement\b', r'\bSponsored\b',
            r'\bShare this\b', r'\bFollow us\b',
            r'^\.{3,}', r'^\d+$',
        ]
    ]

    def search(self, query, max_results=10):
        """Search DuckDuckGo and return cleaned results using HTML parsing."""
        try:
            # First try the HTML endpoint for cleaner text
            results = self._search_html(query, max_results)
            if results:
                return results
            # Fallback to ddgs library
            results = list(DDGS().text(query, max_results=max_results))
            for r in results:
                r['body'] = self._fix_ddg_spacing(r.get('body', ''))
            return results
        except Exception as e:
            logger.error(f"Search error: {e}")
            return []

    def _search_html(self, query, max_results=10):
        """Search DuckDuckGo HTML endpoint for properly spaced text."""
        import requests
        from bs4 import BeautifulSoup
        try:
            resp = requests.get(
                "https://html.duckduckgo.com/html/",
                params={"q": query},
                headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"},
                timeout=8,
            )
            if resp.status_code != 200:
                return []
            soup = BeautifulSoup(resp.text, 'lxml')
            results = []
            for item in soup.select('.result'):
                title_el = item.select_one('.result__a')
                snippet_el = item.select_one('.result__snippet')
                link_el = item.select_one('.result__url')
                if not title_el or not snippet_el:
                    continue
                title = title_el.get_text(separator=' ').strip()
                # Get snippet HTML, replace bold tags with spaces, then extract text
                snippet_html = str(snippet_el)
                snippet_html = re.sub(r'</?b>', ' ', snippet_html)
                snippet_html = re.sub(r'</?strong>', ' ', snippet_html)
                snippet_html = re.sub(r'</?em>', ' ', snippet_html)
                from bs4 import BeautifulSoup as BS
                body = BS(snippet_html, 'lxml').get_text().strip()
                href = ''
                if link_el:
                    href = link_el.get('href', '') or link_el.get_text(strip=True)
                elif title_el.get('href'):
                    href = title_el.get('href', '')
                # Clean up DDG redirect URLs
                if 'uddg=' in href:
                    import urllib.parse
                    parsed = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
                    href = parsed.get('uddg', [href])[0]
                if title and body:
                    body = self._fix_word_spacing(body)
                    results.append({
                        'title': title,
                        'body': re.sub(r'\s+', ' ', body),
                        'href': href,
                    })
                if len(results) >= max_results:
                    break
            return results
        except Exception as e:
            logger.error(f"HTML search fallback: {e}")
            return []

    def _fix_ddg_spacing(self, text):
        """Fix DuckDuckGo's stripped-bold spacing issues."""
        text = re.sub(r'<[^>]+>', ' ', text)
        text = re.sub(r'\[\w{1,3}\]', '', text)
        text = self._fix_word_spacing(text)
        return text

    def _fix_word_spacing(self, text):
        """Fix concatenated words from stripped HTML bold tags."""
        # Add space between lowercase→uppercase: "MuskWas" → "Musk Was"
        text = re.sub(r'([a-z])([A-Z])', r'\1 \2', text)
        # Add space after punctuation followed by letter: "Africa.Musk" → "Africa. Musk"
        text = re.sub(r'([.!?,;:])([A-Za-z])', r'\1 \2', text)
        # Add space before punctuation preceded by letter and followed by uppercase
        text = re.sub(r'([a-z])\.([A-Z])', r'\1. \2', text)
        # Fix "word,word" → "word, word"
        text = re.sub(r'(\w),(\w)', r'\1, \2', text)
        # Collapse spaces
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def _detect_query_type(self, query):
        """Detect what type of question the user is asking."""
        for qtype, pattern in self.QUERY_TYPES.items():
            if pattern.search(query):
                return qtype
        return 'general'

    def _extract_subject(self, query):
        """Extract the main subject/entity from a query."""
        # Remove question words and common verbs
        cleaned = re.sub(
            r'^(who|what|when|where|how|why|is|are|was|were|do|does|did|can|tell me about|define|explain)\s+',
            '', query.lower()
        ).strip()
        cleaned = re.sub(r'\?$', '', cleaned).strip()
        return cleaned

    def summarize(self, query, results):
        """Create an intelligent, coherent summary from search results."""
        if not results:
            return "I couldn't find any relevant information for your query."

        query_type = self._detect_query_type(query)
        subject = self._extract_subject(query)
        query_words = self._important_words(query)

        # Collect and score all sentences
        all_sentences = []
        for idx, result in enumerate(results):
            body = result.get('body', '')
            title = result.get('title', '')
            sentences = self._split_sentences(body)
            for pos, sent in enumerate(sentences):
                wc = len(sent.split())
                if wc >= 5:
                    all_sentences.append({
                        'text': sent,
                        'source_idx': idx,
                        'position': pos,
                        'title': title,
                        'url': result.get('href', ''),
                    })

        if not all_sentences:
            texts = [r.get('body', '') for r in results[:3] if r.get('body')]
            return ' '.join(texts) if texts else "No detailed information found."

        # Score
        self._score_sentences(all_sentences, query_words, query_type, subject)

        # Deduplicate
        unique = self._deduplicate(all_sentences)

        # Select top 4-6 for conciseness
        top = unique[:5]

        # Re-order for coherence
        top.sort(key=lambda s: (s['source_idx'], s['position']))

        return self._build_summary(top, query, query_type, subject)

    # ---- internal helpers ----

    def _clean_text(self, text):
        """Remove date prefixes, timestamps, and noise from text."""
        text = re.sub(r'^(?:\w+ \d{1,2},?\s*\d{4}\s*[-\u2013]\s*)', '', text)
        text = re.sub(r'^(?:\d+ (?:days?|hours?|minutes?|weeks?|months?) ago\s*[-\u2013]\s*)', '', text)
        text = re.sub(r'(?:\w+ \d{1,2},?\s*\d{4}\s*[-\u2013]\s*)', '', text)
        text = re.sub(r'(?:\d+ (?:days?|hours?|minutes?|weeks?|months?) ago\s*[-\u2013]\s*)', '', text)
        text = re.sub(r'\d+\s*(?:days?|hours?|weeks?|months?)\s*ago\s*[·\-\u2013]\s*', '', text)
        text = re.sub(r'^(?:Updated|Published|Posted|Written|By)\s*:\s*', '', text, flags=re.IGNORECASE)
        # Remove pronunciation guides /ˈiːlɒn/ EE-lon
        text = re.sub(r'/[^/]+/\s*[A-Z]+-[a-z]+;?\s*', '', text)
        text = re.sub(r'\([^)]{0,40}pronunciation[^)]*\)', '', text, flags=re.IGNORECASE)
        text = re.sub(r'\[\w{1,3}\]', '', text)
        text = re.sub(r'<[^>]+>', ' ', text)
        text = re.sub(r'\s+', ' ', text).strip()
        # Fix concatenated words
        text = re.sub(r'([a-z])([A-Z])', r'\1 \2', text)
        text = re.sub(r'([.!?,;:])([A-Za-z])', r'\1 \2', text)
        text = re.sub(r'(\w),(\w)', r'\1, \2', text)
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def _split_sentences(self, text):
        """Split text into sentences, respecting abbreviations."""
        text = self._clean_text(text)
        text = re.sub(
            r'\b(Mr|Mrs|Ms|Dr|Prof|Jr|Sr|vs|etc|inc|ltd|co|approx|dept|avg|est|govt)\.',
            r'\1<ABBR>', text, flags=re.IGNORECASE
        )
        parts = re.split(r'(?<=[.!?])\s+', text)
        return [p.replace('<ABBR>', '.').strip() for p in parts if p.strip()]

    def _important_words(self, query):
        """Extract meaningful words from the query."""
        stops = {
            'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been',
            'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
            'would', 'could', 'should', 'may', 'might', 'can', 'shall',
            'to', 'of', 'in', 'for', 'on', 'with', 'at', 'by', 'from',
            'up', 'about', 'into', 'over', 'after', 'what', 'who', 'how',
            'when', 'where', 'why', 'which', 'that', 'this', 'these',
            'those', 'it', 'its', 'i', 'me', 'my', 'we', 'our', 'you',
            'your', 'he', 'she', 'they', 'them', 'their', 'and', 'or',
            'but', 'not', 'no', 'if', 'so', 'tell', 'find', 'show',
            'define', 'explain', 'describe', 'meaning',
        }
        words = re.findall(r'\b\w+\b', query.lower())
        return [w for w in words if w not in stops and len(w) > 1]

    def _score_sentences(self, sentences, query_words, query_type, subject):
        """Score each sentence by relevance using query-adaptive TF-IDF."""
        doc_freq = Counter()
        for s in sentences:
            for w in set(s['text'].lower().split()):
                doc_freq[w] += 1
        total = len(sentences) or 1

        subject_words = set(subject.lower().split())

        for s in sentences:
            text_lower = s['text'].lower()
            text_words = set(text_lower.split())
            score = 0.0

            # Query-word overlap with IDF
            for qw in query_words:
                if qw in text_lower:
                    idf = math.log(total / (1 + doc_freq.get(qw, 0)))
                    score += 1 + idf
                    if qw in text_words:
                        score += 0.5

            # Subject presence bonus
            subject_overlap = len(subject_words & text_words)
            if subject_overlap > 0:
                score += subject_overlap * 1.5

            # Position bonus
            score += max(0, (10 - s['source_idx'])) * 0.25

            # Length preference
            wc = len(s['text'].split())
            if 12 <= wc <= 35:
                score += 1.5
            elif 8 <= wc < 12:
                score += 0.8
            elif wc > 35:
                score += 0.3

            # Information density
            if re.search(r'\b\d{4}\b', s['text']):
                score += 0.5
            if re.search(r'\d', s['text']):
                score += 0.2

            # Query-type specific bonuses
            if query_type == 'who':
                if re.search(r'\b(born|founded|known|famous|created|invented|discovered)\b', text_lower):
                    score += 2.0
            elif query_type == 'when':
                if re.search(r'\b\d{4}\b|\b\d{1,2}\s+\w+\s+\d{4}\b', s['text']):
                    score += 2.0
            elif query_type == 'where':
                if re.search(r'\b(located|situated|found|city|country|state|region)\b', text_lower):
                    score += 2.0
            elif query_type == 'define':
                if re.search(r'\b(is\s+a|refers\s+to|defined\s+as|means|term\s+for)\b', text_lower):
                    score += 2.5
            elif query_type == 'how':
                if re.search(r'\b(by|through|using|process|step|method|way)\b', text_lower):
                    score += 1.5

            # Penalize noise
            if s['text'].strip().endswith('?'):
                score -= 2.0
            if wc < 5:
                score -= 3.0
            for pat in self.NOISE_PATTERNS:
                if pat.search(s['text']):
                    score -= 10.0
                    break

            # Penalize promotional/clickbait
            if re.search(r'\b(buy|sale|discount|offer|free trial|sign up)\b', text_lower):
                score -= 5.0

            s['score'] = score

        sentences.sort(key=lambda s: s['score'], reverse=True)

    def _deduplicate(self, sentences, threshold=0.5):
        """Remove near-duplicate sentences using Jaccard similarity."""
        kept = []
        for s in sentences:
            s_words = set(s['text'].lower().split())
            duplicate = False
            for k in kept:
                k_words = set(k['text'].lower().split())
                if not s_words or not k_words:
                    continue
                intersection = len(s_words & k_words)
                union = len(s_words | k_words)
                if union > 0 and intersection / union > threshold:
                    duplicate = True
                    break
            if not duplicate:
                kept.append(s)
        return kept

    def _build_summary(self, sentences, query, query_type, subject):
        """Build a clean, coherent summary paragraph."""
        parts = []
        for s in sentences:
            text = self._clean_text(s['text'].strip())
            if not text or len(text.split()) < 4:
                continue
            text = re.sub(r'^(And|But|Also|However|Moreover|Furthermore)\s+', '', text)
            if text and text[-1] not in '.!?':
                text += '.'
            if text:
                text = text[0].upper() + text[1:]
            parts.append(text)

        if not parts:
            return "I found results but couldn't extract a clear summary. Check the sources below."

        return ' '.join(parts)

    def get_sources(self, results, max_sources=6):
        """Format results as citation sources."""
        sources = []
        seen = set()
        for r in results[:max_sources]:
            url = r.get('href', '')
            if url and url not in seen:
                seen.add(url)
                sources.append({
                    'title': r.get('title', 'Source'),
                    'url': url,
                    'snippet': (r.get('body', '') or '')[:160],
                })
        return sources
