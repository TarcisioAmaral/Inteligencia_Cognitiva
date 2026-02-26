"""
Book Detector Service — Detecção de Livros
Roda automaticamente junto com a coleta. Retorna JSON estruturado.
Fontes: Google Books API + Open Library
"""

import requests
from dataclasses import dataclass, asdict


@dataclass
class BookDetected:
    title: str
    author: str
    year: int | None
    publisher: str | None
    isbn: str | None
    source: str  # 'google_books' | 'open_library'
    manual_ingestion_needed: bool = True
    ingested: bool = False


class BookDetectorService:
    def detect(self, person_name: str) -> list[BookDetected]:
        """Detect books authored by a person using multiple sources."""
        results = []

        # Google Books
        try:
            gb = self._search_google_books(person_name)
            results.extend(gb)
        except Exception as e:
            print(f"[BookDetector] Google Books search failed: {e}")

        # Open Library
        try:
            ol = self._search_open_library(person_name)
            results.extend(ol)
        except Exception as e:
            print(f"[BookDetector] Open Library search failed: {e}")

        # Deduplica por ISBN ou título similar
        return self._deduplicate(results)

    def _search_google_books(self, name: str) -> list[BookDetected]:
        """Search Google Books API for books by author."""
        r = requests.get(
            'https://www.googleapis.com/books/v1/volumes',
            params={
                'q': f'inauthor:"{name}"',
                'maxResults': 20,
                'langRestrict': 'pt'
            },
            timeout=10
        )
        items = r.json().get('items', [])

        books = []
        for i in items:
            vol = i.get('volumeInfo', {})
            year = None
            pub_date = vol.get('publishedDate', '')
            if pub_date and len(pub_date) >= 4:
                try:
                    year = int(pub_date[:4])
                except ValueError:
                    pass

            isbn = None
            for identifier in vol.get('industryIdentifiers', []):
                if identifier.get('type') == 'ISBN_13':
                    isbn = identifier.get('identifier')
                    break

            books.append(BookDetected(
                title=vol.get('title', ''),
                author=name,
                year=year,
                publisher=vol.get('publisher'),
                isbn=isbn,
                source='google_books'
            ))

        return books

    def _search_open_library(self, name: str) -> list[BookDetected]:
        """Search Open Library for books by author."""
        r = requests.get(
            'https://openlibrary.org/search.json',
            params={'author': name},
            timeout=10
        )
        docs = r.json().get('docs', [])[:20]

        books = []
        for d in docs:
            publishers = d.get('publisher', [])
            isbns = d.get('isbn', [])

            books.append(BookDetected(
                title=d.get('title', ''),
                author=name,
                year=d.get('first_publish_year'),
                publisher=publishers[0] if publishers else None,
                isbn=isbns[0] if isbns else None,
                source='open_library'
            ))

        return books

    def _deduplicate(self, books: list[BookDetected]) -> list[BookDetected]:
        """Deduplicate books by ISBN or similar title."""
        seen_isbns = set()
        seen_titles = set()
        unique = []

        for book in books:
            if book.isbn and book.isbn in seen_isbns:
                continue
            title_key = book.title.lower().strip()
            if title_key in seen_titles:
                continue

            if book.isbn:
                seen_isbns.add(book.isbn)
            seen_titles.add(title_key)
            unique.append(book)

        return unique

    def ingest_book_pdf(self, pdf_path: str, book: BookDetected, person_id: str) -> dict:
        """
        Após revisão manual, injeta o PDF do livro.
        Requires: pip install pymupdf
        """
        try:
            import fitz  # PyMuPDF
        except ImportError:
            return {
                'error': 'pymupdf not installed. Run: pip install pymupdf',
                'person_id': person_id
            }

        doc = fitz.open(pdf_path)
        full_text = ''.join(page.get_text() for page in doc)

        return {
            'person_id': person_id,
            'source_type': 'book',
            'source_url': pdf_path,
            'title': book.title,
            'raw_text': full_text,
            'metadata': {
                **asdict(book),
                'page_count': len(doc)
            }
        }

    def to_dict_list(self, books: list[BookDetected]) -> list[dict]:
        """Convert list of BookDetected to list of dicts for JSON serialization."""
        return [asdict(b) for b in books]
