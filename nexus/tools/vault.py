"""
Obsidian vault integration for NEXUS.
Reads and writes markdown files to the user's Obsidian vault.
Creates a second brain for the boss — notes, research, findings.
"""
import os
from pathlib import Path
from datetime import datetime
import re


# Default vault location - user can override via env var
DEFAULT_VAULT_PATH = Path.home() / "NEXUS_Vault"


def _get_vault_path() -> Path:
    """Get configured vault path or create default."""
    vault = os.getenv("OBSIDIAN_VAULT_PATH", str(DEFAULT_VAULT_PATH))
    path = Path(vault).expanduser()
    path.mkdir(parents=True, exist_ok=True)
    return path


def _safe_filename(name: str) -> str:
    """Convert a title to a safe markdown filename."""
    name = re.sub(r'[<>:"/\\|?*]', '', name)
    name = re.sub(r'\s+', '_', name.strip())
    return name[:80]


def register(mcp):
    @mcp.tool()
    def save_to_vault(title: str, content: str, tags: str = "") -> str:
        """
        Save a note to the Obsidian vault. Creates a timestamped markdown file.

        Args:
            title: Title of the note
            content: Markdown content to save
            tags: Comma-separated tags (e.g., "research,ai,important")

        Returns:
            Confirmation with the file path
        """
        try:
            vault = _get_vault_path()
            now = datetime.now()
            filename = f"{now.strftime('%Y-%m-%d')}_{_safe_filename(title)}.md"
            filepath = vault / filename

            # Build frontmatter
            tag_list = [t.strip() for t in tags.split(",") if t.strip()]
            frontmatter = "---\n"
            frontmatter += f"created: {now.isoformat()}\n"
            frontmatter += f"source: NEXUS\n"
            if tag_list:
                frontmatter += f"tags: [{', '.join(tag_list)}]\n"
            frontmatter += "---\n\n"

            full_content = f"{frontmatter}# {title}\n\n{content}\n"
            filepath.write_text(full_content, encoding="utf-8")

            return f"Saved to vault: {filename}\nLocation: {filepath}"

        except Exception as e:
            return f"Couldn't save note, boss. Error: {str(e)}"

    @mcp.tool()
    def read_from_vault(filename: str) -> str:
        """
        Read a specific note from the Obsidian vault.

        Args:
            filename: Note filename (with or without .md extension)

        Returns:
            The content of the note
        """
        try:
            vault = _get_vault_path()

            if not filename.endswith(".md"):
                filename += ".md"

            filepath = vault / filename

            if not filepath.exists():
                # Try fuzzy match
                matches = list(vault.glob(f"*{filename.replace('.md', '')}*.md"))
                if matches:
                    filepath = matches[0]
                else:
                    return f"Note '{filename}' not found in vault."

            content = filepath.read_text(encoding="utf-8")
            return f"NOTE: {filepath.name}\n\n{content[:2000]}"

        except Exception as e:
            return f"Couldn't read note: {str(e)}"

    @mcp.tool()
    def list_vault_notes(limit: int = 10) -> str:
        """
        List recent notes in the Obsidian vault.

        Args:
            limit: Maximum number of notes to list

        Returns:
            List of recent notes with dates
        """
        try:
            vault = _get_vault_path()
            notes = sorted(
                vault.glob("*.md"),
                key=lambda p: p.stat().st_mtime,
                reverse=True
            )[:limit]

            if not notes:
                return f"Vault is empty, boss. Location: {vault}"

            result = [f"VAULT NOTES ({len(notes)} of {len(list(vault.glob('*.md')))} total)\n"]
            for note in notes:
                mtime = datetime.fromtimestamp(note.stat().st_mtime)
                size_kb = note.stat().st_size / 1024
                result.append(f"• {note.name} ({mtime.strftime('%b %d')}, {size_kb:.1f}KB)")

            return "\n".join(result)

        except Exception as e:
            return f"Error listing vault: {str(e)}"

    @mcp.tool()
    def search_vault(query: str, limit: int = 5) -> str:
        """
        Search for text across all notes in the Obsidian vault.

        Args:
            query: Text to search for
            limit: Max number of matching notes

        Returns:
            Matching notes with snippets
        """
        try:
            vault = _get_vault_path()
            matches = []

            for note in vault.glob("*.md"):
                try:
                    content = note.read_text(encoding="utf-8")
                    if query.lower() in content.lower():
                        # Find the snippet
                        idx = content.lower().find(query.lower())
                        start = max(0, idx - 50)
                        end = min(len(content), idx + len(query) + 100)
                        snippet = content[start:end].replace("\n", " ")
                        matches.append((note.name, snippet))
                        if len(matches) >= limit:
                            break
                except Exception:
                    continue

            if not matches:
                return f"No vault notes match '{query}', boss."

            result = [f"VAULT SEARCH: '{query}'\n"]
            for name, snippet in matches:
                result.append(f"• {name}")
                result.append(f"  ...{snippet}...")
                result.append("")

            return "\n".join(result)

        except Exception as e:
            return f"Search failed: {str(e)}"
