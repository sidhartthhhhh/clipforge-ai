from datetime import date, timedelta

import pytest

from scripts.security_gate import evaluate, evaluate_dependencies


def make_report(severity, fixed_version="", secrets=None):
    return {
        "SchemaVersion": 2,
        "Results": [
            {
                "Target": "test-target",
                "Vulnerabilities": [
                    {
                        "VulnerabilityID": "CVE-TEST-001",
                        "PkgName": "test-package",
                        "Severity": severity,
                        "InstalledVersion": "1.0",
                        "FixedVersion": fixed_version,
                    }
                ],
                "Secrets": secrets or [],
            }
        ],
    }


@pytest.mark.parametrize(
    ("severity", "fixed_version", "expected"),
    [
        ("CRITICAL", "", False),
        ("CRITICAL", "1.1", False),
        ("HIGH", "1.1", False),
        ("HIGH", "", True),
        ("MEDIUM", "1.1", True),
        ("LOW", "", True),
        ("UNKNOWN", "", True),
    ],
)
def test_severity_policy(severity, fixed_version, expected):
    report = make_report(severity, fixed_version)

    result = evaluate(report, [], "clipforge-backend")

    assert result["passed"] is expected


def make_exception(expiry):
    return {
        "cve": "CVE-TEST-001",
        "image": "clipforge-backend",
        "package": "test-package",
        "installed_version": "1.0",
        "target": "test-target",
        "approved_by": "test-owner",
        "reason": "Synthetic test exception",
        "mitigation": "Synthetic test mitigation",
        "expires": expiry.isoformat(),
    }


def test_valid_exception():
    report = make_report("CRITICAL")
    exception = make_exception(date.today() + timedelta(days=1))

    result = evaluate(report, [exception], "clipforge-backend")

    assert result["passed"]
    assert len(result["accepted_findings"]) == 1


def test_expired_exception():
    report = make_report("CRITICAL")
    exception = make_exception(date.today() - timedelta(days=1))

    result = evaluate(report, [exception], "clipforge-backend")

    assert not result["passed"]


def test_exception_cannot_hide_fixable_critical():
    report = make_report("CRITICAL", "1.1")
    exception = make_exception(date.today() + timedelta(days=1))

    result = evaluate(report, [exception], "clipforge-backend")

    assert not result["passed"]


def test_exception_is_image_specific():
    report = make_report("CRITICAL")
    exception = make_exception(date.today() + timedelta(days=1))

    result = evaluate(report, [exception], "clipforge-frontend")

    assert not result["passed"]


def test_secrets_always_block():
    report = make_report("LOW", secrets=[{"RuleID": "test-secret"}])

    result = evaluate(report, [], "clipforge-backend")

    assert not result["passed"]
    assert result["secret_count"] == 1


@pytest.mark.parametrize(
    "report",
    [
        {},
        {"SchemaVersion": 2},
        {"SchemaVersion": 2, "Results": []},
    ],
)
def test_invalid_report_fails(report):
    with pytest.raises(ValueError):
        evaluate(report, [], "clipforge-backend")


def audit(fixes=(), version="1.0"):
    vulnerability = {"id": "CVE-TEST-001", "fix_versions": list(fixes)}
    return {
        "dependencies": [
            {"name": "safe-package", "version": "2.0", "vulns": []},
            {"name": "test-package", "version": version, "vulns": [vulnerability]},
        ]
    }


@pytest.mark.parametrize(
    ("report", "days", "changes", "expected"),
    [
        (audit(), 1, {}, True),
        (audit(), 0, {}, False),
        (audit(fixes=["1.1"]), 1, {}, False),
        (audit(version="1.1"), 1, {}, False),
        (audit(), 1, {"cve": "CVE-TEST-002"}, False),
        (audit(), 1, {"image": "clipforge-backend"}, False),
        (audit(), 1, {"approved_by": ""}, False),
    ],
)
def test_dependency_exceptions_are_exact_and_temporary(report, days, changes, expected):
    exception = make_exception(date.today() + timedelta(days=days))
    exception |= {"image": "python-dependencies", "target": "uv.lock", **changes}

    result = evaluate_dependencies(report, [exception], "uv.lock")

    assert result["passed"] is expected
    assert result["total_vulnerabilities"] == 1


@pytest.mark.parametrize("report", [{}, [], {"dependencies": []}])
def test_missing_dependency_results_are_an_error(report):
    with pytest.raises(ValueError):
        evaluate_dependencies(report, [], "uv.lock")
