import re
import logging
import requests
from ddgs import DDGS

logger = logging.getLogger(__name__)

WIKI_API = "https://en.wikipedia.org/w/api.php"
WIKI_HEADERS = {"User-Agent": "ShurikenBladeBeta/1.0 (search engine)"}


def _fix_ddg_concat(text, query=""):
    """Fix word concatenation from DuckDuckGo bold-tag stripping.
    
    DuckDuckGo wraps query terms in <b> tags. When stripped,
    'Elon <b>Musk</b>was born' becomes 'Elon Muskwas born'.
    This function re-inserts the missing spaces.
    """
    if not query or not text:
        return text

    stops = {'the', 'and', 'for', 'are', 'was', 'were', 'who', 'what',
             'how', 'why', 'is', 'it', 'in', 'on', 'at', 'to', 'of', 'a', 'an'}
    terms = [w for w in re.findall(r'\b\w+\b', query) if len(w) >= 3 and w.lower() not in stops]

    for term in terms:
        esc = re.escape(term)
        if len(term) >= 4:
            # Aggressive: split even inside compound tokens
            text = re.sub(rf'(?<=[a-z]){esc}', rf' {term}', text, flags=re.I)
            text = re.sub(rf'{esc}(?=[a-z])', rf'{term} ', text, flags=re.I)
        else:
            # Conservative: use word boundaries for short terms
            text = re.sub(rf'\b{esc}([a-z])', rf'{term} \1', text, flags=re.I)
            text = re.sub(rf'([a-z]){esc}\b', rf'\1 {term}', text, flags=re.I)

    return text


def _clean(text, query=""):
    """Conservative text cleaning with optional query-aware concat fix."""
    if not text:
        return ""
    text = re.sub(r'<[^>]+>', ' ', text)
    text = re.sub(r'\[\w{1,3}\]', '', text)
    text = re.sub(r'/[^/]{2,20}/\s*[A-Z]+-[a-z]+;?\s*', '', text)
    text = re.sub(r'\d+\s*(?:days?|hours?|weeks?|months?|years?)\s*ago\s*[\u00b7\-\u2013\u2014]\s*', '', text)
    text = re.sub(r'\u00b7', '. ', text)
    text = re.sub(r'([a-z])([A-Z])', r'\1 \2', text)
    text = re.sub(r'([.!?,;:])([A-Za-z])', r'\1 \2', text)
    text = re.sub(r'(\w)\(', r'\1 (', text)

    # Fix common function-word concatenation from DDG tag stripping
    # These pairs are safe: they never appear inside real English words
    _STUCK_PAIRS = [
        ('wasthe', 'was the'), ('isthe', 'is the'), ('ofthe', 'of the'),
        ('inthe', 'in the'), ('onthe', 'on the'), ('atthe', 'at the'),
        ('tothe', 'to the'), ('andthe', 'and the'), ('forthe', 'for the'),
        ('bythe', 'by the'), ('asthe', 'as the'), ('alsothe', 'also the'),
        ('alreadythe', 'already the'), ('beingthe', 'being the'),
        ('becamethe', 'became the'), ('ofbeing', 'of being'),
        ('alsoknown', 'also known'), ('wasalso', 'was also'),
        ('isalso', 'is also'), ('wasone', 'was one'), ('isone', 'is one'),
        ('thatthe', 'that the'), ('whenthe', 'when the'),
        ('fromthe', 'from the'), ('withthe', 'with the'),
        ('afterthe', 'after the'), ('beforethe', 'before the'),
    ]
    for stuck, fix in _STUCK_PAIRS:
        text = re.sub(stuck, fix, text, flags=re.I)

    text = re.sub(r'\s+', ' ', text).strip()
    if query:
        text = _fix_ddg_concat(text, query)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def _sentence_quality(s):
    """Rate how clean a sentence is. 0-1 scale."""
    if not s or len(s.split()) < 4:
        return 0
    score = 1.0

    # Penalize long tokens (likely concatenation artifacts)
    for token in s.split():
        tlen = len(token)
        if tlen > 20:
            score -= 0.5
        elif tlen > 15 and '-' not in token:
            score -= 0.3

    # Penalize trailing ellipsis
    if s.rstrip().endswith('...') or s.rstrip().endswith('\u2026'):
        score -= 0.5

    # Penalize questions (usually not good summary material)
    if s.strip().endswith('?'):
        score -= 0.4

    # Penalize date-prefixed snippets ("March 16, 2022 - ...")
    if re.match(r'^(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*\s+\d', s):
        score -= 0.5

    # Penalize navigation/spam noise
    noise = ['sign up', 'subscribe', 'cookie', 'privacy', 'log in', 'advertisement',
             'click here', 'read more', 'learn more', 'buy now', 'about results for',
             'explore more', 'documentation and marketing', 'from the available',
             'terms of service', 'accept cookies', 'our website']
    sl = s.lower()
    for n in noise:
        if n in sl:
            return 0

    return max(0, score)


