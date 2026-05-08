-- migrations/init_db.sql

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Enum types
CREATE TYPE transaction_type AS ENUM ('IN', 'OUT');
CREATE TYPE bill_status AS ENUM ('PENDING', 'APPROVED', 'REJECTED');
CREATE TYPE file_type AS ENUM ('JPG', 'PNG', 'PDF');
CREATE TYPE tag_source AS ENUM ('PREDEFINED', 'USER_CREATED', 'OCR_GENERATED');

-- Companies table (if not exists from main system)
CREATE TABLE IF NOT EXISTS companies (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    status VARCHAR(50) DEFAULT 'ACTIVE',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Branches table
CREATE TABLE IF NOT EXISTS branches (
    id SERIAL PRIMARY KEY,
    company_id INTEGER REFERENCES companies(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    code VARCHAR(50),
    address TEXT,
    status VARCHAR(50) DEFAULT 'ACTIVE',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Executives table
CREATE TABLE IF NOT EXISTS executives (
    id SERIAL PRIMARY KEY,
    company_id INTEGER REFERENCES companies(id) ON DELETE CASCADE,
    branch_id INTEGER REFERENCES branches(id) ON DELETE SET NULL,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE,
    phone VARCHAR(20),
    employee_code VARCHAR(50),
    designation VARCHAR(100),
    status VARCHAR(50) DEFAULT 'ACTIVE',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Tags/Categories table
CREATE TABLE IF NOT EXISTS tags (
    id SERIAL PRIMARY KEY,
    company_id INTEGER REFERENCES companies(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    source tag_source DEFAULT 'PREDEFINED',
    created_by_executive_id INTEGER REFERENCES executives(id),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(company_id, name)
);

-- Bills/Expenses table
CREATE TABLE IF NOT EXISTS bills (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    branch_id INTEGER REFERENCES branches(id) ON DELETE SET NULL,
    executive_id INTEGER NOT NULL REFERENCES executives(id) ON DELETE CASCADE,
    
    -- Bill Details
    bill_name VARCHAR(500) NOT NULL,
    bill_number VARCHAR(100),
    total_amount DECIMAL(15, 2) NOT NULL DEFAULT 0.00,
    subtotal DECIMAL(15, 2) DEFAULT 0.00,
    tax_amount DECIMAL(15, 2) DEFAULT 0.00,
    discount_amount DECIMAL(15, 2) DEFAULT 0.00,
    bill_date DATE NOT NULL,
    due_date DATE,
    
    -- Transaction Type
    transaction_type transaction_type NOT NULL DEFAULT 'OUT',
    
    -- Category/Tag
    tag_id INTEGER REFERENCES tags(id) ON DELETE SET NULL,
    custom_tag VARCHAR(255),
    
    -- Status
    status bill_status DEFAULT 'PENDING',
    
    -- Notes
    description TEXT,
    remarks TEXT,
    
    -- Vendor/Supplier Info
    vendor_name VARCHAR(255),
    vendor_gst VARCHAR(50),
    vendor_phone VARCHAR(20),
    vendor_email VARCHAR(255),
    
    -- OCR Metadata
    is_scanned BOOLEAN DEFAULT FALSE,
    ocr_confidence DECIMAL(5, 2),
    ocr_raw_data JSONB,
    
    -- System Fields
    created_by INTEGER REFERENCES executives(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP WITH TIME ZONE
);

-- Bill Attachments table
CREATE TABLE IF NOT EXISTS bill_attachments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    bill_id UUID NOT NULL REFERENCES bills(id) ON DELETE CASCADE,
    file_name VARCHAR(500) NOT NULL,
    file_path TEXT NOT NULL,
    file_type file_type NOT NULL,
    file_size BIGINT,
    mime_type VARCHAR(100),
    is_original BOOLEAN DEFAULT FALSE,
    ocr_processed BOOLEAN DEFAULT FALSE,
    ocr_data JSONB,
    uploaded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Wallet/Transactions table for money flow
CREATE TABLE IF NOT EXISTS wallet_transactions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    branch_id INTEGER REFERENCES branches(id) ON DELETE SET NULL,
    executive_id INTEGER REFERENCES executives(id) ON DELETE SET NULL,
    
    transaction_type transaction_type NOT NULL,
    amount DECIMAL(15, 2) NOT NULL,
    balance_before DECIMAL(15, 2) DEFAULT 0.00,
    balance_after DECIMAL(15, 2) DEFAULT 0.00,
    
    -- Reference
    bill_id UUID REFERENCES bills(id) ON DELETE SET NULL,
    reference_number VARCHAR(100),
    description TEXT,
    
    -- Transaction Date
    transaction_date TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Category
    category VARCHAR(100),
    
    -- Payment Details
    payment_mode VARCHAR(50),
    bank_name VARCHAR(255),
    transaction_reference VARCHAR(255),
    
    -- Status
    status VARCHAR(50) DEFAULT 'COMPLETED',
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- OCR Processing Logs
CREATE TABLE IF NOT EXISTS ocr_processing_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    bill_id UUID REFERENCES bills(id) ON DELETE CASCADE,
    attachment_id UUID REFERENCES bill_attachments(id) ON DELETE CASCADE,
    processing_status VARCHAR(50),
    confidence_score DECIMAL(5, 2),
    extracted_data JSONB,
    error_message TEXT,
    processing_time_ms INTEGER,
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Dashboard Summary View
CREATE OR REPLACE VIEW dashboard_summary AS
SELECT 
    b.company_id,
    b.branch_id,
    b.executive_id,
    COUNT(DISTINCT b.id) as total_bills,
    COALESCE(SUM(CASE WHEN b.transaction_type = 'IN' THEN b.total_amount ELSE 0 END), 0) as total_in,
    COALESCE(SUM(CASE WHEN b.transaction_type = 'OUT' THEN b.total_amount ELSE 0 END), 0) as total_out,
    COALESCE(SUM(CASE WHEN b.transaction_type = 'IN' THEN b.total_amount ELSE -b.total_amount END), 0) as wallet_balance,
    COUNT(DISTINCT CASE WHEN b.status = 'PENDING' THEN b.id END) as pending_bills,
    COUNT(DISTINCT CASE WHEN b.status = 'APPROVED' THEN b.id END) as approved_bills,
    COUNT(DISTINCT b.tag_id) as categories_used
FROM bills b
WHERE b.deleted_at IS NULL
GROUP BY b.company_id, b.branch_id, b.executive_id;

-- Indexes for performance
CREATE INDEX idx_bills_company ON bills(company_id);
CREATE INDEX idx_bills_executive ON bills(executive_id);
CREATE INDEX idx_bills_date ON bills(bill_date);
CREATE INDEX idx_bills_status ON bills(status);
CREATE INDEX idx_bills_transaction_type ON bills(transaction_type);
CREATE INDEX idx_bills_tag ON bills(tag_id);
CREATE INDEX idx_wallet_company ON wallet_transactions(company_id);
CREATE INDEX idx_wallet_date ON wallet_transactions(transaction_date);
CREATE INDEX idx_tags_company ON tags(company_id);
CREATE INDEX idx_attachments_bill ON bill_attachments(bill_id);

-- Insert default company
INSERT INTO companies (id, name) VALUES (2, 'Default Company') ON CONFLICT (id) DO NOTHING;

-- Insert some default tags
INSERT INTO tags (company_id, name, description, source) VALUES 
(2, 'Travel', 'Travel related expenses', 'PREDEFINED'),
(2, 'Food & Dining', 'Food and dining expenses', 'PREDEFINED'),
(2, 'Office Supplies', 'Office supplies and stationery', 'PREDEFINED'),
(2, 'Utilities', 'Utility bills and payments', 'PREDEFINED'),
(2, 'Rent', 'Rent and lease payments', 'PREDEFINED'),
(2, 'Salary', 'Salary and wages', 'PREDEFINED'),
(2, 'Marketing', 'Marketing and advertising', 'PREDEFINED'),
(2, 'Maintenance', 'Maintenance and repairs', 'PREDEFINED'),
(2, 'Software', 'Software and subscriptions', 'PREDEFINED'),
(2, 'Other', 'Other miscellaneous expenses', 'PREDEFINED')
ON CONFLICT (company_id, name) DO NOTHING;