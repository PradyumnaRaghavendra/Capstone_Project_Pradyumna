"""Q&A system that follows citation chains across multiple papers."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.paper_loader import PaperLoader
from src.qa_agent_strict import StrictQAAgent
from src.reference_extractor import ReferenceExtractor
from src.page_extractor import PageExtractor
from src.citation_extractor import CitationExtractor
from src.verifier_improved import ImprovedCitationVerifier


class CitationChainQA:
    """Answer questions by following citation chains across papers."""

    def __init__(self, primary_paper_path: str, cited_papers_dir: str = "data/papers"):
        """
        Initialize with a primary paper and directory of potential cited papers.

        Args:
            primary_paper_path: Path to main research paper PDF
            cited_papers_dir: Directory containing potential cited papers
        """
        self.primary_paper_path = Path(primary_paper_path)
        self.cited_papers_dir = Path(cited_papers_dir)
        self.loader = PaperLoader()
        self.qa_agent = StrictQAAgent(claim_support_threshold=0.5)
        self.citation_extractor = CitationExtractor()
        self.verifier = ImprovedCitationVerifier()

        # Load primary paper
        self.primary_paper = self.loader.process_paper(str(self.primary_paper_path))
        self.primary_paper_name = self.primary_paper_path.stem

        # Extract references from primary paper
        self.ref_extractor = ReferenceExtractor()
        self.references = self._extract_references()

        # Cache for resolved papers
        self.resolved_papers = {}

    def _extract_references(self) -> list:
        """Extract references from the primary paper."""
        try:
            with open(self.primary_paper_path, "rb") as f:
                import fitz
                doc = fitz.open(stream=f.read(), file_type="pdf")
                text = ""
                for page_num in range(doc.page_count):
                    text += doc[page_num].get_text()
                doc.close()

            references = self.ref_extractor.extract_references(text)
            return references
        except Exception as e:
            print(f"⚠️ Could not extract references: {e}")
            return []

    def _resolve_reference(self, reference, search_online: bool = True) -> str:
        """Try to resolve a reference to a local PDF or search online."""
        # Try 1: Local papers directory
        for pdf in self.cited_papers_dir.glob("*.pdf"):
            pdf_name_lower = pdf.stem.lower()

            # Simple heuristic: match key words
            ref_title = reference.title.lower()
            ref_authors = reference.authors.lower()

            # Check title match
            title_words = [w for w in ref_title.split() if len(w) > 3]
            if any(word in pdf_name_lower for word in title_words[:3]):
                return str(pdf)

            # Check author match
            author_words = reference.authors.split()[:2]
            if any(word.lower() in pdf_name_lower for word in author_words):
                return str(pdf)

        # Try 2: Search online if enabled
        if search_online and reference.title:
            print(f"  🌐 Searching online for: {reference.title[:50]}...")
            result = self.ref_extractor.search_online(
                authors=reference.authors,
                title=reference.title,
                year=reference.year
            )

            if result and result.get("pdf_url"):
                return {
                    "pdf_url": result["pdf_url"],
                    "source": result.get("source", "online"),
                    "title": result.get("title", reference.title)
                }

        return None

    def _load_resolved_paper(self, pdf_path: str) -> dict:
        """Load a resolved paper (with caching)."""
        if pdf_path in self.resolved_papers:
            return self.resolved_papers[pdf_path]

        try:
            paper = self.loader.process_paper(pdf_path)
            self.resolved_papers[pdf_path] = paper
            return paper
        except Exception as e:
            print(f"⚠️ Could not load paper {pdf_path}: {e}")
            return None

    def answer_question(self, question: str, search_all_papers: bool = False) -> dict:
        """
        Answer a question by searching primary paper and cited papers.

        Args:
            question: The question to answer
            search_all_papers: If True, search all resolved papers. If False, only primary.

        Returns:
            dict with status, answer, sources, and citations
        """
        result = {
            "question": question,
            "status": "UNANSWERED",
            "answer": None,
            "sources": [],
            "citations": [],
        }

        # Try primary paper first
        primary_result = self.qa_agent.answer_question(
            question=question,
            passages=self.primary_paper["passages"],
            paper_title=self.primary_paper.get("title", self.primary_paper_name),
        )

        if primary_result.get("status") == "ANSWERED":
            result["status"] = "ANSWERED"
            result["answer"] = primary_result.get("answer")
            result["sources"].append(self.primary_paper_name)
            result["citations"] = primary_result.get("citations", [])
            return result

        # If not answered and search_all_papers, try cited papers
        if search_all_papers and self.references:
            print(f"ℹ️ Primary paper didn't answer. Searching {len(self.references)} references...")

            for ref in self.references[:5]:  # Limit to first 5 references
                pdf_path = self._resolve_reference(ref)
                if not pdf_path:
                    continue

                paper = self._load_resolved_paper(pdf_path)
                if not paper:
                    continue

                print(f"  Searching {Path(pdf_path).stem}...")

                cited_result = self.qa_agent.answer_question(
                    question=question,
                    passages=paper["passages"],
                    paper_title=paper.get("title", Path(pdf_path).stem),
                )

                if cited_result.get("status") == "ANSWERED":
                    result["status"] = "ANSWERED_FROM_CITATION"
                    result["answer"] = cited_result.get("answer")
                    result["sources"].append(Path(pdf_path).stem)
                    result["citations"] = cited_result.get("citations", [])
                    result["note"] = f"Found in cited paper: {Path(pdf_path).stem}"
                    return result

        return result

    def get_references_summary(self) -> dict:
        """Get a summary of resolved references."""
        resolved = []
        unresolved = []

        for ref in self.references:
            pdf_path = self._resolve_reference(ref)
            if pdf_path:
                resolved.append({
                    "title": ref.title,
                    "authors": ref.authors,
                    "year": ref.year,
                    "path": pdf_path,
                })
            else:
                unresolved.append({
                    "title": ref.title,
                    "authors": ref.authors,
                    "year": ref.year,
                })

        return {
            "total_references": len(self.references),
            "resolved": len(resolved),
            "unresolved": len(unresolved),
            "resolved_papers": resolved,
            "unresolved_papers": unresolved,
        }
