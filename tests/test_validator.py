from scriptedllm.core.validator import OutputValidator


KB = {
    "products": [
        {"id": "SKU001", "name": "Laptop", "price": 89990, "forbidden_claims": ["best in class"]},
    ],
    "delivery": {"standard": "3-7 days", "free_from": 5000, "express_price": 500},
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


def test_delivery_numbers_are_valid():
    validator = OutputValidator()
    result = validator.validate("Free delivery for orders over 5000.", KB, "delivery")
    assert result.valid


def test_short_numbers_ignored():
    validator = OutputValidator()
    result = validator.validate("We have 3 laptops and 16GB RAM.", KB, "product")
    assert result.valid
