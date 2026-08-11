"""
Report generator for VirusTotal Endpoint & Exposure Analysis.
"""

from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime
from .models import EndpointScored, SecurityFinding, PriorityLevel


class ReportGenerator:
    """Generates structured outputs in results/ directory."""

    def __init__(self, output_dir: str = "results"):
        self.output_dir = Path(output_dir)
        self._ensure_dirs()

    def _ensure_dirs(self) -> None:
        (self.output_dir / "virustotal").mkdir(parents=True, exist_ok=True)
        (self.output_dir / "endpoints").mkdir(parents=True, exist_ok=True)
        (self.output_dir / "analysis").mkdir(parents=True, exist_ok=True)
        (self.output_dir / "report").mkdir(parents=True, exist_ok=True)

    def save_raw_virustotal(self, raw_content: str) -> None:
        (self.output_dir / "virustotal" / "raw.txt").write_text(raw_content, encoding="utf-8")

    def save_endpoints(self, scored_list: list[EndpointScored]) -> None:
        all_urls = [s.endpoint.url for s in scored_list]
        live_urls = [s.endpoint.url for s in scored_list if s.probe and s.probe.is_live]
        prioritized_lines = [
            f"[{s.priority.value}] (Score: {s.score}) {s.endpoint.url} - Status: {s.probe.status_code if s.probe else 'N/A'} - Title: {s.probe.title if s.probe else ''}"
            for s in scored_list
        ]

        (self.output_dir / "endpoints" / "all.txt").write_text("\n".join(all_urls), encoding="utf-8")
        (self.output_dir / "endpoints" / "live.txt").write_text("\n".join(live_urls), encoding="utf-8")
        (self.output_dir / "endpoints" / "prioritized.txt").write_text("\n".join(prioritized_lines), encoding="utf-8")

    def save_analysis(self, scored_list: list[EndpointScored], findings: list[SecurityFinding]) -> None:
        # Sensitive exposures
        sensitive_lines = []
        tech_lines = []
        interesting_assets = []

        for s in scored_list:
            if s.exposures:
                for exp in s.exposures:
                    sensitive_lines.append(
                        f"URL: {s.endpoint.url} | Type: {exp.pattern_name} | Sensitivity: {exp.sensitivity.value} | Redacted: {exp.redacted_value} | Context: {exp.context_snippet}"
                    )
            if s.probe and s.probe.technologies:
                tech_lines.append(f"{s.endpoint.host}: {', '.join(s.probe.technologies)}")
            if s.priority in (PriorityLevel.CRITICAL_REVIEW, PriorityLevel.HIGH_PRIORITY):
                interesting_assets.append(
                    f"Host: {s.endpoint.host} | Priority: {s.priority.value} | Score: {s.score} | Reasons: {', '.join(s.reasons)}"
                )

        (self.output_dir / "analysis" / "sensitive.txt").write_text("\n".join(sensitive_lines), encoding="utf-8")
        (self.output_dir / "analysis" / "technologies.txt").write_text("\n".join(set(tech_lines)), encoding="utf-8")
        (self.output_dir / "analysis" / "interesting-assets.txt").write_text("\n".join(interesting_assets), encoding="utf-8")

        # Potential findings
        findings_json = [
            {
                "title": f.title,
                "asset": f.asset,
                "url": f.url,
                "category": f.category,
                "evidence": f.evidence,
                "why_it_matters": f.why_it_matters,
                "confidence": f.confidence.value,
                "potential_impact": f.potential_impact,
                "recommended_next_step": f.recommended_next_step,
            }
            for f in findings
        ]
        (self.output_dir / "analysis" / "potential-findings.json").write_text(json.dumps(findings_json, indent=2), encoding="utf-8")

    def generate_summary_report(self, scored_list: list[EndpointScored], findings: list[SecurityFinding]) -> str:
        total_endpoints = len(scored_list)
        live_endpoints = sum(1 for s in scored_list if s.probe and s.probe.is_live)
        unique_hosts = len({s.endpoint.host for s in scored_list})
        high_priority = [s for s in scored_list if s.priority in (PriorityLevel.CRITICAL_REVIEW, PriorityLevel.HIGH_PRIORITY)]

        api_count = sum(1 for s in scored_list if any("api" in t for t in s.tags))
        admin_count = sum(1 for s in scored_list if any("critical_path" in t for t in s.tags))
        debug_count = sum(1 for s in scored_list if any("debug_exposed" in t for t in s.tags))
        exposure_count = sum(len(s.exposures) for s in scored_list)

        lines = [
            "# VirusTotal Endpoint & Exposure Analysis Summary",
            f"Generated At: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "## 1. Reconnaissance Overview",
            f"- Total Endpoints Discovered:  {total_endpoints}",
            f"- Live Endpoints Probed:       {live_endpoints}",
            f"- Unique Hosts:                {unique_hosts}",
            f"- High Priority Hosts:         {len(high_priority)}",
            f"- API Endpoints Identified:    {api_count}",
            f"- Admin / Auth Endpoints:      {admin_count}",
            f"- Debug / Error Endpoints:     {debug_count}",
            f"- Exposed Sensitive Items:     {exposure_count}",
            f"- Potential Findings:          {len(findings)}",
            "",
            "## 2. Top 10 Assets to Investigate",
        ]

        top_10 = sorted(scored_list, key=lambda s: s.score, reverse=True)[:10]

        if top_10:
            for idx, item in enumerate(top_10, 1):
                p = item.probe
                lines.extend([
                    f"### {idx}. {item.endpoint.host} ({item.priority.value})",
                    f"- **URL**: `{item.endpoint.url}`",
                    f"- **HTTP Status**: `{p.status_code if p else 'N/A'}`",
                    f"- **Title**: `{p.title if p else 'N/A'}`",
                    f"- **Technology**: `{', '.join(p.technologies) if p and p.technologies else 'Unknown'}`",
                    f"- **Score**: `{item.score}`",
                    f"- **Reasons**: {', '.join(item.reasons)}",
                    ""
                ])
        else:
            lines.append("No assets analyzed.")

        if findings:
            lines.append("## 3. Potential Security Findings")
            for f in findings:
                lines.extend([
                    f"#### [{f.confidence.value}] {f.title}",
                    f"- **Asset / URL**: `{f.url}`",
                    f"- **Category**: {f.category}",
                    f"- **Evidence**: `{f.evidence}`",
                    f"- **Impact**: {f.potential_impact}",
                    f"- **Recommendation**: {f.recommended_next_step}",
                    ""
                ])

        report_content = "\n".join(lines)
        (self.output_dir / "report" / "summary.md").write_text(report_content, encoding="utf-8")
        return report_content
