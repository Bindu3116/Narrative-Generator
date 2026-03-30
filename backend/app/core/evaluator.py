import re
from typing import Dict, Any, List


class NarrativeEvaluator:
    def __init__(self) -> None:
        pass

    def _split_sentences(self, text: str) -> List[str]:
        sentences = re.split(r'(?<=[.!?])\s+', text.strip())
        return [s for s in sentences if s.strip()]

    def _split_words(self, text: str) -> List[str]:
        return re.findall(r"\b[\w'-]+\b", text)

    def _count_syllables(self, word: str) -> int:
        word = word.lower()
        vowels = "aeiouy"
        count = 0
        prev_vowel = False

        for ch in word:
            is_vowel = ch in vowels
            if is_vowel and not prev_vowel:
                count += 1
            prev_vowel = is_vowel

        if word.endswith("e") and count > 1:
            count -= 1

        return max(1, count)

    def readability_score(self, text: str) -> float:
        sentences = self._split_sentences(text)
        words = self._split_words(text)

        if not sentences or not words:
            return 0.0

        syllables = sum(self._count_syllables(word) for word in words)
        words_per_sentence = len(words) / max(1, len(sentences))
        syllables_per_word = syllables / max(1, len(words))

        score = 206.835 - (1.015 * words_per_sentence) - (84.6 * syllables_per_word)
        return round(score, 2)

    def coherence_score(self, text: str) -> float:
        sentences = self._split_sentences(text)
        if not sentences:
            return 0.0

        score = 1.0

        if len(sentences) < 2:
            score -= 0.2

        transitions = ["however", "therefore", "overall", "meanwhile", "in contrast", "similarly"]
        if not any(t in text.lower() for t in transitions):
            score -= 0.15

        lengths = [len(self._split_words(s)) for s in sentences]
        if lengths and (max(lengths) - min(lengths) > 25):
            score -= 0.1

        return round(max(0.0, min(1.0, score)), 2)

    def detect_risks(self, text: str) -> List[str]:
        warnings: List[str] = []
        lowered = text.lower()

        risky_terms = [
            "causes",
            "proves",
            "guarantees",
            "always",
            "never",
            "certainly",
            "definitely",
        ]

        found = [term for term in risky_terms if term in lowered]
        if found:
            warnings.append(
                "Potential overclaim language detected: " + ", ".join(found[:4])
            )

        return warnings

    def evaluate(self, text: str) -> Dict[str, Any]:
        sentences = self._split_sentences(text)
        words = self._split_words(text)

        return {
            "readability_score": self.readability_score(text),
            "coherence_score": self.coherence_score(text),
            "word_count": len(words),
            "sentence_count": len(sentences),
            "avg_sentence_length": round(len(words) / max(1, len(sentences)), 2),
            "risk_warnings": self.detect_risks(text),
        }