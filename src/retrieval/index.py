"""BM25 retrieval over insurance contract clauses."""

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import bm25s

from src.config import POLICY_CONTRACT_PATH


@dataclass(frozen=True)
class Clause:
    """An independently retrievable contract clause."""

    clause_id: str
    title: str
    text: str
    source_ref: str


@dataclass(frozen=True)
class SearchResult:
    """A ranked contract retrieval result."""

    clause: Clause
    score: float


def tokenize(text: str) -> list[str]:
    """Normalize and tokenize contract text."""

    normalized = (
        unicodedata.normalize("NFKD", text)
        .encode("ascii", "ignore")
        .decode("ascii")
        .lower()
    )

    return re.findall(r"[a-z0-9]+", normalized)


class ContractIndex:
    """In-memory lexical index of insurance clauses."""

    HEADING_PATTERN = re.compile(
        r"^##\s+Clause\s+(C-\d+)\s*-\s*(.+)$",
        re.MULTILINE,
    )

    def __init__(
        self,
        path: Path = POLICY_CONTRACT_PATH,
    ) -> None:
        self.path = path
        self.clauses = self.load_clauses(path)

        self.by_id = {clause.clause_id: clause for clause in self.clauses}

        corpus = [tokenize(f"{clause.title} {clause.text}") for clause in self.clauses]

        self.index = bm25s.BM25(
            k1=1.5,
            b=0.75,
            method="lucene",
        )

        self.index.index(
            corpus,
            show_progress=False,
        )

    @classmethod
    def load_clauses(cls, path: Path) -> list[Clause]:
        """Parse Markdown headings into contract chunks."""

        text = path.read_text(encoding="utf-8")

        headings = list(cls.HEADING_PATTERN.finditer(text))

        if not headings:
            raise ValueError("No contract clauses found")

        clauses: list[Clause] = []
        seen: set[str] = set()

        for index, heading in enumerate(headings):
            clause_id = heading.group(1)
            title = heading.group(2).strip()

            end = (
                headings[index + 1].start() if index + 1 < len(headings) else len(text)
            )

            body = text[heading.end() : end].strip()

            if not body:
                raise ValueError(f"Empty clause: {clause_id}")

            if clause_id in seen:
                raise ValueError(f"Duplicate clause: {clause_id}")

            seen.add(clause_id)

            clauses.append(
                Clause(
                    clause_id=clause_id,
                    title=title,
                    text=body,
                    source_ref=f"{path.name}#{clause_id}",
                )
            )

        return clauses

    def get(self, clause_id: str) -> Clause:
        """Retrieve an exact clause identifier."""

        if clause_id not in self.by_id:
            raise KeyError(f"Unknown clause: {clause_id}")

        return self.by_id[clause_id]

    def search(
        self,
        query: str,
        k: int = 3,
    ) -> list[SearchResult]:
        """Retrieve relevant clauses using BM25."""

        tokens = tokenize(query)

        if not tokens or k <= 0:
            return []

        k = min(k, len(self.clauses))

        results, scores = self.index.retrieve(
            [tokens],
            k=k,
            show_progress=False,
        )

        matches = []

        for index, score in zip(
            results[0],
            scores[0],
        ):
            if float(score) <= 0:
                continue

            matches.append(
                SearchResult(
                    clause=self.clauses[int(index)],
                    score=float(score),
                )
            )

        return matches
