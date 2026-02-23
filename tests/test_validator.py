from scriptedllm.core.validator import OutputValidator


KB = {
    "products": [
        {"id": "SKU001", "name": "Laptop", "price": 89990, "forbidden_claims": ["best in class"]},
    ],
}


def test_valid_response():
    validator = OutputValidator()
    result = validator.validate("The Laptop costs 89990.", KB, "product")
    assert result.valid


def test_wrong_price():
    validator = OutputValidator()
    result = validator.validate("The Laptop costs 79990 right now.", KB, "product")
    assert not result.valid
    assert any("79990" in v for v in result.violations)


def test_forbidden_claim():
    validator = OutputValidator()
    result = validator.validate("This is the best in class laptop.", KB, "product")
    assert not result.valid
    assert any("Forbidden" in v for v in result.violations)


def test_no_numbers_is_valid():
    validator = OutputValidator()
    result = validator.validate("We have great laptops available.", KB, "product")
    assert result.valid
