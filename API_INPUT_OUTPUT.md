# Expense Tracker API - Input and Output JSON Reference

**Production base URL:** `https://expense-tracker-ms81.onrender.com`

- **Swagger UI:** [https://expense-tracker-ms81.onrender.com/docs](https://expense-tracker-ms81.onrender.com/docs)
- **ReDoc:** `https://expense-tracker-ms81.onrender.com/redoc`
- **OpenAPI JSON:** `https://expense-tracker-ms81.onrender.com/openapi.json`

API base prefix: `/api/v1`

Example: `GET https://expense-tracker-ms81.onrender.com/health`

Status values used by bills: `PENDING`, `APPROVED`, `REJECTED`

---

## 1) Utility APIs

### GET `/`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "name": "Expense Tracker API",
  "version": "1.0.0",
  "status": "running",
  "company_id": 2,
  "timestamp": "2026-05-08T05:11:40.441367",
  "endpoints": {
    "docs": "/docs",
    "redoc": "/redoc",
    "openapi": "/openapi.json",
    "health": "/health"
  }
}
```

### GET `/health`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "status": "healthy",
  "database": "connected",
  "timestamp": "2026-05-08T05:11:40.439776",
  "version": "1.0.0",
  "uptime": "running"
}
```

### GET `/api/info`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "api_version": "1.0.0",
  "company_id": 2,
  "features": [
    "Expense Management",
    "OCR Bill Scanning",
    "Wallet Tracking",
    "Tag Management",
    "Executive Tracking",
    "Dashboard Analytics",
    "Multi-format Upload (JPG, PNG, PDF)",
    "Export Reports (JSON, CSV)"
  ],
  "supported_formats": ["JPG", "PNG", "PDF"],
  "max_file_size": "10MB",
  "rate_limits": {
    "general": "1000 requests/hour",
    "file_upload": "100 uploads/hour",
    "ocr_processing": "50 scans/hour"
  }
}
```

---

## 2) Tags API

Base path: `/api/v1/tags`

### GET `/api/v1/tags/?include_inactive=false&use_bizwy=true`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
[
  {
    "id": 1,
    "company_id": 2,
    "name": "Office Supplies",
    "description": "Office stationery and supplies",
    "source": "USER_CREATED",
    "is_active": true,
    "created_at": "2026-05-08T17:00:00.000000",
    "updated_at": "2026-05-08T17:00:00.000000"
  }
]
```

### POST `/api/v1/tags/`

**Input JSON**
```json
{
  "name": "Other",
  "description": "User entered custom category",
  "source": "USER_CREATED",
  "created_by_executive_id": 1,
  "loggedin_user_id": 1,
  "loggedin_user_type": 2
}
```

**Output JSON (200)**
```json
{
  "id": 12,
  "company_id": 2,
  "name": "Other",
  "description": "User entered custom category",
  "source": "USER_CREATED",
  "is_active": true,
  "created_at": "2026-05-08T18:21:10.000000",
  "updated_at": "2026-05-08T18:21:10.000000"
}
```

### GET `/api/v1/tags/{tag_id}`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "id": 12,
  "company_id": 2,
  "name": "Other",
  "description": "User entered custom category",
  "source": "USER_CREATED",
  "is_active": true,
  "created_at": "2026-05-08T18:21:10.000000",
  "updated_at": "2026-05-08T18:21:10.000000"
}
```

### PUT `/api/v1/tags/{tag_id}`

**Input JSON**
```json
{
  "name": "Other Updated",
  "description": "Updated custom category",
  "is_active": true
}
```

**Output JSON (200)**
```json
{
  "id": 12,
  "company_id": 2,
  "name": "Other Updated",
  "description": "Updated custom category",
  "source": "USER_CREATED",
  "is_active": true,
  "created_at": "2026-05-08T18:21:10.000000",
  "updated_at": "2026-05-08T18:25:10.000000"
}
```

### DELETE `/api/v1/tags/{tag_id}`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "message": "Tag deleted successfully"
}
```

---

## 3) Executives API

Base path: `/api/v1/executives`

### POST `/api/v1/executives/`

**Input JSON**
```json
{
  "name": "Rahul Sharma",
  "email": "rahul@example.com",
  "phone": "9876543210",
  "employee_code": "EMP001",
  "designation": "Manager"
}
```

