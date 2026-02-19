"""
Diagnostic script to analyze the Lucas County PDF structure
Run this to understand why extraction is failing
"""
import sys
from pathlib import Path

# Add your PDF path here
PDF_PATH = r"data\ohio\lucas\raw\2026-02-11.pdf"

print("=" * 80)
print("PDF DIAGNOSTIC ANALYSIS")
print("=" * 80)
print(f"Analyzing: {PDF_PATH}\n")

# Test 1: Basic file check
print("TEST 1: File Check")
print("-" * 40)
pdf_file = Path(PDF_PATH)
if not pdf_file.exists():
    print(f"❌ File does not exist: {PDF_PATH}")
    sys.exit(1)
else:
    size_mb = pdf_file.stat().st_size / (1024 * 1024)
    print(f"✓ File exists: {size_mb:.2f} MB")
    print(f"✓ File path: {pdf_file.absolute()}")

# Test 2: PyPDF2 analysis
print("\nTEST 2: PyPDF2 Analysis")
print("-" * 40)
try:
    from PyPDF2 import PdfReader
    reader = PdfReader(str(pdf_file))
    print(f"✓ PDF opened successfully")
    print(f"✓ Number of pages: {len(reader.pages)}")
    print(f"✓ PDF version: {reader.pdf_header if hasattr(reader, 'pdf_header') else 'Unknown'}")
    
    # Check encryption
    if reader.is_encrypted:
        print(f"⚠ PDF is ENCRYPTED")
    else:
        print(f"✓ PDF is not encrypted")
    
    # Check metadata
    if reader.metadata:
        print(f"✓ Metadata found:")
        for key, value in reader.metadata.items():
            print(f"  - {key}: {value}")
    
    # Try to extract text from first page
    print(f"\n✓ Analyzing first page...")
    page = reader.pages[0]
    
    # Check if page has text
    try:
        text = page.extract_text()
        print(f"  - Extracted text length: {len(text)} characters")
        if text:
            print(f"  - First 200 chars: {text[:200]}")
        else:
            print(f"  ⚠ No text extracted (might be images/scanned)")
    except Exception as e:
        print(f"  ❌ Text extraction failed: {e}")
    
    # Check page contents
    if '/Contents' in page:
        print(f"  ✓ Page has /Contents stream")
    else:
        print(f"  ⚠ Page has no /Contents stream")
    
    # Check for images
    if '/Resources' in page:
        resources = page['/Resources']
        if '/XObject' in resources:
            xobjects = resources['/XObject'].get_object()
            print(f"  ✓ Page has {len(xobjects)} XObjects (likely images)")
            
            # Analyze XObjects
            for obj_name, obj in xobjects.items():
                if '/Subtype' in obj and obj['/Subtype'] == '/Image':
                    width = obj.get('/Width', 'Unknown')
                    height = obj.get('/Height', 'Unknown')
                    print(f"    - Image {obj_name}: {width}x{height}")
        else:
            print(f"  ⚠ Page has no /XObject (no images)")
    
except Exception as e:
    print(f"❌ PyPDF2 analysis failed: {e}")

# Test 3: PyMuPDF analysis
print("\nTEST 3: PyMuPDF Analysis")
print("-" * 40)
try:
    import fitz
    doc = fitz.open(str(pdf_file))
    print(f"✓ PDF opened with PyMuPDF")
    print(f"✓ Number of pages: {len(doc)}")
    
    page = doc[0]
    print(f"\n✓ First page analysis:")
    print(f"  - MediaBox: {page.mediabox}")
    print(f"  - Rotation: {page.rotation}")
    
    # Get images
    images = page.get_images()
    print(f"  - Number of images: {len(images)}")
    
    # Get text
    text = page.get_text()
    print(f"  - Text extracted: {len(text)} characters")
    
    # Get text as dict (more detailed)
    text_dict = page.get_text("dict")
    print(f"  - Text blocks: {len(text_dict.get('blocks', []))}")
    
    # Check if it's purely images
    if len(images) > 0 and len(text.strip()) < 10:
        print(f"  ⚠ Page appears to be SCANNED IMAGE (has images, minimal text)")
    
    doc.close()
    
except Exception as e:
    print(f"❌ PyMuPDF analysis failed: {e}")

# Test 4: Check if PDF can be rendered to image
print("\nTEST 4: PDF to Image Conversion Test")
print("-" * 40)
try:
    from pdf2image import convert_from_path
    import os
    
    # Try to convert just first page
    poppler_path = r"C:\Users\Lenovo\Documents\GitHub\Release-25.12.0-0\poppler-25.12.0\Library\bin"
    
    if os.path.exists(poppler_path):
        print(f"✓ Poppler found at: {poppler_path}")
        
        print(f"  Attempting to convert first page to image...")
        images = convert_from_path(
            str(pdf_file),
            dpi=150,
            first_page=1,
            last_page=1,
            poppler_path=poppler_path
        )
        
        if images:
            img = images[0]
            print(f"  ✓ Successfully converted to image")
            print(f"  - Image size: {img.size[0]}x{img.size[1]} pixels")
            print(f"  - Image mode: {img.mode}")
            
            # Save sample image for inspection
            sample_path = Path("diagnostic_sample_page1.png")
            img.save(sample_path)
            print(f"  ✓ Saved sample image to: {sample_path.absolute()}")
        else:
            print(f"  ❌ No images generated")
    else:
        print(f"  ⚠ Poppler not found at: {poppler_path}")
        
except Exception as e:
    print(f"❌ Image conversion failed: {e}")

# Test 5: OCR Test on first page
print("\nTEST 5: OCR Test (if image conversion worked)")
print("-" * 40)
try:
    if 'images' in locals() and images:
        import pytesseract
        import os
        # Download Tesseract OCR if not in PATH and make sure to set TESSERACT_CMD in .env
        tesseract_cmd = os.getenv("TESSERACT_CMD")
        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
        
        print(f"✓ Running OCR on first page...")
        ocr_text = pytesseract.image_to_string(images[0])
        print(f"  - OCR extracted: {len(ocr_text)} characters")
        if ocr_text:
            print(f"  - First 200 chars: {ocr_text[:200]}")
            print(f"  ✓ OCR WORKS - PDF is scanned images")
        else:
            print(f"  ⚠ OCR returned no text (blank page or bad quality)")
    else:
        print(f"  ⚠ Skipped - image conversion failed above")
        
except Exception as e:
    print(f"❌ OCR test failed: {e}")

print("\n" + "=" * 80)
print("DIAGNOSIS SUMMARY")
print("=" * 80)
print("""
Based on the tests above, determine the issue:

1. If PyPDF2/PyMuPDF extract 0 characters BUT image conversion works:
   → PDF is SCANNED IMAGES - need OCR
   
2. If image conversion fails with "Unable to get page count":
   → PDF might be corrupted or using unsupported features
   → Try opening in Adobe Reader to verify it's valid
   
3. If everything fails:
   → PDF is corrupted or password protected
   → Try re-downloading the PDF
   
4. If OCR works:
   → Use OCR-based extraction in your scraper
""")