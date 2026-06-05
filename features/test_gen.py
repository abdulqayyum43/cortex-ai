"""Automated test generator — unit, integration, edge cases, property-based tests."""
import re
from models import TestGenRequest, TestGenResponse
from features.ai_base import ask

SYSTEM = """You are an expert software testing engineer specializing in comprehensive test suites.
Generate production-quality tests including:
- Unit tests for every public function/method with clear Arrange-Act-Assert structure
- Edge cases: empty inputs, None/null, zero, negative numbers, max values, unicode
- Error/exception handling: invalid inputs, network failures, permission errors
- Boundary conditions: off-by-one, type coercion, overflow
- Integration tests for component interactions where appropriate
- Fixtures, mocks, and stubs for external dependencies
- Parametrized tests for multiple input scenarios

Write tests that ACTUALLY WORK — no placeholder logic, no "# TODO: implement".
Return ONLY the test code, no explanations, no markdown fences."""

FRAMEWORK_HINTS = {
    "pytest": "Use pytest fixtures, parametrize with @pytest.mark.parametrize, mock with unittest.mock.patch.",
    "jest": "Use describe/it/expect, jest.fn() for mocks, beforeEach/afterEach for setup.",
    "mocha": "Use describe/it, sinon for stubs, chai for assertions.",
    "unittest": "Use unittest.TestCase subclasses, setUp/tearDown, self.assert* methods.",
    "cargo": "Use #[cfg(test)] mod tests, #[test] attribute, assert_eq!/assert_ne!.",
    "go": "Use testing.T, t.Run for subtests, testify/assert for assertions.",
    "rspec": "Use describe/context/it blocks, expect().to matchers, let/before hooks.",
}


def generate_tests(req: TestGenRequest) -> TestGenResponse:
    framework_hint = FRAMEWORK_HINTS.get(req.framework, f"Use {req.framework} testing conventions.")

    user = f"""Language: {req.language}
Framework: {req.framework}
{framework_hint}
Coverage target: {req.coverage_target}%

Code to test:
```{req.language}
{req.code}
```

Generate comprehensive {req.framework} tests achieving ~{req.coverage_target}% coverage.
Include tests for: happy paths, edge cases, error conditions, boundary values.
Every test must have a clear name describing what it tests."""

    tests = ask(SYSTEM, user, max_tokens=7000)

    # Strip markdown fences if model wraps output
    fenced = re.search(r'```(?:\w+)?\n(.*?)```', tests, re.DOTALL)
    if fenced:
        tests = fenced.group(1).strip()

    # Count tests across common frameworks
    patterns = [
        r'\bdef test_\w+',           # pytest / unittest
        r'\bit\(["\']',              # jest / mocha
        r'#\[test\]',                # rust
        r'\bfunc Test\w+\(',         # go
        r'\bit ["\']',               # rspec
        r'@Test\b',                  # junit
    ]
    test_count = sum(len(re.findall(p, tests)) for p in patterns)

    return TestGenResponse(
        tests=tests,
        test_count=max(test_count, 1),
        estimated_coverage=req.coverage_target,
        framework=req.framework,
    )
