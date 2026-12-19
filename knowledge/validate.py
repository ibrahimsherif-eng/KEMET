from heritage_ai.rag.identity import subjects
from heritage_ai.rag.knowledge import load_knowledge

if __name__ == "__main__":
    artifacts, sources = load_knowledge()
    print(f"Validated subject background for {len(subjects())} catalog labels.")
    print(f"Validated {len(artifacts)} labels, {len(sources)} sources, "
          f"{sum(bool(a.facts) for a in artifacts.values())} sourced artifact records.")
