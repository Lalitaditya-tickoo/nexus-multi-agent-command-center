"""
GitHub integration for NEXUS.
Uses GitHub public API - optional token for higher rate limits / private access.
"""
import os
import requests
from datetime import datetime


GITHUB_API = "https://api.github.com"


def _headers():
    """Get headers with optional auth."""
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "NEXUS-Agent",
    }
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def register(mcp):
    @mcp.tool()
    def get_github_user(username: str) -> str:
        """
        Get public profile info for a GitHub user.

        Args:
            username: GitHub username (e.g., 'torvalds', 'octocat')

        Returns:
            Profile details: bio, repos, followers, etc.
        """
        try:
            r = requests.get(f"{GITHUB_API}/users/{username}", headers=_headers(), timeout=10)
            if r.status_code == 404:
                return f"GitHub user '{username}' not found, boss."
            r.raise_for_status()
            d = r.json()

            return f"""GITHUB USER: {d.get('login')}

Name: {d.get('name') or '—'}
Bio: {d.get('bio') or '—'}
Company: {d.get('company') or '—'}
Location: {d.get('location') or '—'}

Public Repos: {d.get('public_repos', 0)}
Followers: {d.get('followers', 0)}
Following: {d.get('following', 0)}

Profile: {d.get('html_url')}
Joined: {d.get('created_at', '')[:10]}"""

        except Exception as e:
            return f"Error fetching GitHub user: {str(e)}"

    @mcp.tool()
    def get_github_repo(owner: str, repo: str) -> str:
        """
        Get details about a specific GitHub repository.

        Args:
            owner: Repository owner username
            repo: Repository name

        Returns:
            Repo details: description, stars, language, recent activity
        """
        try:
            r = requests.get(f"{GITHUB_API}/repos/{owner}/{repo}", headers=_headers(), timeout=10)
            if r.status_code == 404:
                return f"Repo {owner}/{repo} not found, boss."
            r.raise_for_status()
            d = r.json()

            return f"""GITHUB REPO: {d.get('full_name')}

{d.get('description') or 'No description'}

⭐ Stars: {d.get('stargazers_count', 0):,}
🍴 Forks: {d.get('forks_count', 0):,}
👁  Watchers: {d.get('watchers_count', 0):,}
❗ Open Issues: {d.get('open_issues_count', 0)}

Language: {d.get('language') or '—'}
License: {(d.get('license') or {}).get('name', '—')}
Created: {d.get('created_at', '')[:10]}
Updated: {d.get('updated_at', '')[:10]}

URL: {d.get('html_url')}"""

        except Exception as e:
            return f"Error fetching repo: {str(e)}"

    @mcp.tool()
    def get_trending_repos(language: str = "", since: str = "daily") -> str:
        """
        Get currently trending GitHub repositories.

        Args:
            language: Filter by language (e.g., 'python', 'rust'). Empty for all.
            since: 'daily', 'weekly', or 'monthly'

        Returns:
            List of trending repos
        """
        try:
            # Use GitHub search API to find recently created popular repos
            date_filter = {
                "daily": (datetime.now().replace(day=max(1, datetime.now().day - 1))).strftime("%Y-%m-%d"),
                "weekly": (datetime.now().replace(day=max(1, datetime.now().day - 7))).strftime("%Y-%m-%d"),
                "monthly": (datetime.now().replace(month=max(1, datetime.now().month - 1), day=1)).strftime("%Y-%m-%d"),
            }.get(since, "2026-01-01")

            query = f"created:>{date_filter}"
            if language:
                query += f" language:{language}"

            r = requests.get(
                f"{GITHUB_API}/search/repositories",
                headers=_headers(),
                params={"q": query, "sort": "stars", "order": "desc", "per_page": 8},
                timeout=10
            )
            r.raise_for_status()
            data = r.json()

            if not data.get("items"):
                return f"No trending repos found for {language or 'any language'} ({since})."

            lang_label = f"{language.upper()} " if language else ""
            result = [f"TRENDING {lang_label}REPOS ({since})\n"]
            for repo in data["items"][:8]:
                result.append(f"⭐ {repo['stargazers_count']:,} · {repo['full_name']}")
                if repo.get('description'):
                    result.append(f"   {repo['description'][:120]}")
                result.append("")

            return "\n".join(result)

        except Exception as e:
            return f"Error fetching trending repos: {str(e)}"

    @mcp.tool()
    def search_github(query: str, search_type: str = "repositories") -> str:
        """
        Search GitHub for repositories, users, or code.

        Args:
            query: Search query
            search_type: 'repositories', 'users', or 'code'

        Returns:
            Top search results
        """
        try:
            valid_types = ["repositories", "users", "code"]
            if search_type not in valid_types:
                return f"Invalid type. Use: {', '.join(valid_types)}"

            r = requests.get(
                f"{GITHUB_API}/search/{search_type}",
                headers=_headers(),
                params={"q": query, "per_page": 5},
                timeout=10
            )
            r.raise_for_status()
            data = r.json()

            if not data.get("items"):
                return f"No {search_type} found for '{query}', boss."

            result = [f"GITHUB SEARCH: {search_type} for '{query}'\n"]
            for item in data["items"][:5]:
                if search_type == "repositories":
                    result.append(f"⭐ {item['stargazers_count']:,} · {item['full_name']}")
                    if item.get('description'):
                        result.append(f"   {item['description'][:120]}")
                elif search_type == "users":
                    result.append(f"👤 {item.get('login')} — {item.get('html_url')}")
                elif search_type == "code":
                    result.append(f"📄 {item.get('name')} in {item['repository']['full_name']}")
                result.append("")

            return "\n".join(result)

        except Exception as e:
            return f"Search failed: {str(e)}"
