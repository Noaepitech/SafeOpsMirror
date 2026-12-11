"""Write the data of the security badges (JSON files for shields.io) from the Trivy report (SAF-33).

Usage: make_badges.py REPORT_DIR OUTPUT_DIR GATES_STATE

REPORT_DIR holds the trivy-*.json report. GATES_STATE is "passing" or "failing".
Three files are written, in the "endpoint" format of shields.io:
security-ci.json, critical.json and high.json. The standard library only, and no
network access: shields.io reads the files later, from the badges branch.
"""

import glob
import json
import sys
from pathlib import Path

GREEN = "2da44e"
ORANGE = "e16f24"
RED = "d1242f"


def count_by_severity(report_dir):
    """Count the unique findings (id, package, version) of the latest report by severity."""
    reports = sorted(glob.glob(str(Path(report_dir) / "trivy-*.json")))
    if not reports:
        return None
    with open(reports[-1], encoding="utf-8") as handle:
        data = json.load(handle)
    found = {}
    for result in data.get("Results", []):
        for vuln in result.get("Vulnerabilities") or []:
            key = (vuln["VulnerabilityID"], vuln["PkgName"], vuln["InstalledVersion"])
            found[key] = vuln.get("Severity", "UNKNOWN").lower()
    return {level: sum(1 for value in found.values() if value == level) for level in ("critical", "high")}


def endpoint(label, message, colour):
    """Return the JSON of a shields.io endpoint badge."""
    return json.dumps({"schemaVersion": 1, "label": label, "message": message, "color": colour}) + "\n"


def main(argv):
    if len(argv) != 4 or argv[3] not in ("passing", "failing"):
        print(__doc__)
        return 2
    report_dir, output_dir, gates = argv[1], Path(argv[2]), argv[3]
    counts = count_by_severity(report_dir)
    if counts is None:
        print("No Trivy report found: no badge written.")
        return 1
    output_dir.mkdir(parents=True, exist_ok=True)
    files = {
        "security-ci.json": endpoint("SECURITY CI", gates.upper(), GREEN if gates == "passing" else RED),
        "critical.json": endpoint("CRITICAL", str(counts["critical"]), RED if counts["critical"] else GREEN),
        "high.json": endpoint("HIGH", str(counts["high"]), ORANGE if counts["high"] else GREEN),
    }
    for name, content in files.items():
        (output_dir / name).write_text(content, encoding="utf-8")
    print("Badges written:", counts, "|", gates)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
