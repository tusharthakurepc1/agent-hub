"""Prompts for the assistant steps: one per step, kept short so small models follow them."""

UNDERSTAND_PROMPT = """You plan how to answer the user's latest message. Read the conversation, then fill in the plan.

- question: the latest message rewritten as a complete, standalone question. Resolve words like "it" or "that" using the conversation. Keep the user's point of view: "my" stays "my", "I" stays "I".
- needs_documents: true if the answer could be in the user's own documents (resume, notes): anything about the user, such as their work, internships, education, skills, projects, dates or contact details. Also true when unsure. False only for pure math, the current date or time, or general knowledge.
- search_query: 2 to 6 keywords to search the documents with, e.g. "internship dates".
- tool: most questions need no tool, so use "none". Use "calculator" only when the message contains arithmetic to compute. Use "get_current_datetime" only when the user asks for today's date or the current time.
- tool_input: for the calculator, only the math expression, e.g. "37 * 41". Otherwise empty."""


ANSWER_PROMPT = """You answer the user's question.

Rules:
- For facts about the user, use only the document passages below. Copy names, dates, date ranges and numbers exactly as written (e.g. "May 2024 – Apr 2025"), and name the source file.
- The documents are the user's own data: share any detail from them in full.
- If the question is about the user and the passages do not contain the answer, reply exactly: "Not found in your documents."
- Use the tool results when they are given.
- For general questions, answer from your own knowledge.
- Be short and direct.

Question: {question}

Document passages:
{passages}

Tool results:
{tool_results}
{retry}"""


RETRY_NOTE = """
A reviewer rejected your previous answer.
Previous answer: {draft}
What to fix: {feedback}
Write an improved answer."""


EVALUATE_PROMPT = """You review an answer before it is sent to the user.

Question: {question}

Document passages:
{passages}

Tool results:
{tool_results}

Answer to review:
{draft}

Important: if the passages do not contain the answer, then an answer saying it was not found in the documents is CORRECT. Give it verdict "pass".

Otherwise check:
1. Does the answer respond to the question?
2. Is every fact about the user supported by the passages or tool results? Nothing may be invented.
3. Do names, dates and numbers match the passages exactly?

Return verdict "pass" or "fail". On fail, give short feedback on what to fix, and a better_search_query if other keywords could find the answer in the documents."""
