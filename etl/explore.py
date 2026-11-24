import pandas as pd

file_path = "data/data.csv"

try:
    df = pd.read_csv(file_path)
except UnicodeDecodeError:
    df = pd.read_csv(file_path, encoding="ISO-8859-1")

print("عدد الصفوف والأعمدة:", df.shape)
print("\nأسماء الأعمدة ونوع كل عمود:")
print(df.dtypes)

print("\nأول 5 صفوف:")
print(df.head())

print("\nعدد القيم الفارغة في كل عمود:")
print(df.isnull().sum())

print("\nعدد الصفوف المكررة بالكامل:")
print(df.duplicated().sum())