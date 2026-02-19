"""
Working OCR solution for Lucas County scanned PDFs
This extracts images directly from the PDF using PyMuPDF, bypassing pdf2image
"""

def extract_text_with_pymupdf_ocr(pdf_path, logger):
    """
    Extract text from scanned PDF by:
    1. Using PyMuPDF to extract embedded images from each page
    2. Running OCR on those images
    3. Combining the results
    
    This bypasses pdf2image which fails on this specific PDF.
    """
    try:
        import fitz  # PyMuPDF
        import pytesseract
        from PIL import Image
        import io
        import os
        
        # Configure Tesseract path
        # Download Tesseract OCR if not in PATH and make sure to set TESSERACT_CMD in .env
        tesseract_cmd = os.getenv("TESSERACT_CMD")
        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
        
        logger.info("Opening PDF with PyMuPDF for image extraction...")
        doc = fitz.open(str(pdf_path))
        total_pages = len(doc)
        logger.info(f"PDF has {total_pages} pages")
        
        text_parts = []
        pages_with_text = 0
        
        for page_num in range(total_pages):
            try:
                page = doc[page_num]
                
                # Get images from this page
                images = page.get_images()
                
                if not images:
                    logger.warning(f"Page {page_num + 1}: No images found")
                    text_parts.append('')
                    continue
                
                logger.info(f"Page {page_num + 1}/{total_pages}: Found {len(images)} images")
                
                # Extract the first/main image on the page
                # images is a list of tuples: (xref, smask, width, height, bpc, colorspace, alt, name, filter, bbox)
                xref = images[0][0]  # Get xref (image reference number)
                
                # Extract the image data
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                
                # Convert to PIL Image
                pil_image = Image.open(io.BytesIO(image_bytes))
                
                logger.info(f"Page {page_num + 1}: Image size {pil_image.size[0]}x{pil_image.size[1]}, mode {pil_image.mode}")
                
                # Run OCR on the image
                page_text = pytesseract.image_to_string(pil_image, lang='eng')
                
                if page_text.strip():
                    pages_with_text += 1
                    logger.info(f"Page {page_num + 1}: OCR extracted {len(page_text)} characters")
                else:
                    logger.warning(f"Page {page_num + 1}: OCR returned no text")
                
                text_parts.append(page_text)
                
            except Exception as e:
                logger.error(f"Page {page_num + 1}: Error during extraction - {e}")
                text_parts.append('')
        
        doc.close()
        
        # Combine all text
        full_text = '\n\n'.join(text_parts)
        logger.info(f"✓ OCR Complete: {pages_with_text}/{total_pages} pages, {len(full_text)} total characters")
        
        return full_text
        
    except Exception as e:
        logger.error(f"PyMuPDF OCR extraction failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return None


# Test the function
if __name__ == "__main__":
    import logging
    from pathlib import Path
    
    # Setup basic logging
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    logger = logging.getLogger(__name__)
    
    pdf_path = Path(r"data\ohio\lucas\raw\2026-02-19.pdf")
    
    if not pdf_path.exists():
        print(f"Error: PDF not found at {pdf_path}")
    else:
        print("=" * 80)
        print("TESTING PYMUPDF OCR EXTRACTION")
        print("=" * 80)
        
        text = extract_text_with_pymupdf_ocr(pdf_path, logger)
        
        if text:
            print("\n" + "=" * 80)
            print("SUCCESS!")
            print("=" * 80)
            print(f"Total text extracted: {len(text)} characters")
            print("\nFirst 500 characters:")
            print("-" * 80)
            print(text[:500])
            print("-" * 80)
            
            # Save to file
            output_file = Path("extracted_text_test.txt")
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(text)
            print(f"\nFull text saved to: {output_file.absolute()}")
        else:
            print("\n" + "=" * 80)
            print("FAILED - No text extracted")
            print("=" * 80)