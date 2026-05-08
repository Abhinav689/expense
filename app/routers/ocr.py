import os
import uuid
from datetime import date, datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers.request_context import resolve_company_id, resolve_user_id
from app.models.expense import Bill, BillAttachment
from app.schemas.expense import BillCreate
from app.services.expense_service import ExpenseService
from app.services.ocr_service import OCRService
from app.services.wallet_service import WalletService

router = APIRouter()


@router.post("/scan", response_model=dict)
async def scan_bill(
    request: Request,
    file: UploadFile = File(...),
    executive_id: Optional[int] = Form(None),
    upload_type: str = Form("CAMERA"),
    db: Session = Depends(get_db),
):
    company_id = resolve_company_id(request)
    resolved_user_id = resolve_user_id(request, executive_id)
    if resolved_user_id is None:
        raise HTTPException(status_code=400, detail="userId/executive_id is required")
    normalized_upload_type = (upload_type or "CAMERA").strip().upper()
    if normalized_upload_type != "CAMERA":
        raise HTTPException(
            status_code=400,
            detail={
                "code": "OCR_CAMERA_ONLY",
                "message": "OCR is allowed only for CAMERA uploads",
            },
        )

    allowed_types = {
        "image/jpeg": "JPG",
        "image/png": "PNG",
        "application/pdf": "PDF",
    }
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Only JPG, PNG, and PDF files are supported")

    upload_dir = Path("uploads/ocr")
    upload_dir.mkdir(parents=True, exist_ok=True)

    file_ext = (file.filename or "scan").split(".")[-1].lower()
    stored_name = f"ocr_{uuid.uuid4().hex}.{file_ext}"
    file_path = upload_dir / stored_name

    content = await file.read()
    with open(file_path, "wb") as out:
        out.write(content)

    ocr_service = OCRService(db)
    result = await ocr_service.process_bill_image(
        file_path=str(file_path),
        file_type=allowed_types[file.content_type],
        company_id=company_id,
    )
    if not result.get("success"):
        raise HTTPException(status_code=422, detail=result.get("error", "OCR processing failed"))

    extracted = result.get("extracted_data") or {}
    try:
        bill_payload = BillCreate(
            bill_name=extracted.get("bill_name") or f"Scanned Bill {datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
            bill_number=extracted.get("bill_number"),
            total_amount=float(extracted.get("total_amount") or 1.0),
            subtotal=float(extracted.get("subtotal") or 0.0),
            tax_amount=float(extracted.get("tax_amount") or 0.0),
            discount_amount=0.0,
            bill_date=date.today(),
            due_date=None,
            transaction_type="OUT",
            tag_id=(extracted.get("suggested_tag") or {}).get("id"),
            custom_tag=None,
            description="Created from OCR scan",
            remarks=None,
            vendor_name=extracted.get("vendor_name"),
            vendor_gst=extracted.get("vendor_gst"),
            vendor_phone=extracted.get("vendor_phone"),
            vendor_email=extracted.get("vendor_email"),
            executive_id=resolved_user_id,
            branch_id=None,
        )
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Invalid OCR extracted data: {exc}")

    expense_service = ExpenseService(db)
    bill = expense_service.create_bill(bill_payload, company_id=company_id)

    attachment = BillAttachment(
        bill_id=bill.id,
        file_name=file.filename or stored_name,
        file_path=str(file_path),
        file_type=allowed_types[file.content_type],
        file_size=len(content),
        mime_type=file.content_type,
        is_original=True,
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)

    saved = ocr_service.save_ocr_result(bill.id, attachment.id, result)
    if not saved:
        raise HTTPException(status_code=500, detail="Failed to save OCR results")

    WalletService(db).create_transaction_from_bill(bill)

    return {
        "success": True,
        "bill_id": str(bill.id),
        "attachment_id": str(attachment.id),
        "ocr": result,
    }


@router.post("/process/{bill_id}/{attachment_id}", response_model=dict)
async def process_existing_attachment(
    request: Request,
    bill_id: uuid.UUID,
    attachment_id: uuid.UUID,
    executive_id: Optional[int] = Form(None),
    db: Session = Depends(get_db),
):
    company_id = resolve_company_id(request)
    bill = db.query(Bill).filter(Bill.id == bill_id, Bill.company_id == company_id).first()
    if not bill:
        raise HTTPException(status_code=404, detail="Bill not found")

    attachment = db.query(BillAttachment).filter(
        BillAttachment.id == attachment_id,
        BillAttachment.bill_id == bill_id,
    ).first()
    if not attachment:
        raise HTTPException(status_code=404, detail="Attachment not found for this bill")

    if not os.path.exists(attachment.file_path):
        raise HTTPException(status_code=404, detail=f"Attachment file not found: {attachment.file_path}")

    stored_name = os.path.basename(attachment.file_path).lower()
    if not stored_name.startswith("camera_"):
        raise HTTPException(
            status_code=400,
            detail={
                "code": "OCR_CAMERA_ONLY",
                "message": "OCR is allowed only for CAMERA uploads. Manual uploads are OCR-disabled.",
            },
        )

    ocr_service = OCRService(db)
    result = await ocr_service.process_bill_image(
        file_path=attachment.file_path,
        file_type=attachment.file_type,
        company_id=company_id,
    )
    if not result.get("success"):
        raise HTTPException(status_code=422, detail=result.get("error", "OCR processing failed"))

    if executive_id and not bill.executive_id:
        bill.executive_id = executive_id
        db.commit()

    saved = ocr_service.save_ocr_result(bill.id, attachment.id, result)
    if not saved:
        raise HTTPException(status_code=500, detail="Failed to save OCR results")

    WalletService(db).create_transaction_from_bill(bill)

    return {
        "success": True,
        "bill_id": str(bill.id),
        "attachment_id": str(attachment.id),
        "ocr": result,
    }
