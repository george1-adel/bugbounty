"""
Search strategy — systematic GitHub search with dork execution.
"""

from __future__ import annotations

import logging
from typing import Optional

from .models import TargetConfig, SearchResult
from .github_client import GitHubClient
from .dorks import Dork, get_dorks_for_mode, ORG_DORKS, DOMAIN_DORKS

logger = logging.getLogger("github_dorker")


class SearchStrategy:
    """Executes a systematic search strategy against a target."""

    def __init__(self, client: GitHubClient, target: TargetConfig):
        self.client = client
        self.target = target
        self._executed_queries: set[str] = set()
        self.queries_executed = 0

    def run_recon(self) -> dict:
        """
        Recon mode: discover repos, orgs, and assets related to the target.
        """
        results = {
            "org_info": None,
            "org_repos": [],
            "related_repos": [],
            "related_users": [],
        }

        # 1. Fetch org info if we have a github_org
        if self.target.github_org:
            org_info = self.client.get_org_info(self.target.github_org)
            if org_info:
                results["org_info"] = {
                    "name": org_info.get("name"),
                    "description": org_info.get("description"),
                    "blog": org_info.get("blog"),
                    "public_repos": org_info.get("public_repos"),
                    "email": org_info.get("email"),
                }

            # Get org repos
            repos = self.client.get_org_repos(self.target.github_org)
            results["org_repos"] = [
                {
                    "full_name": r.get("full_name"),
                    "description": r.get("description"),
                    "language": r.get("language"),
                    "updated_at": r.get("updated_at"),
                    "stargazers_count": r.get("stargazers_count"),
                }
                for r in repos
            ]

        # 2. Search for repos mentioning the target
        for identifier in self.target.all_identifiers()[:5]:  # Limit to avoid quota waste
            repos = self.client.search_repos(f"{identifier} in:name,description")
            for r in repos[:10]:
                results["related_repos"].append({
                    "full_name": r.get("full_name"),
                    "description": r.get("description"),
                    "owner": r.get("owner", {}).get("login"),
                })

        # 3. Look up known users
        for username in self.target.github_users:
            user_info = self.client.get_user_info(username)
            if user_info:
                results["related_users"].append({
                    "login": user_info.get("login"),
                    "name": user_info.get("name"),
                    "company": user_info.get("company"),
                    "blog": user_info.get("blog"),
                    "public_repos": user_info.get("public_repos"),
                })

        return results

    def run_dorks(self, mode: str = "full") -> list[SearchResult]:
        """
        Execute dork queries and collect results.
        
        Strategy order:
        1. Organization-specific searches
        2. Domain/target-specific searches
        3. Secret pattern searches (filtered to target)
        """
        all_results: list[SearchResult] = []
        dorks = get_dorks_for_mode(mode)

        # Sort by priority (1=high first)
        dorks.sort(key=lambda d: d.priority)

        for dork in dorks:
            rendered = self._render_dork(dork)
            if not rendered:
                continue

            # Skip duplicates
            if rendered in self._executed_queries:
                continue
            self._executed_queries.add(rendered)

            logger.info(f"Executing dork: {rendered[:80]}...")
            try:
                results = self.client.search_code(rendered, max_pages=3)
                self.queries_executed += 1

                for r in results:
                    all_results.append(r)

                logger.info(f"  -> {len(results)} results")

                # Check if we should rotate token
                if self.client.tm.should_rotate():
                    self.client.tm.rotate()

            except Exception as e:
                logger.warning(f"Error executing dork: {e}")
                continue

        return all_results

    def run_targeted_search(self, query: str) -> list[SearchResult]:
        """Run a single targeted search query."""
        if query in self._executed_queries:
            return []
        self._executed_queries.add(query)
        self.queries_executed += 1
        return self.client.search_code(query)

    def _render_dork(self, dork: Dork) -> Optional[str]:
        """Render a dork template with target info."""
        # Try with each identifier
        if "{org}" in dork.template:
            if self.target.github_org:
                return dork.render(self.target.domain, self.target.github_org)
            return None

        if "{target}" in dork.template:
            # Use domain as primary target
            if self.target.domain:
                return dork.render(self.target.domain)
            elif self.target.company:
                return dork.render(self.target.company)
            return None

        # No template variables — return as-is (global dork)
        return dork.template
