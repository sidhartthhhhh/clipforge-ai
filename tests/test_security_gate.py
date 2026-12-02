from datetime import date, timedelta

import pytest

from scripts.security_gate import evaluate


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