def _split_sentences(text, query=""):
    text = _clean(text, query)
    text = re.sub(r'\b(Mr|Mrs|Ms|Dr|Prof|Jr|Sr|vs|etc|inc|ltd|co|St)\.',
                  r'\1##ABR##', text, flags=re.I)
    parts = re.split(r'(?<=[.!?])\s+', text)
    return [p.replace('##ABR##', '.').strip()
            for p in parts
            if p.replace('##ABR##', '.').strip() and len(p.split()) >= 4]


def _important_words(query):
    stops = {'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been',
             'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
             'could', 'should', 'to', 'of', 'in', 'for', 'on', 'with',
             'at', 'by', 'from', 'up', 'about', 'what', 'who', 'how',
             'when', 'where', 'why', 'which', 'that', 'this', 'it', 'its',
             'i', 'me', 'my', 'we', 'you', 'he', 'she', 'they', 'them',
             'their', 'and', 'or', 'but', 'not', 'no', 'if', 'so',
             'tell', 'find', 'show', 'define', 'explain', 'describe'}
    return [w for w in re.findall(r'\b\w+\b', query.lower())
            if w not in stops and len(w) > 1]


def _jaccard(a, b):
    sa, sb = set(a.lower().split()), set(b.lower().split())
    if not sa or not sb:
        return 0
    return len(sa & sb) / len(sa | sb)


def _wiki_search_title(query):
    """Search Wikipedia for the best matching article title."""
    try:
        resp = requests.get(WIKI_API, params={
            'action': 'query', 'list': 'search', 'srsearch': query,
            'srlimit': 3, 'format': 'json',
        }, headers=WIKI_HEADERS, timeout=4)
        if resp.status_code == 200:
            results = resp.json().get('query', {}).get('search', [])
            if results:
                return results[0].get('title', '')
    except Exception:
        pass
    return None


def _wiki_extract(title):
    """Get clean plaintext extract from Wikipedia."""
    try:
        resp = requests.get(WIKI_API, params={
            'action': 'query', 'titles': title, 'prop': 'extracts',
            'exintro': 1, 'explaintext': 1, 'format': 'json',
        }, headers=WIKI_HEADERS, timeout=4)
        if resp.status_code == 200:
            pages = resp.json().get('query', {}).get('pages', {})
            for pid, page in pages.items():
                extract = page.get('extract', '')
                if extract and len(extract) > 30:
                    return extract
    except Exception:
        pass
    return None