**Output JSON (201)**
```json
{
  "id": 1,
  "company_id": 2,
  "name": "Rahul Sharma",
  "email": "rahul@example.com",
  "phone": "9876543210",
  "employee_code": "EMP001",
  "designation": "Manager",
  "status": "ACTIVE",
  "created_at": "2026-05-08T17:00:00.000000",
  "updated_at": "2026-05-08T17:00:00.000000"
}
```

### GET `/api/v1/executives/?page=1&page_size=20&use_bizwy=true`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "executives": [
    {
      "id": 1,
      "company_id": 2,
      "name": "Rahul Sharma",
      "email": "rahul@example.com",
      "phone": "9876543210",
      "employee_code": "EMP001",
      "designation": "Manager",
      "status": "ACTIVE",
      "created_at": "2026-05-08T17:00:00.000000",
      "updated_at": "2026-05-08T17:00:00.000000"
    }
  ],
  "total": 1,
  "page": 1,
  "page_size": 20,
  "total_pages": 1
}
```

### GET `/api/v1/executives/me?executive_id=1`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "id": 1,
  "company_id": 2,
  "name": "Rahul Sharma",
  "email": "rahul@example.com",
  "phone": "9876543210",
  "employee_code": "EMP001",
  "designation": "Manager",
  "status": "ACTIVE",
  "created_at": "2026-05-08T17:00:00.000000",
  "updated_at": "2026-05-08T17:00:00.000000"
}
```

### GET `/api/v1/executives/{executive_id}`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "id": 1,
  "company_id": 2,
  "name": "Rahul Sharma",
  "email": "rahul@example.com",
  "phone": "9876543210",
  "employee_code": "EMP001",
  "designation": "Manager",
  "status": "ACTIVE",
  "created_at": "2026-05-08T17:00:00.000000",
  "updated_at": "2026-05-08T17:00:00.000000"
}
```

### GET `/api/v1/executives/code/{employee_code}`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "id": 1,
  "company_id": 2,
  "name": "Rahul Sharma",
  "email": "rahul@example.com",
  "phone": "9876543210",
  "employee_code": "EMP001",
  "designation": "Manager",
  "status": "ACTIVE",
  "created_at": "2026-05-08T17:00:00.000000",
  "updated_at": "2026-05-08T17:00:00.000000"
}
```

### PUT `/api/v1/executives/{executive_id}`

**Input JSON**
```json
{
  "name": "Rahul S",
  "designation": "Senior Manager",
  "status": "ACTIVE"
}
```

**Output JSON (200)**
```json
{
  "id": 1,
  "company_id": 2,
  "name": "Rahul S",
  "email": "rahul@example.com",
  "phone": "9876543210",
  "employee_code": "EMP001",
  "designation": "Senior Manager",
  "status": "ACTIVE",
  "created_at": "2026-05-08T17:00:00.000000",
  "updated_at": "2026-05-08T18:30:00.000000"
}
```

### DELETE `/api/v1/executives/{executive_id}`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "message": "Executive deactivated successfully",
  "executive_id": 1
}
```

### POST `/api/v1/executives/{executive_id}/reactivate`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "id": 1,
  "company_id": 2,
  "name": "Rahul S",
  "email": "rahul@example.com",
  "phone": "9876543210",
  "employee_code": "EMP001",
  "designation": "Senior Manager",
  "status": "ACTIVE",
  "created_at": "2026-05-08T17:00:00.000000",
  "updated_at": "2026-05-08T18:35:00.000000"
}
```

### GET `/api/v1/executives/{executive_id}/stats`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "executive_id": 1,
  "executive_name": "Rahul S",
  "total_bills": 12,
  "total_expenses": 24500.5,
  "total_income": 50000.0,
  "average_bill_amount": 2041.71,
  "categories_used": 6,
  "this_month_expenses": 11500.0,
  "last_month_expenses": 13000.5
}
```

### POST `/api/v1/executives/bulk`

**Input JSON**
```json
[
  {
    "name": "Priya Patel",
    "email": "priya@example.com",
    "phone": "9876543211",
    "employee_code": "EMP002",
    "designation": "Developer"
  },
  {
    "name": "Amit Kumar",
    "email": "amit@example.com",
    "phone": "9876543212",
    "employee_code": "EMP003",
    "designation": "Accountant"
  }
]
```

**Output JSON (200)**
```json
[
  {
    "id": 2,
    "company_id": 2,
    "name": "Priya Patel",
    "email": "priya@example.com",
    "phone": "9876543211",
    "employee_code": "EMP002",
    "designation": "Developer",
    "status": "ACTIVE",
    "created_at": "2026-05-08T18:40:00.000000",
    "updated_at": "2026-05-08T18:40:00.000000"
  },
  {
    "id": 3,
    "company_id": 2,
    "name": "Amit Kumar",
    "email": "amit@example.com",
    "phone": "9876543212",
    "employee_code": "EMP003",
    "designation": "Accountant",
    "status": "ACTIVE",
    "created_at": "2026-05-08T18:40:00.000000",
    "updated_at": "2026-05-08T18:40:00.000000"
  }
]
```

### GET `/api/v1/executives/search/suggestions?query=rah&limit=5`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
[
  {
    "id": 1,
    "name": "Rahul S",
    "email": "rahul@example.com",
    "employee_code": "EMP001"
  }
]
```

