"""
CLI Entry Point for VirusTotal Endpoint & Exposure Analysis.
"""

from __future__ import annotations

import argparse
import logging
import shutil
import subprocess
import sys
from pathlib import Path

# Support running as a standalone script or module
if __package__ is None or __package__ == '':
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from virustotal_exposure.analyzer import ExposureAnalyzer
    from virustotal_exposure.models import NormalizedEndpoint
    from virustotal_exposure.normalizer import EndpointNormalizer
    from virustotal_exposure.prioritizer import Prioritizer
    from virustotal_exposure.prober import HTTPProber
    from virustotal_exposure.reporter import ReportGenerator
else:
    from .analyzer import ExposureAnalyzer
    from .models import NormalizedEndpoint
    from .normalizer import EndpointNormalizer
    from .prioritizer import Prioritizer
    from .prober import HTTPProber
    from .reporter import ReportGenerator

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger("vt_exposure")


def check_tool(cmd_name: str) -> str | None:
    """Check if a CLI tool is available."""
    if cmd_name == "virustotal":
        p = Path("/home/OFFA/.local/bin/virustotal")
        if p.exists():
            return str(p)
    elif cmd_name == "virustotal2":
        p = Path("/home/OFFA/.local/bin/virustotal2")
        if p.exists():
            return str(p)
    elif cmd_name == "httpx":
        p = Path("/home/OFFA/Tools/httpx")
        if p.exists():
            return str(p)
    return shutil.which(cmd_name)


def run_virustotal(target_input: str, is_ip_mode: bool = False) -> str:
    """Run virustotal or virustotal2 against input targets."""
    tool_name = "virustotal2" if is_ip_mode else "virustotal"
    tool_path = check_tool(tool_name)

    if not tool_path:
        logger.warning(f"Dependency '{tool_name}' NOT found on system. Skipping active VirusTotal query step.")
        return ""

    logger.info(f"Executing '{tool_name}' on input '{target_input}'...")
    try:
        res = subprocess.run([tool_path, target_input], capture_output=True, text=True, timeout=120)
        return res.stdout
    except Exception as e:
        logger.error(f"Error executing {tool_name}: {e}")
        return ""


def main():
    parser = argparse.ArgumentParser(description="VirusTotal Endpoint & Exposure Analysis Tool")
    parser.add_argument("--input", required=True, help="Input domain, IP, or file (e.g. subdomain.txt, all-IP-range.txt, example.com)")
    parser.add_argument("--output-dir", default="results", help="Output directory (default: results)")
    parser.add_argument("--ip-mode", action="store_true", help="Use virustotal2 for IP range mode")

    args = parser.parse_args()

    input_target = args.input
    input_path = Path(input_target)

    raw_lines = []
    normalizer = EndpointNormalizer()
    reporter = ReportGenerator(output_dir=args.output_dir)

    # 1. Input processing
    if input_path.exists() and input_path.is_file():
        logger.info(f"Reading input targets from file: {input_path}")
        file_content = input_path.read_text(encoding="utf-8", errors="ignore")
        # Run VT on the file if VT tool exists
        vt_output = run_virustotal(str(input_path), is_ip_mode=args.ip_mode)
        combined_text = file_content + "\n" + vt_output
        reporter.save_raw_virustotal(combined_text)

        for line in combined_text.splitlines():
            eps = normalizer.normalize_line(line)
            raw_lines.extend(eps)
    else:
        logger.info(f"Input treated as single target domain/IP: {input_target}")
        vt_output = run_virustotal(input_target, is_ip_mode=args.ip_mode)
        combined_text = input_target + "\n" + vt_output
        reporter.save_raw_virustotal(combined_text)

        for line in combined_text.splitlines():
            eps = normalizer.normalize_line(line)
            raw_lines.extend(eps)

    # 2. Deduplication
    endpoints = normalizer.deduplicate(raw_lines)
    logger.info(f"Normalized and deduplicated into {len(endpoints)} unique endpoints.")

    if not endpoints:
        logger.warning("No endpoints discovered to probe.")
        sys.exit(0)

    # 3. Safe HTTP Probing
    prober = HTTPProber()
    probes = prober.probe_batch(endpoints)

    # 4. Exposure Analysis & Scoring
    analyzer = ExposureAnalyzer()
    prioritizer = Prioritizer()

    scored_list = []
    for probe in probes:
        exposures = analyzer.analyze_probe(probe)
        scored_item = prioritizer.score_endpoint(probe.endpoint, probe, exposures)
        scored_list.append(scored_item)

    findings = prioritizer.generate_findings(scored_list)

    # 5. Report Generation
    reporter.save_endpoints(scored_list)
    reporter.save_analysis(scored_list, findings)
    summary_md = reporter.generate_summary_report(scored_list, findings)

    print("\n" + summary_md)


if __name__ == "__main__":
    main()
