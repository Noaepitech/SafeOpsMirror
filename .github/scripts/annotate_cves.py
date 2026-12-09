"""Annotate the Trivy findings in GitHub (SAF-59).

Usage: annotate_cves.py REPORT_DIR REQUIREMENTS TRIVYIGNORE FINDINGS_FILE

Reads the full Trivy JSON report in REPORT_DIR and does two things:
  - prints GitHub workflow commands (::error, ::warning, ::notice) on stdout,
    which GitHub shows on the run page and in the checks of a pull request;
  - writes a Markdown table with every finding (package, version, severity,
    fixed version, status) to FINDINGS_FILE.

Nothing here decides whether the gate passes: the exit code is always 0 and the
thresholds stay in the scan step of sec_ci.yml (SECURITY.md, section 4). The
standard library only, no network.

GitHub shows at most 10 annotations of each level per step, so:
  - critical and high findings that are not accepted: one error each;
  - findings accepted in .trivyignore: one notice each, with their debt entry;
  - medium, low and unknown findings: one warning per package, listing the CVEs.
The table in FINDINGS_FILE has no such limit and lists every finding.
"""

import glob
import json
import re
import sys
from pathlib import Path

DEBT = re.compile(r"\bD-\d{3}\b")
TRIAGE = re.compile(r"\bF-\d{3}\b")
ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "UNKNOWN": 4}


def escape(value):
    """Escape the characters that end a workflow command message."""
    return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def escape_property(value):
    return escape(value).replace(":", "%3A").replace(",", "%2C")


def read_accepted(path):
    """Return {cve: (debt and triage ids, review date)} from the Trivy ignore file."""
    accepted = {}
    if not path.exists():
        return accepted
    lines = path.read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(lines):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        cve, *rest = line.split()
        block = []
        i = index - 1
        while i >= 0 and lines[i].lstrip().startswith("#"):
            block.append(lines[i])
            i -= 1
        text = " ".join(reversed(block))
        debt = DEBT.search(text)
        triage = TRIAGE.search(text)
        expiry = next((word[4:] for word in rest if word.startswith("exp:")), "no date")
        refs = ", ".join(m.group(0) for m in (debt, triage) if m)
        accepted[cve] = (refs or "see .trivyignore", expiry)
    return accepted


def requirement_lines(path):
    """Return {normalized package name: line number} for requirements.txt."""
    lines = {}
    if not path.exists():
        return lines
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        match = re.match(r"\s*([A-Za-z0-9._-]+)", line)
        if match and not line.lstrip().startswith("#"):
            lines.setdefault(re.sub(r"[-_.]+", "-", match.group(1)).lower(), number)
    return lines


def read_findings(report_dir):
    reports = sorted(glob.glob(str(Path(report_dir) / "trivy-*.json")))
    if not reports:
        return None
    with open(reports[-1], encoding="utf-8") as handle:
        data = json.load(handle)
    found = {}
    for result in data.get("Results", []):
        for vuln in result.get("Vulnerabilities") or []:
            key = (vuln["VulnerabilityID"], vuln["PkgName"], vuln["InstalledVersion"])
            found[key] = {
                "id": key[0],
                "package": key[1],
                "version": key[2],
                "severity": vuln.get("Severity", "UNKNOWN"),
                "fixed": vuln.get("FixedVersion") or "no fix published",
                "title": vuln.get("Title", ""),
            }
    return sorted(found.values(), key=lambda f: (ORDER.get(f["severity"], 9), f["package"], f["id"]))


def main(argv):
    if len(argv) != 5:
        print(__doc__)
        return 2
    report_dir, requirements, ignore, findings_file = argv[1], Path(argv[2]), Path(argv[3]), Path(argv[4])
    findings = read_findings(report_dir)
    if findings is None:
        print("::warning title=CVE annotations::No Trivy report found: nothing to annotate.")
        return 0
    accepted = read_accepted(ignore)
    where = requirement_lines(requirements)
    name = requirements.as_posix()

    def location(finding):
        line = where.get(re.sub(r"[-_.]+", "-", finding["package"]).lower())
        return f"file={escape_property(name)}" + (f",line={line}" if line else "")

    rows = []
    grouped = {}
    for f in findings:
        what = f"{f['id']} in {f['package']} {f['version']} ({f['severity'].lower()}), fixed in {f['fixed']}"
        if f["id"] in accepted:
            refs, review = accepted[f["id"]]
            status = f"accepted ({refs}, review {review})"
            print(f"::notice title={escape_property('Accepted CVE')},{location(f)}::{escape(what + '. Accepted in .trivyignore: ' + refs + ', review ' + review + '.')}")
        elif f["severity"] in ("CRITICAL", "HIGH"):
            status = "blocks the gate"
            print(f"::error title={escape_property('CVE ' + f['id'])},{location(f)}::{escape(what + '. ' + f['title'])}")
        else:
            status = "reported, not blocking"
            grouped.setdefault((f["package"], f["version"]), []).append(f)
        rows.append(f"| {f['severity'].capitalize()} | `{f['id']}` | {f['package']} {f['version']} | {f['fixed']} | {status} |")

    for (package, version), items in sorted(grouped.items()):
        listing = "; ".join(f"{i['id']} ({i['severity'].lower()}, fixed in {i['fixed']})" for i in items)
        message = f"{len(items)} non-blocking finding(s) in {package} {version}: {listing}"
        print(f"::warning title={escape_property('CVEs in ' + package)},{location(items[0])}::{escape(message)}")

    table = ["<details><summary>All findings (package, version, fixed version, status)</summary>", "",
             "| Severity | CVE | Package | Fixed in | Status |", "| --- | --- | --- | --- | --- |", *rows, "", "</details>", ""]
    findings_file.write_text("\n".join(table), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
