"""
24_xml_structured_prompts.py -- Domain 4: XML tags disambiguate a mixed prompt.

Once a prompt mixes instructions, background context, a document to
analyze, and a question, plain prose gets ambiguous fast -- Claude has to
guess where one part ends and the next begins. XML tags remove the
guessing: each part gets its own labeled container.

This script also demonstrates two long-context tips straight from the
docs: put the long document near the TOP of the prompt (above the
instructions and query), and ask Claude to quote the relevant part of the
document before answering, to ground the answer and cut down on the model
skimming past the part that matters.

Run it:   python 24_xml_structured_prompts.py
"""

import anthropic

client = anthropic.Anthropic()

contract_excerpt = """This Agreement shall automatically renew for successive
one-year terms unless either party provides written notice of non-renewal
at least sixty (60) days prior to the end of the then-current term. Either
party may terminate this Agreement for cause upon thirty (30) days written
notice if the other party materially breaches any provision and fails to
cure such breach within the notice period. The Client may terminate for
convenience at any time upon ninety (90) days written notice, subject to a
early-termination fee equal to 20% of the remaining contract value."""

# ---------------------------------------------------------------------------
# Document goes FIRST (above instructions and query) -- the docs report up
# to a 30% quality improvement on complex, multi-document inputs from this
# ordering alone. Each part gets its own tag so nothing bleeds together.
# ---------------------------------------------------------------------------
prompt = f"""<document>
<source>vendor_msa_2026.pdf, section 12</source>
<document_content>
{contract_excerpt}
</document_content>
</document>

<instructions>
Answer the question using only the document above. First, quote the exact
sentence(s) that support your answer inside <quote> tags. Then give your
answer inside <answer> tags, in one sentence.
</instructions>

<query>
If the client wants to end this contract with no cause and no breach on
either side, how much notice do they need to give, and is there a fee?
</query>"""

response = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=400,
    messages=[{"role": "user", "content": prompt}],
)
print(response.content[0].text)

# ---------------------------------------------------------------------------
# Four things worth knowing precisely for the exam:
#
# 1. XML tags are not a special API feature -- Claude is simply trained to
#    treat them as structural signal within plain text. Any tag names work;
#    what matters is CONSISTENCY (use the same tag name for the same kind
#    of content everywhere in your prompt).
#
# 2. Nest tags when content has a natural hierarchy. Multiple documents
#    would each get their own <document index="1">, <document index="2">
#    inside an outer <documents> wrapper, so Claude can address "the
#    second document" unambiguously.
#
# 3. "Longform data at the top" is specifically about ORDER, not just
#    presence. Instructions and the query should come AFTER the document,
#    not before it -- putting the query last is what the docs measured the
#    ~30% improvement against, on complex multi-document inputs.
#
# 4. Asking for a <quote> before the <answer> is "grounding in quotes" --
#    it forces Claude to locate the relevant span of source text first,
#    which both improves accuracy and gives you a citation you can verify
#    against the original document without re-reading the whole thing.
# ---------------------------------------------------------------------------