---

## 4) Expenses (Bills) API

Base path: `/api/v1/expenses`

### POST `/api/v1/expenses/`

**Input JSON**
```json
{
  "bill_name": "Office Supplies from Staples",
  "bill_number": "INV-001",
  "total_amount": 2500.0,
  "subtotal": 2200.0,
  "tax_amount": 300.0,
  "discount_amount": 0.0,
  "bill_date": "2026-05-08",
  "due_date": null,
  "transaction_type": "OUT",
  "tag_id": 1,
  "custom_tag": null,
  "description": "Monthly office supplies",
  "remarks": "Paid via UPI",
  "vendor_name": "Staples",
  "vendor_gst": "29ABCDE1234F2Z5",
  "vendor_phone": "9876543210",
  "vendor_email": "sales@staples.example",
  "executive_id": 1,
  "branch_id": null
}
```

**Output JSON (200)**
```json
{
  "id": "ff84de12-cfea-4bbf-bbc3-0d85b765afcb",
  "company_id": 2,
  "branch_id": null,
  "executive_id": 1,
  "bill_name": "Office Supplies from Staples",
  "bill_number": "INV-001",
  "total_amount": 2500.0,
  "subtotal": 2200.0,
  "tax_amount": 300.0,
  "discount_amount": 0.0,
  "bill_date": "2026-05-08",
  "due_date": null,
  "transaction_type": "OUT",
  "tag_id": 1,
  "custom_tag": null,
  "status": "PENDING",
  "description": "Monthly office supplies",
  "remarks": "Paid via UPI",
  "vendor_name": "Staples",
  "vendor_gst": "29ABCDE1234F2Z5",
  "vendor_phone": "9876543210",
  "vendor_email": "sales@staples.example",
  "is_scanned": false,
  "ocr_confidence": null,
  "attachments": [],
  "created_at": "2026-05-08T18:17:03.460833",
  "updated_at": "2026-05-08T18:17:03.460833"
}
```

### GET `/api/v1/expenses/?page=1&page_size=10&status=PENDING`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "bills": [
    {
      "id": "ff84de12-cfea-4bbf-bbc3-0d85b765afcb",
      "company_id": 2,
      "branch_id": null,
      "executive_id": 1,
      "bill_name": "Office Supplies from Staples",
      "bill_number": "INV-001",
      "total_amount": 2500.0,
      "subtotal": 2200.0,
      "tax_amount": 300.0,
      "discount_amount": 0.0,
      "bill_date": "2026-05-08",
      "due_date": null,
      "transaction_type": "OUT",
      "tag_id": 1,
      "custom_tag": null,
      "status": "PENDING",
      "description": "Monthly office supplies",
      "remarks": "Paid via UPI",
      "vendor_name": "Staples",
      "vendor_gst": "29ABCDE1234F2Z5",
      "vendor_phone": "9876543210",
      "vendor_email": "sales@staples.example",
      "is_scanned": false,
      "ocr_confidence": null,
      "attachments": [],
      "created_at": "2026-05-08T18:17:03.460833",
      "updated_at": "2026-05-08T18:17:03.460833"
    }
  ],
  "total": 1,
  "page": 1,
  "page_size": 10,
  "total_pages": 1
}
```

### GET `/api/v1/expenses/recent?limit=10`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
[
  {
    "id": "ff84de12-cfea-4bbf-bbc3-0d85b765afcb",
    "company_id": 2,
    "branch_id": null,
    "executive_id": 1,
    "bill_name": "Office Supplies from Staples",
    "bill_number": "INV-001",
    "total_amount": 2500.0,
    "subtotal": 2200.0,
    "tax_amount": 300.0,
    "discount_amount": 0.0,
    "bill_date": "2026-05-08",
    "due_date": null,
    "transaction_type": "OUT",
    "tag_id": 1,
    "custom_tag": null,
    "status": "PENDING",
    "description": "Monthly office supplies",
    "remarks": "Paid via UPI",
    "vendor_name": "Staples",
    "vendor_gst": "29ABCDE1234F2Z5",
    "vendor_phone": "9876543210",
    "vendor_email": "sales@staples.example",
    "is_scanned": false,
    "ocr_confidence": null,
    "attachments": [],
    "created_at": "2026-05-08T18:17:03.460833",
    "updated_at": "2026-05-08T18:17:03.460833"
  }
]
```

