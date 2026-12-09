"""Write the security badges (SVG files) from the Trivy report of the CI (SAF-33, prototype).

Usage: make_badges.py REPORT_DIR OUTPUT_DIR GATES_STATE

REPORT_DIR holds the trivy-*.json report. GATES_STATE is "passing" or "failing".
The files are plain SVG written with the standard library only: no third-party
service and no network access.
"""

import glob
import json
import sys
from html import escape
from pathlib import Path

SEVERITIES = ("critical", "high", "medium", "low")

# Colours of the usual flat badges.
GREEN = "#4c1"
YELLOWGREEN = "#a4a61d"
YELLOW = "#dfb317"
ORANGE = "#fe7d37"
RED = "#e05d44"
GREY = "#555"

# A count of this severity turns the badge to this colour; zero is green.
SEVERITY_COLOUR = {"critical": RED, "high": ORANGE, "medium": YELLOW, "low": YELLOWGREEN}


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
    return {severity: sum(1 for level in found.values() if level == severity) for severity in SEVERITIES}


def badge(label, message, colour):
    """Return a flat two-part SVG badge. Widths are estimated, not measured."""
    left = 10 + round(6.1 * len(label))
    right = 10 + round(6.1 * len(message))
    width = left + right
    label, message = escape(label), escape(message)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="20" role="img" '
        f'aria-label="{label}: {message}">'
        f"<title>{label}: {message}</title>"
        f'<rect width="{left}" height="20" fill="{GREY}"/>'
        f'<rect x="{left}" width="{right}" height="20" fill="{colour}"/>'
        '<g fill="#fff" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="11">'
        f'<text x="{left / 2}" y="14">{label}</text>'
        f'<text x="{left + right / 2}" y="14">{message}</text>'
        "</g></svg>\n"
    )


def main(argv):
    if len(argv) != 4 or argv[3] not in ("passing", "failing"):
        print(__doc__)
        return 2
    report_dir, output_dir, gates = argv[1], Path(argv[2]), argv[3]
    counts = count_by_severity(report_dir)
    if counts is None:
        print("No Trivy report found: the badges are left as they are.")
        return 1
    output_dir.mkdir(parents=True, exist_ok=True)
    gates_colour = GREEN if gates == "passing" else RED
    (output_dir / "security-ci.svg").write_text(badge("security CI", gates, gates_colour), encoding="utf-8")
    for severity in SEVERITIES:
        colour = SEVERITY_COLOUR[severity] if counts[severity] else GREEN
        (output_dir / f"cve-{severity}.svg").write_text(
            badge(severity, str(counts[severity]), colour), encoding="utf-8"
        )
    print("Badges written:", ", ".join(f"{name} {value}" for name, value in counts.items()), "|", gates)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
