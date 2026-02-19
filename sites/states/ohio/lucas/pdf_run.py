"""Standalone runner for Lucas County (Ohio) PDF-based scraper"""
import yaml
import json
import requests
import time
from pathlib import Path
from datetime import datetime, timezone

from PyPDF2 import PdfReader

from sites.states.ohio.lucas.scraper import LucasScraper

try:
    import fitz  # PyMuPDF
    HAS_PYMUPDF = True
except ImportError:
    HAS_PYMUPDF = False

try:
    import pytesseract
    from PIL import Image
    import io
    import os
    # Download Tesseract OCR if not in PATH and make sure to set TESSERACT_CMD in .env
    tesseract_cmd = os.getenv("TESSERACT_CMD")
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
    HAS_OCR = True
except ImportError:
    HAS_OCR = False

from core.logger import get_logger
from .parser import LucasParser
from .serializer import LucasSerializer


def _download_file(url, dest_path, logger, max_retries=3, timeout=180):
    """Download file with retry logic and chunked streaming for large files."""
    if isinstance(dest_path, str):
        dest_path = Path(dest_path)
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'application/pdf,*/*',
        'Connection': 'keep-alive',
    }
    
    for attempt in range(1, max_retries + 1):
        try:
            logger.info(f"Download attempt {attempt}/{max_retries}")
            
            with requests.get(
                url,
                stream=True,
                headers=headers,
                timeout=(30, timeout),
                allow_redirects=True
            ) as r:
                r.raise_for_status()
                
                total_size = int(r.headers.get('content-length', 0))
                if total_size:
                    logger.info(f"Downloading {total_size:,} bytes ({total_size/1024/1024:.2f} MB)")
                
                downloaded = 0
                chunk_size = 8192
                last_log_time = time.time()
                
                with open(dest_path, 'wb') as f:
                    for chunk in r.iter_content(chunk_size=chunk_size):
                        if chunk:
                            f.write(chunk)
                            downloaded += len(chunk)
                            
                            current_time = time.time()
                            if total_size and (current_time - last_log_time) > 2:
                                progress = (downloaded / total_size) * 100
                                logger.info(f"Progress: {progress:.1f}% ({downloaded:,}/{total_size:,} bytes)")
                                last_log_time = current_time
                
                logger.info(f"Download complete: {downloaded:,} bytes")
                
                actual_size = dest_path.stat().st_size
                if actual_size == 0:
                    raise RuntimeError("Downloaded file is empty (0 bytes)")
                
                if total_size and actual_size != total_size:
                    logger.warning(
                        f"Content-Length header ({total_size:,}) differs from actual size "
                        f"({actual_size:,}) — this is normal with redirects or compression. Continuing."
                    )
                
                return
                
        except (requests.exceptions.ChunkedEncodingError, 
                requests.exceptions.ConnectionError,
                requests.exceptions.Timeout) as e:
            logger.warning(f"Download attempt {attempt} failed: {type(e).__name__}")
            
            if dest_path.exists():
                dest_path.unlink()
                logger.info("Removed partial download")
            
            if attempt < max_retries:
                wait_time = attempt * 2
                logger.info(f"Waiting {wait_time} seconds before retry...")
                time.sleep(wait_time)
            else:
                logger.error(f"All {max_retries} download attempts failed")
                raise
        
        except Exception as e:
            logger.error(f"Unexpected error during download: {e}")
            if dest_path.exists():
                dest_path.unlink()
            raise