### GET `/api/v1/expenses/{bill_id}`

**Input JSON**
```json
{}
```

**Output JSON (200)**  
(same structure as single bill response above)

### PUT `/api/v1/expenses/{bill_id}`

**Input JSON**
```json
{
  "status": "APPROVED",
  "remarks": "Verified and approved",
  "description": "Approved by finance"
}
```

**Output JSON (200)**
```json
{
  "id": "ff84de12-cfea-4bbf-bbc3-0d85b765afcb",
  "company_id": 2,
  "branch_id": null,
  "executive_id": 1,
  "bill_name": "Office Supplies from Staples",
  "bill_number": "INV-001",
  "total_amount": 2500.0,
  "subtotal": 2200.0,
  "tax_amount": 300.0,
  "discount_amount": 0.0,
  "bill_date": "2026-05-08",
  "due_date": null,
  "transaction_type": "OUT",
  "tag_id": 1,
  "custom_tag": null,
  "status": "APPROVED",
  "description": "Approved by finance",
  "remarks": "Verified and approved",
  "vendor_name": "Staples",
  "vendor_gst": "29ABCDE1234F2Z5",
  "vendor_phone": "9876543210",
  "vendor_email": "sales@staples.example",
  "is_scanned": false,
  "ocr_confidence": null,
  "attachments": [],
  "created_at": "2026-05-08T18:17:03.460833",
  "updated_at": "2026-05-08T18:45:00.000000"
}
```

### DELETE `/api/v1/expenses/{bill_id}`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "message": "Bill deleted successfully"
}
```

### POST `/api/v1/expenses/{bill_id}/attachments` (multipart/form-data)

**Input JSON**
```json
{
  "file": "<binary file>"
}
```

**Output JSON (200)**
```json
{
  "id": "8d6e2bc8-a5fd-4961-b3e7-604383e0d309",
  "file_name": "invoice.jpg",
  "file_path": "uploads/bills/ff84de12-cfea-4bbf-bbc3-0d85b765afcb_20260508184700.jpg",
  "file_type": "JPG",
  "file_size": 102400,
  "mime_type": "image/jpeg",
  "is_original": true,
  "ocr_processed": false,
  "uploaded_at": "2026-05-08T18:47:00.000000"
}
```

**Note:** `file_path` is relative. On production, the public URL is  
`https://expense-tracker-ms81.onrender.com/` + `file_path` (for example  
`https://expense-tracker-ms81.onrender.com/uploads/bills/...`).

---

## 5) OCR API

Base path: `/api/v1/ocr`

### POST `/api/v1/ocr/scan` (multipart/form-data)

**Input JSON**
```json
{
  "file": "<binary file (jpg/png/pdf)>",
  "executive_id": 1
}
```

**Output JSON (200)**
```json
{
  "success": true,
  "bill_id": "b3588980-aa28-4c37-af79-93ce735a287e",
  "attachment_id": "3810a2fc-8e53-4d0c-b804-8939e4f66f38",
  "ocr": {
    "success": true,
    "extracted_data": {
      "bill_name": "Bill from Example Store",
      "bill_number": "INV-2026-001",
      "total_amount": 1234.5,
      "subtotal": 1100.0,
      "tax_amount": 134.5,
      "bill_date": "08-05-2026",
      "vendor_name": "Example Store",
      "vendor_gst": "29ABCDE1234F2Z5",
      "vendor_phone": "9876543210",
      "vendor_email": "store@example.com",
      "line_items": [],
      "suggested_tag": {
        "id": 1,
        "name": "Office Supplies",
        "confidence": 80
      }
    },
    "raw_text": "....ocr extracted text....",
    "confidence": 82,
    "extracted_at": "2026-05-08T18:17:21.020000"
  }
}
```

### POST `/api/v1/ocr/process/{bill_id}/{attachment_id}` (multipart/form-data)

**Input JSON**
```json
{
  "executive_id": 1
}
```

