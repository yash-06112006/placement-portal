from pypdf import PdfReader


def extract_pdf_text(fileobj):
    """Read the text from the first pages of a PDF. Returns '' if it cannot be read."""
    try:
        fileobj.seek(0)
        reader = PdfReader(fileobj)
        text = '\n'.join((page.extract_text() or '') for page in reader.pages[:10])
    except Exception:
        text = ''
    finally:
        fileobj.seek(0)
    return text.strip()