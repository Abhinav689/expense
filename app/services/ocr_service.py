import os
import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from PIL import Image
import pytesseract
from pdf2image import convert_from_path
import re
from app.models.expense import Bill, BillAttachment
from app.models.tag import Tag

class OCRService:
    def __init__(self, db: Session):
        self.db = db
    
    async def process_bill_image(
        self, 
        file_path: str, 
        file_type: str,
        company_id: int = 2
    ) -> Dict[str, Any]:
        """
        Process bill image/PDF and extract information using OCR
        
        Args:
            file_path: Path to the bill file
            file_type: Type of file (JPG, PNG, PDF)
            company_id: Company ID
        
        Returns:
            Dict containing extracted bill information
        """
        try:
            # Convert PDF to image if necessary
            if file_type.upper() == 'PDF':
                images = convert_from_path(file_path, first_page=1, last_page=1)
                if images:
                    image = images[0]
                    # Save as temporary image
                    temp_path = file_path.replace('.pdf', '_temp.png')
                    image.save(temp_path)
                    extracted_text = self._extract_text_from_image(temp_path)
                    os.remove(temp_path)  # Clean up temp file
                else:
                    return {"success": False, "error": "Could not extract image from PDF"}
            else:
                # Process image directly
                extracted_text = self._extract_text_from_image(file_path)
            
            # Parse extracted text
            bill_data = self._parse_bill_text(extracted_text)
            
            # Auto-detect or create tag based on extracted data
            detected_tag = self._auto_detect_category(extracted_text, bill_data, company_id)
            bill_data['suggested_tag'] = detected_tag
            
            # Calculate confidence score
            confidence = self._calculate_confidence(bill_data)
            
            return {
                "success": True,
                "extracted_data": bill_data,
                "raw_text": extracted_text,
                "confidence": confidence,
                "extracted_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "extracted_data": None,
                "confidence": 0
            }
    
    def _extract_text_from_image(self, image_path: str) -> str:
        """
        Extract text from image using Tesseract OCR
        """
        try:
            # Open image
            image = Image.open(image_path)
            
            # Preprocess image for better OCR
            image = self._preprocess_image(image)
            
            # Custom OCR configuration for bills
            custom_config = r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ.,:;/-@#$%&*(){}[] '
            
            # Extract text
            text = pytesseract.image_to_string(image, config=custom_config)
            
            return text.strip()
            
        except Exception as e:
            print(f"OCR extraction error: {str(e)}")
            return ""
    
    def _preprocess_image(self, image: Image) -> Image:
        """
        Preprocess image for better OCR results
        """
        try:
            # Convert to grayscale
            if image.mode != 'L':
                image = image.convert('L')
            
            # Increase contrast
            from PIL import ImageEnhance
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(2.0)
            
            # Increase sharpness
            enhancer = ImageEnhance.Sharpness(image)
            image = enhancer.enhance(2.0)
            
            # Resize if too large (maintain aspect ratio)
            max_size = 2000
            if max(image.size) > max_size:
                ratio = max_size / max(image.size)
                new_size = tuple(int(dim * ratio) for dim in image.size)
                image = image.resize(new_size, Image.Resampling.LANCZOS)
            
            return image
            
        except Exception as e:
            print(f"Image preprocessing error: {str(e)}")
            return image
    
    def _parse_bill_text(self, text: str) -> Dict[str, Any]:
        """
        Parse extracted text to identify bill fields
        """
        bill_data = {
            "bill_name": "",
            "bill_number": "",
            "total_amount": 0.0,
            "subtotal": 0.0,
            "tax_amount": 0.0,
            "bill_date": "",
            "vendor_name": "",
            "vendor_gst": "",
            "vendor_phone": "",
            "vendor_email": "",
            "line_items": []
        }
        
        if not text:
            return bill_data
        
        lines = text.split('\n')
        
        # Extract bill number (common patterns)
        bill_number_patterns = [
            r'(?:bill|invoice|receipt)\s*(?:no|number|#)?[:.\s]*(\w+[-/]?\w+)',
            r'(?:bill|invoice|receipt)\s*#?\s*(\w+[-/]?\w+)',
            r'bill\s*no[:.\s]*(\w+[-/]?\w+)',
            r'invoice\s*#[:.\s]*(\w+[-/]?\w+)',
        ]
        
        for pattern in bill_number_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                bill_data["bill_number"] = match.group(1).strip()
                break
        
        # Extract total amount (look for TOTAL, Grand Total, Amount Due, etc.)
        total_patterns = [
            r'(?:grand\s*total|total\s*amount|amount\s*due|total\s*due|net\s*amount)[:\s]*[\$₹€]?\s*([\d,]+\.?\d*)',
            r'(?:total|amount)[:\s]*[\$₹€]?\s*([\d,]+\.?\d*)',
            r'[\$₹€]\s*([\d,]+\.?\d*)\s*(?:total|grand\s*total)',
        ]
        
        for pattern in total_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                amount_str = match.group(1).replace(',', '')
                try:
                    bill_data["total_amount"] = float(amount_str)
                except ValueError:
                    pass
                break
        
        # Extract date
        date_patterns = [
            r'(?:date|dated)[:\s]*(\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4})',
            r'(?:date|dated)[:\s]*(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{2,4})',
            r'(\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4})',
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                bill_data["bill_date"] = match.group(1).strip()
                break
        
        # Extract vendor/supplier name (usually at the top)
        if lines:
            # First few lines often contain vendor name
            vendor_name = ""
            for i, line in enumerate(lines[:5]):
                line = line.strip()
                if line and not any(keyword in line.lower() for keyword in 
                    ['invoice', 'bill', 'date', 'total', 'gst', 'tax', 'phone', 'email']):
                    if len(line) > 3 and not re.match(r'^[\d\s.,]+$', line):
                        vendor_name = line
                        break
            
            bill_data["vendor_name"] = vendor_name
        
        # Extract GST number
        gst_match = re.search(r'GST(?:IN)?[:.\s]*([0-9A-Z]{15})', text, re.IGNORECASE)
        if gst_match:
            bill_data["vendor_gst"] = gst_match.group(1)
        
        # Extract phone number
        phone_match = re.search(r'(?:phone|tel|mobile|contact)[:\s]*([+\d]{10,15})', text, re.IGNORECASE)
        if phone_match:
            bill_data["vendor_phone"] = phone_match.group(1)
        
        # Extract email
        email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
        if email_match:
            bill_data["vendor_email"] = email_match.group(0)
        
        # Extract tax amount
        tax_patterns = [
            r'(?:tax|gst|vat|sgst|cgst|igst)[:\s]*[\$₹€]?\s*([\d,]+\.?\d*)',
            r'tax\s*amount[:\s]*[\$₹€]?\s*([\d,]+\.?\d*)',
        ]
        
        for pattern in tax_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                tax_str = match.group(1).replace(',', '')
                try:
                    bill_data["tax_amount"] = float(tax_str)
                except ValueError:
                    pass
                break
        
        # Extract sub total
        sub_patterns = [
            r'(?:sub\s*total|subtotal|net\s*amount|amount\s*before\s*tax)[:\s]*[\$₹€]?\s*([\d,]+\.?\d*)',
        ]
        
        for pattern in sub_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                sub_str = match.group(1).replace(',', '')
                try:
                    bill_data["subtotal"] = float(sub_str)
                except ValueError:
                    pass
                break
        
        # Extract line items
        bill_data["line_items"] = self._extract_line_items(text)
        
        # Generate bill name
        if bill_data["vendor_name"]:
            bill_data["bill_name"] = f"Bill from {bill_data['vendor_name']}"
        elif bill_data["bill_number"]:
            bill_data["bill_name"] = f"Bill #{bill_data['bill_number']}"
        else:
            bill_data["bill_name"] = f"Scanned Bill - {datetime.now().strftime('%Y-%m-%d')}"
        
        return bill_data
    
    def _extract_line_items(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract line items from bill text
        """
        line_items = []
        
        # Look for item patterns (item name, quantity, rate, amount)
        item_pattern = r'(.+?)\s+(\d+\.?\d*)\s+[\$₹€]?\s*([\d,]+\.?\d*)\s+[\$₹€]?\s*([\d,]+\.?\d*)'
        
        lines = text.split('\n')
        in_items_section = False
        
        for line in lines:
            line = line.strip()
            
            # Detect start of items section
            if any(keyword in line.lower() for keyword in ['item', 'description', 'particulars', 'qty', 'rate']):
                in_items_section = True
                continue
            
            # Detect end of items section
            if any(keyword in line.lower() for keyword in ['total', 'subtotal', 'grand total', 'amount due']):
                in_items_section = False
                continue
            
            if in_items_section and line:
                match = re.match(item_pattern, line)
                if match:
                    item = {
                        "name": match.group(1).strip(),
                        "quantity": float(match.group(2)) if match.group(2) else 1,
                        "rate": float(match.group(3).replace(',', '')) if match.group(3) else 0,
                        "amount": float(match.group(4).replace(',', '')) if match.group(4) else 0
                    }
                    line_items.append(item)
        
        return line_items
    
    def _auto_detect_category(
        self, 
        text: str, 
        bill_data: Dict[str, Any],
        company_id: int
    ) -> Optional[Dict[str, Any]]:
        """
        Auto-detect expense category based on bill content
        """
        text_lower = text.lower()
        vendor_name = bill_data.get("vendor_name", "").lower()
        
        # Category detection rules
        category_rules = {
            "Food & Dining": [
                "restaurant", "cafe", "hotel", "food", "dining", "pizza", 
                "burger", "coffee", "swiggy", "zomato", "dine"
            ],
            "Travel": [
                "flight", "train", "bus", "taxi", "uber", "ola", "travel",
                "hotel", "booking", "airline", "railway", "cab", "airport"
            ],
            "Office Supplies": [
                "stationery", "paper", "pen", "printer", "ink", "toner",
                "office", "supplies", "furniture", "desk"
            ],
            "Utilities": [
                "electricity", "water", "gas", "internet", "broadband",
                "phone", "mobile", "recharge", "bill payment"
            ],
            "Software": [
                "software", "subscription", "saas", "cloud", "hosting",
                "domain", "ssl", "aws", "azure", "google", "microsoft"
            ],
            "Rent": [
                "rent", "lease", "property", "real estate", "space"
            ],
            "Marketing": [
                "advertising", "marketing", "facebook ads", "google ads",
                "seo", "social media", "promotion", "campaign"
            ],
            "Maintenance": [
                "repair", "maintenance", "service", "amc", "fix"
            ],
            "Healthcare": [
                "medical", "hospital", "pharmacy", "medicine", "doctor",
                "health", "clinic", "diagnostic"
            ],
            "Transportation": [
                "fuel", "petrol", "diesel", "parking", "toll", "transport"
            ]
        }
        
        # Check text against rules
        category_scores = {}
        for category, keywords in category_rules.items():
            score = 0
            for keyword in keywords:
                if keyword in text_lower or keyword in vendor_name:
                    score += 1
            if score > 0:
                category_scores[category] = score
        
        # Get best matching category
        if category_scores:
            best_category = max(category_scores, key=category_scores.get)
            
            # Find or create tag in database
            tag = self.db.query(Tag).filter(
                Tag.company_id == company_id,
                Tag.name.ilike(best_category),
                Tag.is_active == True
            ).first()
            
            if tag:
                return {
                    "id": tag.id,
                    "name": tag.name,
                    "confidence": min(100, category_scores[best_category] * 20)
                }
            else:
                # Create new tag
                new_tag = Tag(
                    company_id=company_id,
                    name=best_category,
                    source="OCR_GENERATED",
                    description=f"Auto-detected category: {best_category}"
                )
                self.db.add(new_tag)
                self.db.commit()
                self.db.refresh(new_tag)
                
                return {
                    "id": new_tag.id,
                    "name": new_tag.name,
                    "confidence": min(100, category_scores[best_category] * 20)
                }
        
        return None
    
    def _calculate_confidence(self, bill_data: Dict[str, Any]) -> float:
        """
        Calculate confidence score for extracted data
        """
        confidence = 0
        fields_weight = {
            "bill_number": 15,
            "total_amount": 25,
            "bill_date": 15,
            "vendor_name": 20,
            "vendor_gst": 10,
            "tax_amount": 15
        }
        
        for field, weight in fields_weight.items():
            value = bill_data.get(field)
            if value and value != "" and value != 0.0:
                confidence += weight
        
        # Adjust based on data quality
        if bill_data.get("vendor_email"):
            confidence += 5
        if bill_data.get("vendor_phone"):
            confidence += 5
        if bill_data.get("line_items") and len(bill_data["line_items"]) > 0:
            confidence += 10
        
        return min(100, confidence)
    
    def save_ocr_result(
        self, 
        bill_id: uuid.UUID, 
        attachment_id: uuid.UUID,
        ocr_data: Dict[str, Any]
    ) -> bool:
        """
        Save OCR results to bill and attachment records
        """
        try:
            # Update bill with OCR data
            bill = self.db.query(Bill).filter(Bill.id == bill_id).first()
            if bill:
                bill.is_scanned = True
                bill.ocr_confidence = ocr_data.get("confidence", 0)
                bill.ocr_raw_data = ocr_data
                
                # Pre-fill bill details if empty
                extracted = ocr_data.get("extracted_data", {})
                if not bill.bill_name and extracted.get("bill_name"):
                    bill.bill_name = extracted["bill_name"]
                if not bill.bill_number and extracted.get("bill_number"):
                    bill.bill_number = extracted["bill_number"]
                if not bill.total_amount and extracted.get("total_amount"):
                    bill.total_amount = extracted["total_amount"]
                if not bill.bill_date and extracted.get("bill_date"):
                    try:
                        from dateutil import parser
                        bill.bill_date = parser.parse(extracted["bill_date"]).date()
                    except:
                        pass
                if not bill.vendor_name and extracted.get("vendor_name"):
                    bill.vendor_name = extracted["vendor_name"]
                if not bill.vendor_gst and extracted.get("vendor_gst"):
                    bill.vendor_gst = extracted["vendor_gst"]
                if not bill.vendor_phone and extracted.get("vendor_phone"):
                    bill.vendor_phone = extracted["vendor_phone"]
                if not bill.vendor_email and extracted.get("vendor_email"):
                    bill.vendor_email = extracted["vendor_email"]
                if not bill.tax_amount and extracted.get("tax_amount"):
                    bill.tax_amount = extracted["tax_amount"]
                if not bill.subtotal and extracted.get("subtotal"):
                    bill.subtotal = extracted["subtotal"]
                
                # Auto-assign tag if not set
                if not bill.tag_id and extracted.get("suggested_tag"):
                    suggested_tag = extracted["suggested_tag"]
                    if suggested_tag and suggested_tag.get("id"):
                        bill.tag_id = suggested_tag["id"]
                
                self.db.commit()
            
            # Update attachment with OCR data
            attachment = self.db.query(BillAttachment).filter(
                BillAttachment.id == attachment_id
            ).first()
            
            if attachment:
                attachment.ocr_processed = True
                attachment.ocr_data = {
                    "confidence": ocr_data.get("confidence", 0),
                    "processed_at": datetime.utcnow().isoformat(),
                    "extracted_fields": list(ocr_data.get("extracted_data", {}).keys())
                }
                self.db.commit()
            
            return True
            
        except Exception as e:
            print(f"Error saving OCR result: {str(e)}")
            self.db.rollback()
            return False
    
    def validate_extracted_data(self, bill_data: Dict[str, Any]) -> Dict[str, List[str]]:
        """
        Validate extracted data and return warnings
        """
        warnings = {
            "errors": [],
            "warnings": [],
            "suggestions": []
        }
        
        # Validate total amount
        if bill_data.get("total_amount", 0) <= 0:
            warnings["errors"].append("Total amount could not be extracted or is invalid")
        
        # Validate date
        if not bill_data.get("bill_date"):
            warnings["warnings"].append("Bill date could not be extracted")
        
        # Validate vendor
        if not bill_data.get("vendor_name"):
            warnings["warnings"].append("Vendor name could not be extracted")
        
        # Check GST format
        if bill_data.get("vendor_gst") and not re.match(r'^[0-9A-Z]{15}$', bill_data.get("vendor_gst")):
            warnings["warnings"].append("GST number format may be invalid")
        
        # Check if amounts match
        if bill_data.get("subtotal", 0) > 0 and bill_data.get("tax_amount", 0) > 0:
            expected_total = bill_data["subtotal"] + bill_data["tax_amount"]
            actual_total = bill_data.get("total_amount", 0)
            if actual_total > 0 and abs(expected_total - actual_total) > 1:
                warnings["warnings"].append(
                    f"Total amount ({actual_total}) doesn't match subtotal + tax ({expected_total})"
                )
        
        return warnings