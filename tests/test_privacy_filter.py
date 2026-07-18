from declutter.privacy_filter import is_sensitive


def test_flags_ssn_like_pattern():
    assert is_sensitive("123-45-6789_scan.pdf") is True


def test_flags_financial_keywords():
    assert is_sensitive("2024_Tax_Return.pdf") is True
    assert is_sensitive("bank_statement_march.pdf") is True


def test_flags_medical_keywords():
    assert is_sensitive("medical_records_jan.pdf") is True
    assert is_sensitive("prescription_refill.pdf") is True


def test_flags_legal_keywords():
    assert is_sensitive("divorce_decree_final.docx") is True
    assert is_sensitive("passport_scan.jpg") is True


def test_does_not_flag_ordinary_filenames():
    assert is_sensitive("vacation_photo_2024.jpg") is False
    assert is_sensitive("project_notes.txt") is False
    assert is_sensitive("IMG_1023.jpg") is False


def test_case_insensitive():
    assert is_sensitive("TAX_RETURN_2024.PDF") is True