def _extract_text_with_pymupdf_ocr(pdf_path, logger):
    """
    Extract text from scanned PDF using PyMuPDF + OCR.
    
    This method:
    1. Uses PyMuPDF to extract embedded images from each page
    2. Runs OCR on those images with Tesseract
    3. Combines results
    
    Works for PDFs created by scanners (like ScanSnap) where pdf2image fails.
    """
    if not HAS_PYMUPDF or not HAS_OCR:
        logger.error("PyMuPDF or pytesseract not available")
        return None
    
    try:
        logger.info("Using PyMuPDF + OCR for scanned PDF extraction...")
        doc = fitz.open(str(pdf_path))
        total_pages = len(doc)
        logger.info(f"PDF has {total_pages} pages")
        
        text_parts = []
        pages_with_text = 0
        
        for page_num in range(total_pages):
            try:
                page = doc[page_num]
                images = page.get_images()
                
                if not images:
                    logger.warning(f"Page {page_num + 1}: No images found")
                    text_parts.append('')
                    continue
                
                # Log progress
                if page_num % 5 == 0 or page_num == 0:
                    logger.info(f"Processing page {page_num + 1}/{total_pages}")
                
                # Extract first/main image
                xref = images[0][0]
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                
                # Convert to PIL Image
                pil_image = Image.open(io.BytesIO(image_bytes))
                
                # Run OCR
                page_text = pytesseract.image_to_string(pil_image, lang='eng')
                
                if page_text.strip():
                    pages_with_text += 1
                
                text_parts.append(page_text)
                
            except Exception as e:
                logger.error(f"Page {page_num + 1}: Error - {e}")
                text_parts.append('')
        
        doc.close()
        
        full_text = '\n\n'.join(text_parts)
        logger.info(f"✓ OCR Complete: {pages_with_text}/{total_pages} pages, {len(full_text)} characters")
        
        return full_text
        
    except Exception as e:
        logger.error(f"PyMuPDF OCR extraction failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return None

def _extract_text_from_pdf_path_pymupdf(path, logger):
    """Extract text using PyMuPDF (for text-based PDFs)."""
    if not HAS_PYMUPDF:
        return None
    
    try:
        doc = fitz.open(str(path))
        total_pages = len(doc)
        logger.info(f"Using PyMuPDF to extract from {total_pages} pages")
        
        text_parts = []
        pages_with_text = 0
        
        for page_num in range(total_pages):
            try:
                page = doc[page_num]
                txt = page.get_text()
                
                if (page_num + 1) % 10 == 0 or page_num == 0:
                    logger.info(f"PyMuPDF page {page_num + 1}/{total_pages} - {len(txt)} characters")
                
                if txt.strip():
                    pages_with_text += 1
                text_parts.append(txt)
            except Exception as e:
                logger.warning(f"Error on page {page_num + 1}: {e}")
                text_parts.append('')
        
        doc.close()
        
        full_text = '\n\n'.join(text_parts)
        logger.info(f"PyMuPDF: {pages_with_text}/{total_pages} pages, {len(full_text)} characters")
        return full_text
        
    except Exception as e:
        logger.error(f"PyMuPDF failed: {e}")
        return None


def _extract_text_from_pdf_path(path, logger):
    """Extract text from PDF using multiple strategies."""
    logger.info("Starting PDF text extraction...")
    text = None

    # Strategy 1: Try PyMuPDF text extraction (better than PyPDF2)
    if HAS_PYMUPDF:
        logger.info("Strategy 1: PyMuPDF text extraction")
        text = _extract_text_from_pdf_path_pymupdf(path, logger)
        if text and len(text.strip()) > 100:
            logger.info(f"✓ PyMuPDF text extraction succeeded")
            return text
    
    # Strategy 2: OCR with PyMuPDF image extraction (for scanned PDFs)
    if HAS_PYMUPDF and HAS_OCR:
        logger.info("Strategy 2: PyMuPDF + OCR (for scanned PDFs)")
        text = _extract_text_with_pymupdf_ocr(path, logger)
        if text and len(text.strip()) > 100:
            logger.info(f"✓ OCR succeeded")
            return text
    
    # All strategies failed
    logger.error("All extraction strategies failed")
    if text:
        logger.warning(f"Continuing with {len(text)} characters")
        return text
    else:
        raise RuntimeError("Failed to extract text from PDF")


def main():
    base_path = Path(__file__).parent

    with open(base_path / 'config.yaml') as f:
        config = yaml.safe_load(f)

    logger = get_logger('ohio.lucas')
    logger.info('=' * 60)
    logger.info('Starting Lucas County (Ohio) PDF scraper')
    logger.info('=' * 60)

    try:
        scraper = LucasScraper(config, logger)
        pdf_url = scraper.get_latest_pdf_url()

        logger.info(f'PDF URL resolved dynamically: {pdf_url}')

        output_dir = Path(config['output']['data_dir'])
        output_dir.mkdir(parents=True, exist_ok=True)

        raw_dir = output_dir / 'raw'
        raw_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%d')
        pdf_path = raw_dir / f'{timestamp}.pdf'

        if pdf_path.exists():
            logger.info(f'PDF already exists at {pdf_path}, skipping download')
        else:
            logger.info(f'Downloading PDF to {pdf_path}')
            _download_file(pdf_url, pdf_path, logger)

        logger.info('Extracting text from PDF')
        pdf_text = _extract_text_from_pdf_path(pdf_path, logger)

        # Save raw text
        raw_text_path = raw_dir / f'{timestamp}_raw_text.txt'
        with open(raw_text_path, 'w', encoding='utf-8') as f:
            f.write(pdf_text)
        logger.info(f'Saved raw text to {raw_text_path}')

        # Parse
        parser = LucasParser()
        parsed_data = parser.parse(pdf_text)
        logger.info(f"Parsed {len(parsed_data.get('items', []))} items from PDF")

        # Serialize
        serializer = LucasSerializer()
        final_data = serializer.serialize(parsed_data)

        # Save
        output_file = output_dir / f'{timestamp}.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(final_data, f, indent=2, ensure_ascii=False)

        logger.info(f'Data saved to {output_file}')
        logger.info('=' * 60)
        logger.info('Scraping Complete!')
        logger.info('=' * 60)

    except Exception as e:
        logger.exception('Error during PDF scraping')
        raise


if __name__ == '__main__':
    main()