from dotenv import load_dotenv
load_dotenv()

from traceline.agent.llm import groq_complete
from traceline.pipeline import TracelineEngine
from traceline.retrieval.router import route
from traceline.storage.loader import load_graph

print(route([("a", 5.0), ("b", 4.0), ("c", 1.0)]), route([]))   # path/[a,b], unknown

e = TracelineEngine(load_graph("data/demo/case_large.json"))
r = e.query("How is Viktor connected to Account99?")
print(r.plan, r.path.path_nodes, round(r.path.total_cost, 3))    # expect cost ~2.361

for q in ["How is Viktor connected to Account99?", "Who owns ShellCorp?", "xyzzy"]:
    out = e.ask(q, groq_complete)
    print("\nQ:", q, "\nA:", out.answer, "\nverified:", out.verified)
    print(*out.log, sep="\n")
