import os

def clean_file(filepath):
    with open(filepath, "rb") as f:
        content = f.read()
    
    # Odstranění nezlomitelných mezer a náhrada tabulátorů za 4 mezery
    cleaned = content.replace(b"\xa0", b" ").replace(b"\t", b"    ")
    
    with open(filepath, "wb") as f:
        f.write(cleaned)
    print(f"Opraveno: {filepath}")

for root, dirs, files in os.walk("."):
    for file in files:
        if file.endswith(".py"):
            clean_file(os.path.join(root, file))

print("🎉 Všechny python soubory byly vyčištěny od tabulátorů a neviditelných mezer!")
