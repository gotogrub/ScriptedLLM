from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ValidationResult:
    valid: bool
    response: str
    violations: list[str] = field(default_factory=list)


class OutputValidator:
    def __init__(self, constraints: list[str] | None = None):
        self.constraints = constraints or []

    def validate(
        self,
        response: str,
        knowledge_base: dict,
        current_state: str,
        allowed_facts: list[str] | None = None,
    ) -> ValidationResult:
        violations = []

        violations.extend(self._check_prices(response, knowledge_base))
        violations.extend(self._check_forbidden_claims(response, knowledge_base))

        if violations:
            return ValidationResult(valid=False, response="", violations=violations)

        return ValidationResult(valid=True, response=response)

    def _check_prices(self, response: str, kb: dict) -> list[str]:
        """
        flag any number in the response that looks like a price but doesn't match the KB
        looks stupid, but works
        """
        import re

        violations = []
        kb_numbers = set()
        for product in kb.get("products", []):
            if "price" in product:
                kb_numbers.add(str(product["price"]))
        for key, val in kb.get("delivery", {}).items():
            for n in re.findall(r"\d+", str(val)):
                kb_numbers.add(n)

        numbers = re.findall(r"\b\d{4,}\b", response)
        for num in numbers:
            if num not in kb_numbers:
                violations.append(f"Price-like number '{num}' not found in knowledge base")

        return violations

    def _check_forbidden_claims(self, response: str, kb: dict) -> list[str]:
        violations = []
        for product in kb.get("products", []):
            for claim in product.get("forbidden_claims", []):
                if isinstance(claim, str) and claim.lower() in response.lower():
                    violations.append(f"Forbidden claim detected: '{claim}'")
        return violations
