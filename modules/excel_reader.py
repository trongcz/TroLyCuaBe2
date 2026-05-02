import pandas as pd

def load_excel_table(path):
    try:
        return pd.read_excel(path)
    except:
        return None