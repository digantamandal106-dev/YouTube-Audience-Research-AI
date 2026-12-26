"""Modular comment analysis engine for YouTube Audience Research.

Baseline MVP uses deterministic keyword and pattern matching (`KeywordBaselineAnalyzer`).
This is NOT equivalent to LLM-based semantic analysis. The `CommentAnalyzer` base
class is intentionally designed so a `GeminiAnalyzer` can be added later without
rewriting FastAPI routes or the React frontend.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from collections import Counter, defaultdict
from typing import Any

from backend.schemas import (
    AnalysisOption,
    ContentGapItem,
    FaqItem,
    FeatureRequestItem,
    ProblemCluster,
    RepresentativeComment,
    SentimentBreakdown,
    SentimentHighlights,
    VideoIdeaItem,
)

URL_PATTERN = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
WHITESPACE_PATTERN = re.compile(r"\s+")
ALPHA_WORD_PATTERN = re.compile(r"[A-Za-z]{2,}")

PROBLEM_CATEGORIES: dict[str, list[str]] = {
    "Errors, Bugs & Failures": [
        "error", "bug", "crash", "crashes", "failed", "failing", "fail", "broken",
        "doesn't work", "doesnt work", "not working", "didn't work", "didnt work",
        "issue", "exception", "traceback", "404", "403", "500",
    ],
    "Setup, Install & Environment": [
        "install", "setup", "set up", "config", "configure", "env", ".env",
        "dependency", "dependencies", "version", "python", "node", "npm", "pip",
        "path", "permission", "windows", "mac", "linux",
    ],
    "Clarity, Pacing & Confusion": [
        "confused", "confusing", "lost", "too fast", "unclear", "hard to follow",
        "didn't understand", "didnt understand", "skip", "skipped", "explain",
        "what do you mean", "stuck", "struggling",
    ],
    "Audio, Video & Presentation": [
        "audio", "sound", "volume", "mic", "blurry", "zoom", "font", "too small",
        "can't see", "cant see", "music", "loud", "quiet", "captions", "subtitles",
    ],
    "Missing Steps & Prerequisites": [
        "missing", "forgot", "left out", "prerequisite", "before this", "outdated",
        "deprecated", "old version", "doesn't match", "not shown",
    ],
}

POSITIVE_WORDS = {
    "love", "loved", "great", "awesome", "amazing", "helpful", "helped", "thanks",
    "thank", "clear", "best", "excellent", "fantastic", "worked", "works", "clean",
    "easy", "informative", "subscribed", "brilliant", "solid", "nice", "perfect",
    "appreciate", "well", "good", "useful", "saved",
}

NEGATIVE_WORDS = {
    "bad", "worst", "terrible", "awful", "hate", "broken", "useless", "confusing",
    "confused", "wrong", "error", "bug", "slow", "waste", "clickbait", "hard",
    "annoying", "disappointed", "outdated", "fail", "failed", "stuck", "issue",
    "problem", "missing", "unclear", "garbage", "boring",
}

QUESTION_STARTERS = (
    "how ", "what ", "why ", "when ", "where ", "who ", "which ",
    "can i", "can you", "could you", "could i", "is there", "is it",
    "does ", "do i", "will ", "should i", "would ",
)

FEATURE_REQUEST_PHRASES = [
    ("Add Timestamps / Chapters", ["timestamp", "timestamps", "chapters"]),
    ("Provide Source Code / GitHub Link", ["github", "source code", "repo", "repository", "download link"]),
    ("Add Subtitles / Captions / Translation", ["subtitle", "subtitles", "captions", "translate"]),
    ("Feature / Tool Improvement Request", ["add support", "feature request", "would be great if", "should add", "please add", "wish it had"]),
]

CONTENT_GAP_PHRASES = [
    ("Part 2 / Deep Dive Follow-up", ["part 2", "follow up", "follow-up", "deep dive", "more advanced", "advanced"]),
    ("Step-by-Step Beginner Walkthrough", ["beginner", "from scratch", "step by step", "step-by-step", "basics"]),
    ("Troubleshooting & Edge Cases", ["troubleshoot", "fix", "common errors", "debugging", "edge case"]),
    ("Real-World Project / Production Example", ["real world", "real-world", "production", "full project", "deploy"]),
    ("Requested Specific Tutorial", ["please make", "next video", "cover ", "tutorial on", "wish you showed", "video about"]),
]


def _to_rep_comment(raw: dict[str, Any]) -> RepresentativeComment:
    return RepresentativeComment(
        author=str(raw.get("author") or "Anonymous"),
        comment_text=str(raw.get("comment_text") or "").strip(),
        likes=int(raw.get("likes") or 0),
        published_at=raw.get("published_at"),
    )


def _clean_text(text: str) -> str:
    no_urls = URL_PATTERN.sub("", text or "")
    return WHITESPACE_PATTERN.sub(" ", no_urls).strip()


def _is_meaningful(text: str) -> bool:
    cleaned = _clean_text(text)
    if len(cleaned) < 12:
        return False
    words = ALPHA_WORD_PATTERN.findall(cleaned)
    return len(words) >= 3


class CommentAnalyzer(ABC):
    """Abstract interface for audience research analyzers (Local MVP or Gemini LLM)."""

    method_id: str = "keyword_baseline"
    disclaimer: str = ""

    @abstractmethod
    def analyze(
        self,
        video_title: str,
        comments: list[dict[str, Any]],
        options: list[AnalysisOption],
    ) -> dict[str, Any]:
        """Analyze collected comments and return structured audience insights."""


class KeywordBaselineAnalyzer(CommentAnalyzer):
    """Free local keyword-and-pattern analyzer for MVP audience research.

    Note: Keyword/pattern matching is a deterministic baseline and is NOT equivalent
    to LLM-based semantic understanding.
    """

    method_id = "keyword_baseline"
    disclaimer = (
        "Baseline Keyword Analysis: Insights are generated using local rule-based keyword "
        "matching and heuristics, not LLM semantic reasoning."
    )

    def analyze(
        self,
        video_title: str,
        comments: list[dict[str, Any]],
        options: list[AnalysisOption],
    ) -> dict[str, Any]:
        seen_texts: set[str] = set()
        meaningful: list[dict[str, Any]] = []

        for item in comments:
            raw_text = str(item.get("comment_text") or "")
            cleaned = _clean_text(raw_text)
            normalized = cleaned.lower()
            if not _is_meaningful(cleaned) or normalized in seen_texts:
                continue
            seen_texts.add(normalized)
            meaningful.append({**item, "comment_text": cleaned, "_lower": normalized})

        selected = set(options)
        problems = self._extract_problems(meaningful) if "audience_problems" in selected else None
        faqs = self._extract_faqs(meaningful) if "faqs" in selected else None
        feature_requests = self._extract_feature_requests(meaningful) if "feature_requests" in selected else None
        sentiment = self._analyze_sentiment(meaningful) if "audience_sentiment" in selected else None
        gaps = self._extract_content_gaps(meaningful) if "content_gaps" in selected else None

        if "video_ideas" in selected:
            # Generate ideas grounded in problems, FAQs, and gaps even if those sections weren't toggled on.
            ref_problems = problems if problems is not None else self._extract_problems(meaningful)
            ref_faqs = faqs if faqs is not None else self._extract_faqs(meaningful)
            ref_gaps = gaps if gaps is not None else self._extract_content_gaps(meaningful)
            ideas = self._generate_video_ideas(video_title, ref_problems, ref_faqs, ref_gaps)
        else:
            ideas = None

        return {
            "analysis_method": self.method_id,
            "analysis_disclaimer": self.disclaimer,
            "comments_collected": len(comments),
            "meaningful_comments_analysed": len(meaningful),
            "audience_problems": problems,
            "faqs": faqs,
            "feature_requests": feature_requests,
            "audience_sentiment": sentiment,
            "content_gaps": gaps,
            "video_ideas": ideas,
        }

    def _extract_problems(self, comments: list[dict[str, Any]]) -> list[ProblemCluster]:
        total = max(len(comments), 1)
        clusters: list[ProblemCluster] = []

        for label, keywords in PROBLEM_CATEGORIES.items():
            matched: list[dict[str, Any]] = []
            hit_keywords: Counter[str] = Counter()

            for c in comments:
                text = c["_lower"]
                hits = [kw for kw in keywords if kw in text]
                if hits:
                    matched.append(c)
                    hit_keywords.update(hits)

            if matched:
                sorted_matches = sorted(matched, key=lambda x: int(x.get("likes") or 0), reverse=True)
                clusters.append(
                    ProblemCluster(
                        label=label,
                        count=len(matched),
                        percentage=round((len(matched) / total) * 100, 1),
                        keywords=[kw for kw, _ in hit_keywords.most_common(5)],
                        representative_comments=[_to_rep_comment(c) for c in sorted_matches[:3]],
                    )
                )

        clusters.sort(key=lambda item: item.count, reverse=True)
        return clusters

    def _extract_faqs(self, comments: list[dict[str, Any]]) -> list[FaqItem]:
        question_buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)

        for c in comments:
            text = c["comment_text"]
            lower = c["_lower"]
            is_question = "?" in text or lower.startswith(QUESTION_STARTERS)
            if not is_question:
                continue

            # Extract the primary question sentence.
            sentences = re.split(r"(?<=[?!.])\s+", text)
            q_sentence = next((s.strip() for s in sentences if "?" in s), sentences[0].strip())
            if len(q_sentence) < 10:
                continue

            # Group by first 4 meaningful words to cluster near-identical questions.
            words = ALPHA_WORD_PATTERN.findall(q_sentence.lower())
            key = " ".join(words[:4]) if len(words) >= 3 else q_sentence.lower()[:40]
            question_buckets[key].append({**c, "_q": q_sentence})

        faq_items: list[FaqItem] = []
        for bucket in question_buckets.values():
            sorted_bucket = sorted(bucket, key=lambda x: int(x.get("likes") or 0), reverse=True)
            faq_items.append(
                FaqItem(
                    question=sorted_bucket[0]["_q"],
                    frequency=len(bucket),
                    representative_comments=[_to_rep_comment(c) for c in sorted_bucket[:2]],
                )
            )

        faq_items.sort(key=lambda item: (item.frequency, item.representative_comments[0].likes), reverse=True)
        return faq_items[:10]

    def _analyze_sentiment(self, comments: list[dict[str, Any]]) -> SentimentBreakdown:
        pos_list: list[dict[str, Any]] = []
        neu_list: list[dict[str, Any]] = []
        neg_list: list[dict[str, Any]] = []

        for c in comments:
            words = set(ALPHA_WORD_PATTERN.findall(c["_lower"]))
            pos_hits = len(words & POSITIVE_WORDS)
            neg_hits = len(words & NEGATIVE_WORDS)
            if pos_hits > neg_hits:
                pos_list.append(c)
            elif neg_hits > pos_hits:
                neg_list.append(c)
            else:
                neu_list.append(c)

        total = max(len(comments), 1)
        pos_pct = round((len(pos_list) / total) * 100, 1)
        neu_pct = round((len(neu_list) / total) * 100, 1)
        neg_pct = round((len(neg_list) / total) * 100, 1)

        if pos_pct >= 55:
            overall = "Mostly Positive"
        elif neg_pct >= 40:
            overall = "Mostly Negative"
        elif pos_pct > neg_pct and neg_pct >= 15:
            overall = "Mixed (Leaning Positive)"
        else:
            overall = "Balanced / Neutral"

        sort_likes = lambda items: [_to_rep_comment(c) for c in sorted(items, key=lambda x: int(x.get("likes") or 0), reverse=True)[:2]]

        return SentimentBreakdown(
            positive_count=len(pos_list),
            neutral_count=len(neu_list),
            negative_count=len(neg_list),
            positive_pct=pos_pct,
            neutral_pct=neu_pct,
            negative_pct=neg_pct,
            overall_label=overall,
            highlights=SentimentHighlights(
                positive=sort_likes(pos_list),
                neutral=sort_likes(neu_list),
                negative=sort_likes(neg_list),
            ),
        )

    def _extract_feature_requests(self, comments: list[dict[str, Any]]) -> list[FeatureRequestItem]:
        requests_found: list[FeatureRequestItem] = []
        for label, phrases in FEATURE_REQUEST_PHRASES:
            matched = [c for c in comments if any(phrase in c["_lower"] for phrase in phrases)]
            if matched:
                sorted_matches = sorted(matched, key=lambda x: int(x.get("likes") or 0), reverse=True)
                requests_found.append(
                    FeatureRequestItem(
                        request=label,
                        count=len(matched),
                        representative_comments=[_to_rep_comment(c) for c in sorted_matches[:2]],
                    )
                )
        requests_found.sort(key=lambda item: item.count, reverse=True)
        return requests_found

    def _extract_content_gaps(self, comments: list[dict[str, Any]]) -> list[ContentGapItem]:
        gaps: list[ContentGapItem] = []
        for topic, phrases in CONTENT_GAP_PHRASES:
            matched = [c for c in comments if any(phrase in c["_lower"] for phrase in phrases)]
            if matched:
                sorted_matches = sorted(matched, key=lambda x: int(x.get("likes") or 0), reverse=True)
                gaps.append(
                    ContentGapItem(
                        topic=topic,
                        signal_count=len(matched),
                        description=f"{len(matched)} comment(s) asked for deeper coverage or follow-up content around {topic.lower()}.",
                        representative_comments=[_to_rep_comment(c) for c in sorted_matches[:2]],
                    )
                )

        gaps.sort(key=lambda item: item.signal_count, reverse=True)
        return gaps

    def _generate_video_ideas(
        self,
        video_title: str,
        problems: list[ProblemCluster],
        faqs: list[FaqItem],
        gaps: list[ContentGapItem],
    ) -> list[VideoIdeaItem]:
        ideas: list[VideoIdeaItem] = []
        short_title = video_title[:55].rstrip()

        if problems:
            top_problem = problems[0]
            ideas.append(
                VideoIdeaItem(
                    title=f"Fixing {top_problem.label} in {short_title}",
                    angle="Targeted troubleshooting guide addressing the #1 friction point in the comments.",
                    target_audience_need=f"{top_problem.count} viewers reported issues related to {top_problem.label.lower()}.",
                    supporting_comments=top_problem.representative_comments[:2],
                )
            )

        if faqs:
            top_faq = faqs[0]
            ideas.append(
                VideoIdeaItem(
                    title=f"Q&A: {top_faq.question[:70]}",
                    angle="Dedicated FAQ walkthrough answering the most repeated viewer questions.",
                    target_audience_need="Resolves recurring questions directly from the comment section.",
                    supporting_comments=top_faq.representative_comments[:2],
                )
            )

        if gaps:
            top_gap = gaps[0]
            ideas.append(
                VideoIdeaItem(
                    title=f"{short_title} — {top_gap.topic}",
                    angle="Follow-up episode built directly from audience requests for missing coverage.",
                    target_audience_need=top_gap.description,
                    supporting_comments=top_gap.representative_comments[:2],
                )
            )

        if not ideas:
            ideas.append(
                VideoIdeaItem(
                    title=f"{short_title}: Viewer Follow-Up & Key Takeaways",
                    angle="Summary & next steps video based on general audience feedback.",
                    target_audience_need="Keeps momentum with viewers who engaged in the comments.",
                    supporting_comments=[],
                )
            )

        return ideas[:5]
