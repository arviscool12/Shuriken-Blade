import re

MATH_KEYWORDS = [
    'solve', 'calculate', 'compute', 'evaluate', 'simplify',
    'factor', 'expand', 'derivative', 'integral', 'integrate',
    'differentiate', 'limit', 'y-intercept', 'y intercept',
    'x-intercept', 'x intercept',
    'slope', 'equation', 'quadratic', 'polynomial', 'linear',
    'find x', 'find y', 'solve for', 'what is x', 'what is y',
    'sqrt', 'square root', 'cube root', 'log', 'ln',
    'sin', 'cos', 'tan', 'factorial', 'matrix',
    'gcf', 'gcd', 'lcm', 'prime factor',
    'domain', 'range', 'inequality',
    'partial fraction', 'system of equations',
    'summation', 'series', 'binomial',
]

MATH_PATTERNS = [
    r'\d+\s*[\+\-\*\/\^]\s*\d+',       # 2 + 3
    r'[xyz]\s*[\+\-\*\/\^=]',           # x + 5
    r'[\+\-\*\/\^=]\s*[xyz]',           # + y
    r'\d+[xyz]',                         # 2x, 3y
    r'[xyz]\*\*?\d+',                    # x^2, x**2
    r'[xyz]\^\d+',                       # x^2
    r'\(\s*[\d\w\+\-\*\/\^]+\s*\)',     # (2+3)
    r'=\s*\d+',                          # = 5
    r'\d+\s*=',                          # 5 =
    r'f\s*\(\s*[xyz]\s*\)',             # f(x)
]

GREETING_PATTERNS = [
    r'^(hi|hello|hey|howdy|sup|yo|good\s+morning|good\s+afternoon|good\s+evening|greetings|hola)[\s!?.]*$',
    r'^(whats?\s+up|what\'?s\s+up|wassup|wazzup|wsg)[\s!?.]*$',
    r'^(hey|hi|hello|yo)\s+(there|whats?\s+up|what\'?s\s+up|how\s+are\s+you|how\'?s\s+it\s+going|how\s+r\s+u|sup)[\s!?.]*$',
    r'^(hey|hi|hello|yo)\s+(bro|dude|fam|man|buddy)[\s!?.]*$',
]

IDENTITY_PATTERNS = [
    r'who\s+are\s+you',
    r'what\s+are\s+you',
    r'your\s+name',
    r'what\s+is\s+your\s+name',
    r'tell\s+me\s+about\s+yourself',
    r'what\s+can\s+you\s+do',
    r'what\s+do\s+you\s+do',
    r'are\s+you\s+an?\s+ai',
    r'are\s+you\s+a\s+bot',
]


def classify_query(text):
    """
    Classify a query as 'math', 'search', 'greeting', or 'identity'.
    Returns: tuple (type, confidence)
    """
    lower = text.lower().strip()

    # Check for greetings
    for pattern in GREETING_PATTERNS:
        if re.match(pattern, lower):
            return 'greeting', 1.0

    # Check for identity questions
    for pattern in IDENTITY_PATTERNS:
        if re.search(pattern, lower):
            return 'identity', 1.0

    # Check for math
    math_score = 0

    for keyword in MATH_KEYWORDS:
        if keyword in lower:
            math_score += 2

    for pattern in MATH_PATTERNS:
        if re.search(pattern, lower):
            math_score += 3

    # Equals sign is a strong math indicator
    if '=' in lower:
        math_score += 2

    # Heavy numbers
    numbers = re.findall(r'\d+', lower)
    if len(numbers) >= 2:
        math_score += 1

    # Pure arithmetic like "234 * 567"
    if re.match(r'^[\d\s\+\-\*\/\^\(\)\.]+$', lower.strip()):
        math_score += 5

    if math_score >= 3:
        return 'math', min(math_score / 10, 1.0)

    return 'search', 1.0
