"""Small offline lexical analysis. Describes text; never judges correctness."""
import re
import unicodedata

STOP_WORDS = set('a an the i we you it is are be to of and or in on for with how what do does would'.split())


def analyze_answer(answer, question):
    def tokens(text):
        return re.findall(r'[^\W_]+(?:[+#]+)?', unicodedata.normalize('NFKC', text).casefold())
    words = tokens(answer)
    shared = sorted((set(words) & set(tokens(question))) - STOP_WORDS)
    return {'word_count':len(words), 'character_count':len(answer),
            'sentence_count':len([s for s in re.split(r'[.!?؟]+', answer) if s.strip()]),
            'shared_terms':shared[:12],
            'notice':'Lexical observations only. Shared words and length do not establish technical correctness.'}
