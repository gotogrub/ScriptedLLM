from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class KnowledgeBase:
    data: dict = field(default_factory=dict)

    def search(self, query: str, sections: list[str] | None = None) -> list[dict]:
        results = []
        search_in = self.data if sections is None else {k: self.data[k] for k in sections if k in self.data}

        query_lower = query.lower()
        for section_name, section_data in search_in.items():
            if isinstance(section_data, list):
                for item in section_data:
                    if self._matches(item, query_lower):
                        results.append(item)
            elif isinstance(section_data, dict):
                for key, value in section_data.items():
                    if query_lower in str(key).lower() or query_lower in str(value).lower():
                        results.append({key: value})

        return results

    def get_section(self, name: str) -> dict | list | None:
        return self.data.get(name)

    def get_all_facts_text(self, sections: list[str] | None = None) -> str:
        parts = []
        source = self.data if sections is None else {k: self.data[k] for k in sections if k in self.data}
        for section, content in source.items():
            parts.append(f"[{section}]")
            if isinstance(content, list):
                for item in content:
                    parts.append(self._format_item(item))
            elif isinstance(content, dict):
                for k, v in content.items():
                    parts.append(f"  {k}: {v}")
        return "\n".join(parts)

    @staticmethod
    def _matches(item: dict | str, query: str) -> bool:
        text = str(item).lower()
        return any(word in text for word in query.split())

    @staticmethod
    def _format_item(item) -> str:
        if isinstance(item, dict):
            lines = []
            for k, v in item.items():
                lines.append(f"  {k}: {v}")
            return "\n".join(lines)
        return f"  {item}"
