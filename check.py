from dotenv import load_dotenv
load_dotenv()

from traceline.agent.answer import check_answer
from traceline.agent.llm import groq_complete
from traceline.ingestion.extractor import ingest
from traceline.pipeline import TracelineEngine

# invented text, not real people
TEXT = """Viktor Marlow owns Halden Trading. Halden Trading sent 40,000 euros to Account 7741 on 3 March.

Account 7741 belongs to Corvin Logistics. Corvin Logistics is run by Elena Ross."""

g = ingest(TEXT, groq_complete)
print(len(g.nodes()), "nodes,", len(g.edges()), "edges")
for e in g.edges():
    print(e.id, e.source, e.relation, e.target, "|", e.evidence[0].quote)

eng = TracelineEngine(g)
out = eng.ask("How is Viktor Marlow connected to Corvin Logistics?", groq_complete)
print(out.answer, out.verified, *out.log, sep="\n")

# does the checker actually reject fakes? expect two problems
print(check_answer('He said "nothing here" [e99]', ["[e1] A -X-> B"]))