**Output JSON (200)**  
(same shape as `/ocr/scan` response)

---

## 6) Wallet API

Base path: `/api/v1/wallet`

### POST `/api/v1/wallet/transactions`

**Input JSON**
```json
{
  "transaction_type": "IN",
  "amount": 10000.0,
  "executive_id": 1,
  "branch_id": null,
  "bill_id": null,
  "description": "Monthly income",
  "category": "Salary",
  "payment_mode": "bank_transfer",
  "bank_name": "HDFC",
  "transaction_reference": "REF12345"
}
```

**Output JSON (201)**
```json
{
  "id": "d5f0e6a2-5372-4d95-8e1f-a5ce5a5e1897",
  "company_id": 2,
  "transaction_type": "IN",
  "amount": 10000.0,
  "balance_before": 5000.0,
  "balance_after": 15000.0,
  "description": "Monthly income",
  "transaction_date": "2026-05-08T18:50:00.000000",
  "category": "Salary",
  "payment_mode": "bank_transfer",
  "status": "COMPLETED",
  "bill_id": null,
  "executive_id": 1,
  "branch_id": null
}
```

### GET `/api/v1/wallet/transactions?page=1&page_size=20`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "transactions": [
    {
      "id": "d5f0e6a2-5372-4d95-8e1f-a5ce5a5e1897",
      "company_id": 2,
      "transaction_type": "IN",
      "amount": 10000.0,
      "balance_before": 5000.0,
      "balance_after": 15000.0,
      "description": "Monthly income",
      "transaction_date": "2026-05-08T18:50:00.000000",
      "category": "Salary",
      "payment_mode": "bank_transfer",
      "status": "COMPLETED",
      "bill_id": null,
      "executive_id": 1,
      "branch_id": null
    }
  ],
  "total": 1,
  "page": 1,
  "page_size": 20,
  "total_pages": 1
}
```

### GET `/api/v1/wallet/balance`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "current_balance": 15000.0,
  "total_in": 20000.0,
  "total_out": 5000.0,
  "transaction_count": 10,
  "last_updated": "2026-05-08T05:11:58.593759"
}
```

**Output JSON (200)** — empty wallet example

```json
{
  "current_balance": 0.0,
  "total_in": 0.0,
  "total_out": 0.0,
  "transaction_count": 0,
  "last_updated": "2026-05-08T05:11:58.593759"
}
```

### GET `/api/v1/wallet/summary?period=month`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "current_balance": 15000.0,
  "total_in": 20000.0,
  "total_out": 5000.0,
  "transaction_count": 10,
  "period": "month",
  "recent_transactions": [],
  "category_breakdown": {
    "Office Supplies": {
      "count": 3,
      "total": 4500.0
    }
  },
  "daily_trend": [
    {
      "date": "2026-05-08",
      "income": 10000.0,
      "expense": 2500.0
    }
  ]
}
```

### GET `/api/v1/wallet/transactions/{transaction_id}`

**Input JSON**
```json
{}
```

**Output JSON (200)**  
(same shape as single wallet transaction response)

### PUT `/api/v1/wallet/transactions/{transaction_id}`

**Input JSON**
```json
{
  "amount": 9500.0,
  "description": "Corrected monthly income",
  "category": "Salary",
  "payment_mode": "bank_transfer",
  "status": "COMPLETED"
}
```

**Output JSON (200)**  
(same shape as single wallet transaction response, with updated fields)

### DELETE `/api/v1/wallet/transactions/{transaction_id}`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "message": "Transaction deleted successfully",
  "transaction_id": "d5f0e6a2-5372-4d95-8e1f-a5ce5a5e1897"
}
```

### GET `/api/v1/wallet/stats`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "total_transactions": 10,
  "average_transaction": 2000.0,
  "largest_transaction": 10000.0,
  "smallest_transaction": 200.0,
  "most_used_category": "Office Supplies",
  "most_used_payment_mode": "upi",
  "category_distribution": {
    "Office Supplies": 3,
    "Travel": 2
  },
  "payment_mode_distribution": {
    "upi": 4,
    "bank_transfer": 3
  },
  "monthly_summary": [],
  "income_vs_expense": {
    "income": 20000.0,
    "expense": 5000.0
  }
}
```

### GET `/api/v1/wallet/categories`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
[
  {
    "name": "Office Supplies",
    "count": 3
  }
]
```

