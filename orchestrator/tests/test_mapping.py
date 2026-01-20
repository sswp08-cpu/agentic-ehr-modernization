"""
Unit tests for FHIR mapping logic.
"""

import pytest
from orchestrator.mapping import (
    map_gender,
    map_birth_date,
    map_patient_to_fhir,
    MappingError,
)


class TestMapGender:
    """Tests for gender mapping."""
    
    def test_male_uppercase(self):
        assert map_gender("M") == "male"
    
    def test_male_lowercase(self):
        assert map_gender("m") == "male"
    
    def test_male_full(self):
        assert map_gender("Male") == "male"
    
    def test_female_uppercase(self):
        assert map_gender("F") == "female"
    
    def test_female_lowercase(self):
        assert map_gender("f") == "female"
    
    def test_female_full(self):
        assert map_gender("Female") == "female"
    
    def test_other(self):
        assert map_gender("O") == "other"
    
    def test_unknown_value(self):
        assert map_gender("X") == "unknown"
    
    def test_none(self):
        assert map_gender(None) == "unknown"
    
    def test_empty_string(self):
        assert map_gender("") == "unknown"
    
    def test_whitespace(self):
        assert map_gender("  Male  ") == "male"


class TestMapBirthDate:
    """Tests for birth date mapping."""
    
    def test_valid_date(self):
        assert map_birth_date("1985-03-15") == "1985-03-15"
    
    def test_iso_datetime(self):
        assert map_birth_date("1985-03-15T00:00:00") == "1985-03-15"
    
    def test_none(self):
        assert map_birth_date(None) is None
    
    def test_empty(self):
        assert map_birth_date("") is None
    
    def test_invalid_format(self):
        assert map_birth_date("03/15/1985") is None
    
    def test_invalid_date(self):
        # February 30 doesn't exist
        assert map_birth_date("1985-02-30") is None


class TestMapPatientToFHIR:
    """Tests for full patient mapping."""
    
    def test_complete_patient(self):
        raw_data = {
            "patient_id": "P001",
            "first_name": "John",
            "last_name": "Smith",
            "gender": "Male",
            "date_of_birth": "1985-03-15",
            "medical_record_number": "MRN-2024-001",
        }
        
        result = map_patient_to_fhir(raw_data)
        
        assert result["resourceType"] == "Patient"
        assert result["id"] == "P001"
        assert result["gender"] == "male"
        assert result["birthDate"] == "1985-03-15"
        assert result["name"][0]["family"] == "Smith"
        assert result["name"][0]["given"] == ["John"]
        assert len(result["identifier"]) == 1
        assert result["identifier"][0]["value"] == "MRN-2024-001"
    
    def test_minimal_patient(self):
        raw_data = {
            "patient_id": "P002",
            "first_name": "Jane",
            "last_name": "",
        }
        
        result = map_patient_to_fhir(raw_data)
        
        assert result["resourceType"] == "Patient"
        assert result["id"] == "P002"
        assert result["name"][0]["given"] == ["Jane"]
    
    def test_missing_patient_id(self):
        raw_data = {"first_name": "John", "last_name": "Doe"}
        
        with pytest.raises(MappingError, match="patient_id is required"):
            map_patient_to_fhir(raw_data)
    
    def test_missing_name(self):
        raw_data = {"patient_id": "P003"}
        
        with pytest.raises(MappingError, match="name component is required"):
            map_patient_to_fhir(raw_data)
    
    def test_empty_data(self):
        with pytest.raises(MappingError, match="No raw data"):
            map_patient_to_fhir({})
    
    def test_none_data(self):
        with pytest.raises(MappingError, match="No raw data"):
            map_patient_to_fhir(None)
