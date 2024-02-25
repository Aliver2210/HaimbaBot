import json

with open("secrets.json", "r") as f:
    my_secrets = json.load(f)
print(my_secrets["x"])