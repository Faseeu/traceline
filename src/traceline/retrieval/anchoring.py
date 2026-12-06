import re

from traceline.schemas import Node


def tokenize(text) -> list[str]:

    # Boundary detection
    pattern = r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|\d+(?:\.\d+)?"

    # Extraction
    tokens = re.findall(pattern, text)

    # Normalization
    normalized = [t.lower() for t in tokens]

    return normalized


def node_text(node: Node) -> str:
    """The text BM25 sees for a node. Label only, for now."""
    return node.label


class NodeIndex: ...


if __name__ == "__main__":
    for t in [
        "ShellCorp",
        "Account99",
        "Account 99",
        "Laptop-X1",
        "Wire Transfer 0412",
        "Flight LX-208",
        "  ?! ",
        "Who owns ShellCorp?",
    ]:
        print(repr(t), tokenize(t))
