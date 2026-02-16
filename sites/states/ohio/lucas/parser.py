"""Parser for Lucas County (Ohio) Excess Funds PDF documents"""
import logging
import re
from datetime import datetime

from core.base.parser import BaseParser


class LucasParser(BaseParser):
    """Parse Lucas County excess funds notices into structured records"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def parse(self, text):
        """Parse raw OCR text and return normalized dict."""
        if not text:
            self.logger.error("No text provided to parser")
            return {'items': [], 'metadata': {}}

        # Split by clerk signature that appears at top of each page
        pages = re.split(
            r'J\.\s*BERNIE\s*QUILTER\s*\n\s*Lucas\s+County\s+Clerk',
            text,
            flags=re.IGNORECASE
        )
        
        pages = [p.strip() for p in pages if len(p.strip()) > 300]
        self.logger.info(f"Split text into {len(pages)} pages")

        records = []
        for i, page_text in enumerate(pages, 1):
            record = self._parse_page(page_text, i)
            if record:
                records.append(record)

        self.logger.info(f"Successfully parsed {len(records)} valid records")
        
        metadata = self._generate_metadata(records)
        return {'items': records, 'metadata': metadata}

    def _parse_page(self, text, page_num):
        """Parse a single page"""
        
        record = {
            'raw_text': text[:500],
            'record_number': page_num,
            'scraped_at': datetime.now().isoformat(),
            'county': 'Lucas County',
            'state': 'Ohio',
            'record_type': 'excess_funds_notice'
        }

        # === CASE NUMBER ===
        # Format: G-4801-CI-0202304309-000
        # OCR errors: "Cl" (lowercase L), "C1" (digit 1), "CI" (correct)
        case_match = re.search(
            r'CASE\s+NO?[;:]?\s*([A-Z]-\d{4}-[A-Z](?:[Il1]|I)-\d{10}-\d{3})',
            text,
            re.IGNORECASE
        )
        if case_match:
            case_num = case_match.group(1).upper()
            # Fix OCR errors - standardize to CI
            case_num = re.sub(r'-C[IlL1](?=-)', '-CI', case_num)  # Cl, C1, CI → CI
            case_num = re.sub(r'-[IlL1](?=-)', '-I', case_num)   # standalone I, l, 1 → I
            record['case_number'] = case_num
        else:
            # Try alternate pattern with underscore (OCR artifact)
            case_match2 = re.search(
                r'CASE\s+NO?[;:]?\s*_?([A-Z]-\d{4}-[A-Z][A-Z]?[Il1]?-\d{10}-\d{3})',
                text,
                re.IGNORECASE
            )
            if case_match2:
                case_num = case_match2.group(1).upper()
                case_num = re.sub(r'-C[IlL1](?=-)', '-CI', case_num)
                case_num = re.sub(r'-[IlL1](?=-)', '-I', case_num)
                record['case_number'] = case_num

        # === PLAINTIFF ===
        # Try multiple patterns to catch all variations
        plaintiff_match = re.search(
            r'(?:OHIO|DIVISION)\s*\n+([A-Za-z\s\.&,\[\]]+?(?:Bank|LLC|LLG|Corporation|Mortgage|National|Union|Services))\s+CASE',
            text,
            re.IGNORECASE | re.DOTALL
        )
        if plaintiff_match:
            plaintiff = plaintiff_match.group(1).strip()
            plaintiff = re.sub(r'\s+', ' ', plaintiff)
            plaintiff = re.sub(r'\n', ' ', plaintiff)
            
            # Fix OCR errors
            ocr_fixes = {
                'LLG': 'LLC',
                'Titel': 'Title',
                'Fi Third': 'Fifth Third',
                'Deuisehe': 'Deutsche',
                'wilizetis': 'Citizens',
                'mUbeTBI': 'KeyBank',
                'CiGene BEbK': 'Citizens Bank',
                'Newnes': 'NewRez',
                'AL ANG T Berk': 'Flagstar Bank',
                'RNG Bank': 'PNC Bank',
                'ele [Re eran ar': 'Rocket Mortgage',
                'Rocket Mortgage': 'Rocket Mortgage',
                'Directions Credit Union': 'Directions Credit Union',
                'Planet Home Lending': 'Planet Home Lending',
                'Pennymac Loan Services': 'Pennymac Loan Services',
                'Freedom Mortgage': 'Freedom Mortgage',
                'Nationstar Mortgage': 'Nationstar Mortgage',
                'United Wholesale Mortgage': 'United Wholesale Mortgage',
                'US Bank Trust Company NA': 'US Bank Trust',
                'The Huntington National Bank': 'Huntington National Bank',
                'Huntington National Bank': 'Huntington National Bank',
                'Wells Fargo Bank': 'Wells Fargo Bank',
                'Fifth Third Bank': 'Fifth Third Bank',
                'Flagstar Bank': 'Flagstar Bank'
            }
            
            for wrong, correct in ocr_fixes.items():
                if wrong.lower() in plaintiff.lower():
                    plaintiff = correct
                    break
            
            record['plaintiff'] = plaintiff.strip()

        # === DEFENDANT ===
        defendant_match = re.search(
            r'(?:VS\.|vs\.?|VS)\s*\n+([A-Za-z\s\.,]+?)(?:\s+et al)?(?:\s*\n|Defendant)',
            text,
            re.IGNORECASE
        )
        if defendant_match:
            defendant = defendant_match.group(1).strip()
            # Skip OCR errors
            if 'DIVISION' not in defendant.upper() and 'ISION' not in defendant.upper():
                defendant = re.sub(r'\s+', ' ', defendant)
                defendant = defendant.replace('Unkn ', 'Unknown ')
                record['defendant'] = defendant.strip()

        # === JUDGE ===
        judge_match = re.search(
            r'JUDGE[;:]?\s*([A-Za-z\s]+?)(?=\n|$|VS|vs)',
            text,
            re.IGNORECASE
        )
        if judge_match:
            judge = judge_match.group(1).strip()
            # Skip if it captured something wrong
            if 'DEBTOR' not in judge.upper() and 'MENT' not in judge.upper():
                judge = re.sub(r'\s+', ' ', judge)
                record['judge'] = judge

        # === EXCESS AMOUNT ===
        # Handle both "amount of" and "amountof" (OCR error - no space)
        amount_match = re.search(
            r'(?:excess|surplus)\s+monies?\s+in\s+the\s+amount\s*of\s+[%$#@©923]\s*([0-9]{1,3}(?:,?[0-9]{3})*\.[0-9]{2})',
            text,
            re.IGNORECASE
        )
        if amount_match:
            amount_str = '$' + amount_match.group(1)
            
            try:
                clean = amount_str.replace('$', '').replace(',', '').strip()
                amount_numeric = float(clean)
                record['amount'] = amount_str
                record['amount_numeric'] = amount_numeric
            except ValueError:
                self.logger.warning(f"Page {page_num}: Could not convert amount '{amount_str}'")

        # === PROPERTY ADDRESS ===
        address_match = re.search(
            r'located\s+at[:\s_]+([0-9]+[A-Za-z]?[^\n]{10,100}?(?:Toledo|Sylvania|Holland|Monclova|Maumee|Swanton|Whitehouse)[^\n]{0,30}?Ohio[^\n]{0,20}?\d{5})',
            text,
            re.IGNORECASE
        )
        if address_match:
            address = address_match.group(1).strip()
            address = re.sub(r'_+', '', address)
            address = re.sub(r'\s+', ' ', address)
            address = re.sub(r'\s*,\s*,\s*', ', ', address)
            address = address.replace('AvenueToledo', 'Avenue Toledo')
            address = address.replace('Holland,Ohio', 'Holland, Ohio')
            record['property_address'] = address.strip()

        # Must have amount or (case + address)
        has_case = 'case_number' in record
        has_amount = 'amount_numeric' in record and record['amount_numeric'] > 0
        has_address = 'property_address' in record
        
        if has_amount or (has_case and has_address):
            return record
        
        self.logger.debug(f"Page {page_num}: Insufficient data")
        return None

    def _generate_metadata(self, records):
        """Generate summary metadata"""
        total_amount = 0.0
        count_with_amount = 0
        count_with_case = 0
        count_with_address = 0
        count_with_plaintiff = 0
        
        for r in records:
            if 'case_number' in r:
                count_with_case += 1
            if 'property_address' in r:
                count_with_address += 1
            if 'plaintiff' in r and r['plaintiff']:
                count_with_plaintiff += 1
            if 'amount_numeric' in r:
                total_amount += r['amount_numeric']
                count_with_amount += 1

        avg = (total_amount / count_with_amount) if count_with_amount else 0.0
        
        return {
            'total_records': len(records),
            'records_with_case_number': count_with_case,
            'records_with_amount': count_with_amount,
            'records_with_address': count_with_address,
            'records_with_plaintiff': count_with_plaintiff,
            'total_excess_funds': f"${total_amount:,.2f}",
            'average_excess_funds': f"${avg:,.2f}",
            'scraped_at': datetime.now().isoformat()
        }