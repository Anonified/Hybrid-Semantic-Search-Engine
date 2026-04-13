"""query expander for synonyms and hypernyms to user queries to improve recall
"""
from __future__ import annotations

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.utils import get_logger

logger = get_logger(__name__)

_nltk_ready = False


def _ensure_nltk():
    global _nltk_ready
    if _nltk_ready:
        return
    try:
        import nltk
        corpora_resources   = ("wordnet", "omw-1.4")
        tokenizer_resources = ("punkt", "punkt_tab")
        for resource in corpora_resources:
            try:
                nltk.data.find(f"corpora/{resource}")
            except LookupError:
                nltk.download(resource, quiet=True)
        for resource in tokenizer_resources:
            try:
                nltk.data.find(f"tokenizers/{resource}")
            except LookupError:
                nltk.download(resource, quiet=True)
        _nltk_ready = True
    except Exception as exc:
        logger.warning(f"NLTK setup failed: {exc}")


def expand_query(query: str, max_synonyms_per_word: int = 3) -> str:
    """
    Return an expanded query string that includes synonyms and hypernyms
    from WordNet for meaningful content words.
    """
    _ensure_nltk()
    try:
        from nltk.corpus import wordnet
        from nltk.tokenize import word_tokenize

        tokens = word_tokenize(query.lower())
        extra_terms: list[str] = []

        for token in tokens:
            if len(token) < 3 or not token.isalpha():
                continue

            synsets = wordnet.synsets(token)
            collected: set[str] = set()

            for synset in synsets[:2]:           
                for lemma in synset.lemmas()[:max_synonyms_per_word]:
                    word = lemma.name().replace("_", " ")
                    if word.lower() != token:
                        collected.add(word)
                for hyper in synset.hypernyms()[:1]:
                    for lemma in hyper.lemmas()[:1]:
                        collected.add(lemma.name().replace("_", " "))

                if len(collected) >= max_synonyms_per_word * 2:
                    break

            extra_terms.extend(list(collected)[:max_synonyms_per_word])

        if extra_terms:
            expanded = query + " " + " ".join(extra_terms)
            logger.debug(f"Expanded '{query}' → '{expanded}'")
            return expanded
        return query

    except Exception as exc:
        logger.warning(f"Query expansion failed: {exc}")
        return query
