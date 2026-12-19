from tools import calculator, get_current_datetime, load_document

# print(calculator.invoke({"expression": "234 * 19"}))      # 4446
# print(get_current_datetime.invoke({}))
print(load_document.invoke({"file_path": "/Users/tusharchandthakur/Downloads/SD_SDE1_V2.pdf"}))