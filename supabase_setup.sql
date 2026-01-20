-- =============================================================================
-- Supabase Schema Setup
-- =============================================================================
-- Run this in your Supabase SQL Editor to create the patients table.
-- Go to: Supabase Dashboard > SQL Editor > New Query > Paste & Run

-- Create patients table
CREATE TABLE IF NOT EXISTS patients (
    patient_id VARCHAR(50) PRIMARY KEY,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    date_of_birth DATE,
    gender VARCHAR(10),
    medical_record_number VARCHAR(50) UNIQUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for search performance
CREATE INDEX IF NOT EXISTS idx_patients_first_name ON patients (LOWER(first_name));
CREATE INDEX IF NOT EXISTS idx_patients_last_name ON patients (LOWER(last_name));

-- Insert sample patient data
INSERT INTO patients (patient_id, first_name, last_name, date_of_birth, gender, medical_record_number)
VALUES
    ('P001', 'John', 'Smith', '1985-03-15', 'Male', 'MRN-2024-001'),
    ('P002', 'Jane', 'Doe', '1990-07-22', 'Female', 'MRN-2024-002'),
    ('P003', 'Robert', 'Johnson', '1978-11-08', 'Male', 'MRN-2024-003'),
    ('P004', 'Emily', 'Williams', '1995-01-30', 'Female', 'MRN-2024-004'),
    ('P005', 'Michael', 'Brown', '1982-06-12', 'Male', 'MRN-2024-005'),
    ('P006', 'Sarah', 'Davis', '1988-09-25', 'Female', 'MRN-2024-006'),
    ('P007', 'David', 'Miller', '1975-04-18', 'Male', 'MRN-2024-007'),
    ('P008', 'Jennifer', 'Wilson', '1992-12-03', 'Female', 'MRN-2024-008'),
    ('P009', 'James', 'Moore', '1980-08-27', 'Male', 'MRN-2024-009'),
    ('P010', 'Lisa', 'Taylor', '1987-02-14', 'Female', 'MRN-2024-010')
ON CONFLICT (patient_id) DO NOTHING;

-- Verify data was inserted
SELECT COUNT(*) as patient_count FROM patients;
