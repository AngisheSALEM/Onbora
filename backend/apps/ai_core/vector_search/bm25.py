"""Exact lexical baseline. Scores are relevance indices, never confidence."""
from collections import Counter
import math
import re
import unicodedata


def tokens(text):
    value = ''.join(c for c in unicodedata.normalize('NFKD', text.casefold()) if not unicodedata.combining(c))
    return re.findall(r'\w+', value, re.UNICODE)


def rank(query, chunks):
    terms = set(tokens(query))
    counts = [Counter(tokens(chunk['text'])) for chunk in chunks]
    average = sum(sum(row.values()) for row in counts) / max(1, len(counts)) or 1
    frequency = {term: sum(term in row for row in counts) for term in terms}
    ranked = []
    for chunk, counts_row in zip(chunks, counts):
        score = 0.0
        for term in terms:
            tf = counts_row[term]
            df = frequency[term]
            idf = math.log(1 + (len(counts)-df+0.5)/(df+0.5))
            score += idf * tf * 2.2 / (tf + 1.2*(0.25+0.75*sum(counts_row.values())/average))
        if score > 0:
            ranked.append({**chunk, 'score': score})
    return sorted(ranked, key=lambda item: (-item['score'], item['id']))