### GET `/api/v1/wallet/payment-modes`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
[
  {
    "id": "cash",
    "name": "Cash",
    "icon": "money"
  },
  {
    "id": "bank_transfer",
    "name": "Bank Transfer",
    "icon": "bank"
  },
  {
    "id": "upi",
    "name": "UPI",
    "icon": "mobile"
  }
]
```

### GET `/api/v1/wallet/trends?months=6`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "months": 6,
  "series": [
    {
      "month": "2026-05",
      "income": 20000.0,
      "expense": 5000.0,
      "net": 15000.0,
      "count": 10
    }
  ]
}
```

### POST `/api/v1/wallet/transactions/bulk`

**Input JSON**
```json
[
  {
    "transaction_type": "IN",
    "amount": 5000.0,
    "executive_id": 1,
    "description": "Bonus",
    "category": "Income",
    "payment_mode": "bank_transfer"
  },
  {
    "transaction_type": "OUT",
    "amount": 800.0,
    "executive_id": 1,
    "description": "Taxi",
    "category": "Travel",
    "payment_mode": "upi"
  }
]
```

**Output JSON (200)**
```json
[
  {
    "id": "f4c9f8c2-a7b4-4525-9257-2a2c3c532571",
    "company_id": 2,
    "transaction_type": "IN",
    "amount": 5000.0,
    "balance_before": 15000.0,
    "balance_after": 20000.0,
    "description": "Bonus",
    "transaction_date": "2026-05-08T18:52:00.000000",
    "category": "Income",
    "payment_mode": "bank_transfer",
    "status": "COMPLETED",
    "bill_id": null,
    "executive_id": 1,
    "branch_id": null
  }
]
```

### GET `/api/v1/wallet/daily-summary?start_date=2026-05-01&end_date=2026-05-08`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
[
  {
    "date": "2026-05-08",
    "income": 10000.0,
    "expense": 2500.0,
    "net": 7500.0,
    "count": 3
  }
]
```

### GET `/api/v1/wallet/recent?limit=5`

**Input JSON**
```json
{}
```

**Output JSON (200)**  
(array of wallet transaction objects)

### POST `/api/v1/wallet/reconcile`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "success": true,
  "message": "Wallet reconciled successfully",
  "updated_transactions": 10
}
```

### GET `/api/v1/wallet/export?format=json`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "transactions": [
    {
      "id": "d5f0e6a2-5372-4d95-8e1f-a5ce5a5e1897",
      "transaction_type": "IN",
      "amount": 10000.0
    }
  ]
}
```

### GET `/api/v1/wallet/export?format=csv`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
{
  "csv_data": "Date,Type,Amount,Balance Before,Balance After,Category,Payment Mode,Description\n2026-05-08,IN,10000.0,5000.0,15000.0,Salary,bank_transfer,Monthly income\n"
}
```

---

## 7) Dashboard API

Base path: `/api/v1/dashboard`

### GET `/api/v1/dashboard/summary`

**Input JSON**
```json
{}
```

**Output JSON (200)**  
(Shape from production; empty database returns zeros.)

```json
{
  "total_in": 20000.0,
  "total_out": 5000.0,
  "wallet_balance": 15000.0,
  "total_bills": 12
}
```

**Output JSON (200)** — empty database example

```json
{
  "total_in": 0,
  "total_out": 0,
  "wallet_balance": 0,
  "total_bills": 0
}
```

### GET `/api/v1/dashboard/recent-transactions?limit=10`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
[
  {
    "id": "d5f0e6a2-5372-4d95-8e1f-a5ce5a5e1897",
    "transaction_type": "IN",
    "amount": 10000.0,
    "balance_before": 5000.0,
    "balance_after": 15000.0,
    "description": "Monthly income",
    "transaction_date": "2026-05-08T18:50:00.000000",
    "category": "Salary",
    "payment_mode": "bank_transfer",
    "status": "COMPLETED"
  }
]
```

### GET `/api/v1/dashboard/category-breakdown`

**Input JSON**
```json
{}
```

**Output JSON (200)**
```json
[
  {
    "tag_id": 1,
    "custom_tag": null,
    "total": 4500.0,
    "count": 3
  }
]
```

When there are no matching bills, the API returns `[]`.

---

## 8) Standard Error Response Format

Most errors follow the global handler structure:

```json
{
  "success": false,
  "error": {
    "code": 400,
    "message": "Validation Error",
    "details": [
      {
        "field": "body.total_amount",
        "message": "Input should be greater than 0",
        "type": "greater_than"
      }
    ],
    "timestamp": "2026-05-08T18:55:00.000000"
  }
}
```

