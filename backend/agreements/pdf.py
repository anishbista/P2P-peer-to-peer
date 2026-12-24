"""Turns the agreement's web page into a PDF."""

from pathlib import Path
from urllib.parse import unquote, urlparse

from django.conf import settings
from django.template.loader import render_to_string

# The app's copies: unpacking the smaller ones of the web takes most of a second.
FONTS = settings.BASE_DIR.parent / "mobile" / "assets" / "fonts"


def page(terms: dict) -> str:
    return render_to_string("agreements/agreement.html", terms)


def make_pdf(terms: dict) -> bytes:
    # Imported here: it needs programs of the computer (Pango), and the rest must run without.
    from weasyprint import HTML
    from weasyprint.urls import URLFetcher

    class OnlyOurFonts(URLFetcher):
        """The borrower writes a part of the page, so nothing else may be loaded."""

        def fetch(self, url, headers=None):
            path = Path(unquote(urlparse(url).path)).resolve()
            if urlparse(url).scheme != "file" or not path.is_relative_to(FONTS.resolve()):
                raise ValueError(f"Not one of our fonts: {url}")
            return super().fetch(url, headers)

    return HTML(
        string=page(terms), base_url=f"{FONTS.as_uri()}/", url_fetcher=OnlyOurFonts()
    ).write_pdf()