class SearchEngine:
    """DuckDuckGo search + Wikipedia extracts for smart summarization."""

    def search(self, query, max_results=10):
        try:
            return list(DDGS().text(query, max_results=max_results))
        except Exception as e:
            logger.error(f"Search error: {e}")
            return []

    def summarize(self, query, results):
        if not results:
            return "I couldn't find relevant information for your query."

        subject = self._extract_subject(query)
        keywords = _important_words(query)

        # STRATEGY 1: Try Wikipedia for clean, authoritative text
        wiki_text, wiki_title = self._get_wiki_answer(subject, query)

        # If wiki text is short, try using the top DDG result title as a wiki search
        if (not wiki_text or len(_split_sentences(wiki_text)) < 3) and results:
            alt_title = results[0].get('title', '').split(' - ')[0].split(' | ')[0].strip()
            if alt_title and alt_title != wiki_title:
                alt_text, _ = self._get_wiki_answer(alt_title, alt_title)
                if alt_text and len(_split_sentences(alt_text)) > len(_split_sentences(wiki_text or '')):
                    wiki_text = alt_text
                    wiki_title = alt_title

        # Build augmented query for concat fixing (include wiki title entity)
        aug_query = query
        if wiki_title:
            aug_query = f"{query} {wiki_title}"

        # STRATEGY 2: Extract best DDG sentences as supplement
        ddg_sentences = self._best_ddg_sentences(results, keywords, subject, aug_query)

        # BUILD: Combine wiki + DDG into coherent answer
        return self._build_answer(wiki_text, ddg_sentences, subject)

    def _extract_subject(self, query):
        cleaned = re.sub(
            r'^(who|what|when|where|how|why|is|are|was|were|do|does|did|can|'
            r'tell me about|define|explain|describe|the meaning of)\s+',
            '', query.lower(),
        ).strip()
        return re.sub(r'[?.]$', '', cleaned).strip()

    def _get_wiki_answer(self, subject, full_query):
        """Try Wikipedia for a clean answer. Returns (text, title)."""
        title = _wiki_search_title(subject)
        if not title:
            title = _wiki_search_title(full_query)
        if not title:
            return None, None

        extract = _wiki_extract(title)
        if not extract:
            return None, title

        extract = _wiki_extract(title)
        if not extract:
            return None

        # Clean up pronunciation guides and phonetic notations
        extract = re.sub(r'\([^)]*pronunciation[^)]*\)', '', extract, flags=re.I)
        extract = re.sub(r'\(.*?/[^)]+/.*?\)', '', extract)
        extract = re.sub(r'\(\s*[A-Z]+-[a-z]+;[^)]*\)', '', extract)
        extract = re.sub(r'\([^)]*[A-Z]{2,}-[^)]+\)', '', extract)  # (FOH-tə-SINTH...)
        extract = re.sub(r'\(\s*\)', '', extract)
        extract = re.sub(r'\s+', ' ', extract).strip()

        sentences = _split_sentences(extract)
        good = [s for s in sentences if _sentence_quality(s) > 0.5]
        if good:
            return ' '.join(good[:4]), title
        return None, title

    def _best_ddg_sentences(self, results, keywords, subject, query=""):
        """Extract the cleanest, most relevant sentences from DDG results."""
        candidates = []
        for idx, r in enumerate(results):
            body = r.get('body', '')
            for sent in _split_sentences(body, query):
                quality = _sentence_quality(sent)
                if quality < 0.5:
                    continue

                sl = sent.lower()
                relevance = sum(1.0 for kw in keywords if kw in sl)
                for sw in subject.lower().split():
                    if len(sw) > 2 and sw in sl:
                        relevance += 1.5

                authority = max(0, (10 - idx)) * 0.15

                candidates.append({
                    'text': sent,
                    'source': idx,
                    'score': relevance + authority + quality,
                    'quality': quality,
                })

        candidates.sort(key=lambda x: x['score'], reverse=True)

        # Deduplicate
        kept = []
        for c in candidates:
            if len(kept) >= 5:
                break
            is_dup = False
            for k in kept:
                if _jaccard(c['text'], k['text']) > 0.3:
                    is_dup = True
                    break
                if ' '.join(c['text'].lower().split()[:5]) == ' '.join(k['text'].lower().split()[:5]):
                    is_dup = True
                    break
            if not is_dup:
                kept.append(c)

        return kept

    def _build_answer(self, wiki_text, ddg_sentences, subject):
        """Combine sources into a coherent answer."""
        parts = []

        # Wiki text is our foundation (clean, authoritative)
        if wiki_text:
            wiki_sents = _split_sentences(wiki_text)
            for ws in wiki_sents[:4]:
                if _sentence_quality(ws) > 0.5:
                    parts.append(ws)

        # Only supplement with DDG if wiki didn't give us enough
        if len(parts) < 3:
            ddg_added = 0
            for ds in ddg_sentences:
                if ddg_added >= 2 or len(parts) >= 5:
                    break
                if ds['quality'] < 0.7:
                    continue
                is_dup = False
                for existing in parts:
                    if _jaccard(ds['text'], existing) > 0.25:
                        is_dup = True
                        break
                if not is_dup:
                    parts.append(ds['text'])
                    ddg_added += 1

        if not parts:
            # Fallback: just use the best DDG sentences with relaxed quality
            for ds in ddg_sentences[:3]:
                if ds['quality'] > 0.5:
                    parts.append(ds['text'])
            if not parts:
                return "I found results but couldn't build a clear summary. Check the sources below."

        # Polish
        final = []
        for p in parts:
            p = p.strip()
            if not p:
                continue
            if p[-1] not in '.!?':
                p += '.'
            p = p[0].upper() + p[1:]
            final.append(p)

        return ' '.join(final)

    def get_sources(self, results, query="", max_sources=6):
        seen = set()
        sources = []
        for r in results[:max_sources]:
            url = r.get('href', '')
            if url and url not in seen:
                seen.add(url)
                sources.append({
                    'title': _clean(r.get('title', 'Source'), query),
                    'url': url,
                    'snippet': _clean(r.get('body', '') or '', query)[:140],
                })
        return sources
