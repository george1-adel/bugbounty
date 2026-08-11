"""
Reporter — format findings and generate clean, redacted reports.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Optional

from .models import Finding, FindingVerdict, PipelineStats


class FindingReporter:
    """Formats and prints findings and summary reports without leaking raw secrets."""

    def format_finding(self, finding: Finding) -> str:
        """Format a single finding in standard output layout."""
        lines = [
            "--------------------------------------------------------------------------------",
            f"Title:                      {finding.title}",
            f"Secret Type:                {finding.secret_type.value}",
            f"Repository:                 {finding.repository}",
            f"File:                       {finding.file_path}" + (f":{finding.line_number}" if finding.line_number else ""),
            f"Commit:                     {finding.commit_sha or 'N/A'}",
            f"First Seen:                 {finding.first_seen.strftime('%Y-%m-%d') if finding.first_seen else 'Unknown'}",
            f"Last Seen:                  {finding.last_seen.strftime('%Y-%m-%d') if finding.last_seen else 'Unknown'}",
            f"Target Relationship:        {finding.relationship.value}",
            f"Provider:                   {finding.provider}",
            f"Validation Status:          {finding.validation_status.value}",
            f"Confidence:                 {finding.confidence.value}",
            f"Verdict:                    {finding.verdict.value}",
            f"Recommended Severity:       {finding.recommended_severity}",
            "",
            "Impact:",
            f"  {finding.impact}",
            "",
            "Evidence:",
            f"  {finding.evidence}",
            "",
            "Redacted Secret:",
            f"  {finding.redacted_secret}",
            "--------------------------------------------------------------------------------",
        ]
        return "\n".join(lines)

    def generate_summary(self, findings: list[Finding], stats: PipelineStats) -> str:
        """Generate full executive summary divided into confirmed findings and manual review."""
        reportable = [f for f in findings if f.verdict in (FindingVerdict.REPORTABLE, FindingVerdict.PROBABLY_REPORTABLE)]
        manual_review = [f for f in findings if f.verdict == FindingVerdict.NEEDS_MANUAL_REVIEW]

        lines = [
            "# GitHub Dorking & Secret Discovery Report",
            f"Generated At: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "## 1. Pipeline Execution Statistics",
            f"- Total Dork Queries Executed:  {stats.queries_executed}",
            f"- Raw Search Matches:            {stats.raw_results}",
            f"- Candidates Extracted:         {stats.candidates_extracted}",
            f"- Passed Context Filter:        {stats.after_context_filter}",
            f"- Passed Ownership Filter:      {stats.after_ownership_filter}",
            f"- Passed Freshness (≤3 yrs):    {stats.after_freshness_filter}",
            f"- Unique Findings (Deduplicated):{stats.after_dedup}",
            f"- Confirmed Reportable Findings:{len(reportable)}",
            f"- Manual Review Candidates:     {len(manual_review)}",
            f"- API Requests Made:            {stats.api_calls_made}",
            "",
            "## 2. Reportable High-Confidence Findings",
        ]

        if reportable:
            for f in reportable:
                lines.append(self.format_finding(f))
                lines.append("")
        else:
            lines.append("No reportable high-confidence findings discovered.")
            lines.append("")

        lines.append("## 3. Manual Review Candidates")
        if manual_review:
            for f in manual_review:
                lines.append(self.format_finding(f))
                lines.append("")
        else:
            lines.append("No manual review candidates.")

        return "\n".join(lines)
