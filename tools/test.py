from agents.knowledge_agent.knowledge import knowledge_search_tool as knowledge_search, load_document_tool as load_document
from tools import calculator, get_current_datetime

# print(calculator.invoke({"expression": "234 * 19"}))      # 4446
# print(get_current_datetime.invoke({}))
# print(load_document.invoke({"file_path": "/Users/tusharchandthakur/Downloads/SD_SDE1_V2.pdf"}))

query = "who is the doctor doom"
top_results = knowledge_search.invoke({"query": query, "top_n": 5});
print(top_results);