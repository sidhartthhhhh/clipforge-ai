"""Enforce security policy against a complete Trivy or pip-audit report."""

import argparse
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path


def load_json(path: Path):
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def is_excepted(vulnerability, exceptions, image, target):
    for exception in exceptions:
        if exception.get("cve") != vulnerability.get("VulnerabilityID"):
            continue

        if exception.get("image") != image:
            continue

        if exception.get("package") != vulnerability.get("PkgName"):
            continue

        if exception.get("installed_version") != vulnerability.get("InstalledVersion"):
            continue

        if exception.get("target") != target:
            continue

        if not all(
            exception.get(field) for field in ("approved_by", "reason", "mitigation", "expires")
        ):
            continue

        expiry = date.fromisoformat(exception["expires"])

        if expiry <= date.today():
            continue

        return True

    return False


def evaluate(report, exceptions, image):
    if not isinstance(report, dict) or report.get("SchemaVersion") != 2:
        raise ValueError("Invalid or unsupported Trivy report")

    results = report.get("Results")

    if not isinstance(results, list) or not results:
        raise ValueError("Missing or empty Trivy scan results")

    counts = Counter()
    blocked = []
    accepted = []
    secret_count = 0

    for result in results:
        target = result.get("Target", "")

        secrets = result.get("Secrets") or []
        secret_count += len(secrets)

        for vulnerability in result.get("Vulnerabilities") or []:
            severity = vulnerability.get("Severity", "UNKNOWN").upper()
            counts[severity] += 1

            fixable = bool((vulnerability.get("FixedVersion") or "").strip())

            must_block = severity == "CRITICAL" or (severity == "HIGH" and fixable)

            if not must_block:
                continue

            finding = {
                "cve": vulnerability.get("VulnerabilityID"),
                "package": vulnerability.get("PkgName"),
                "severity": severity,
                "installed": vulnerability.get("InstalledVersion"),
                "fixed": vulnerability.get("FixedVersion"),
                "target": target,
            }

            if not fixable and is_excepted(vulnerability, exceptions, image, target):
                accepted.append(finding)
            else:
                blocked.append(finding)

    return {
        "image": image,
        "severity_counts": dict(counts),
        "total_vulnerabilities": sum(counts.values()),
        "secret_count": secret_count,
        "blocking_findings": blocked,
        "accepted_findings": accepted,
        "passed": not blocked and secret_count == 0,
    }


def evaluate_dependencies(report, exceptions, lockfile):
    """Block every known vulnerability unless it has no fix and an exact, current exception."""
    dependencies = report.get("dependencies") if isinstance(report, dict) else None

    if not isinstance(dependencies, list) or not dependencies:
        raise ValueError("Missing or empty pip-audit results")

    blocked = []
    accepted = []

    for dependency in dependencies:
        for vulnerability in dependency.get("vulns") or []:
            finding = {
                "cve": vulnerability["id"],
                "package": dependency["name"],
                "installed": dependency["version"],
                "fixed": ", ".join(vulnerability.get("fix_versions") or []),
                "target": lockfile,
            }
            described = {
                "VulnerabilityID": finding["cve"],
                "PkgName": finding["package"],
                "InstalledVersion": finding["installed"],
            }

            if not finding["fixed"] and is_excepted(
                described, exceptions, "python-dependencies", lockfile
            ):
                accepted.append(finding)
            else:
                blocked.append(finding)

    return {
        "total_vulnerabilities": len(blocked) + len(accepted),
        "blocking_findings": blocked,
        "accepted_findings": accepted,
        "passed": not blocked,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--exceptions", required=True, type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--image", help="image name of a Trivy report")
    source.add_argument("--lockfile", help="lockfile of a pip-audit report")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    try:
        report = load_json(args.report)
        exceptions = load_json(args.exceptions)

        if not isinstance(exceptions, list):
            raise ValueError("Exceptions must be a JSON list")

        if args.lockfile:
            summary = evaluate_dependencies(report, exceptions, args.lockfile)
        else:
            summary = evaluate(report, exceptions, args.image)

        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(summary, indent=2),
            encoding="utf-8",
        )

        print(json.dumps(summary, indent=2))

        if not summary["passed"]:
            print("Security policy: FAIL", file=sys.stderr)
            return 1

        print("Security policy: PASS")
        return 0

    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        print(f"Security gate error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
