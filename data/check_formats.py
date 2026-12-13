import os
from PIL import Image

folder = "assets/images"

for root, dirs, files in os.walk(folder):
    for file in files:
        path = os.path.join(root, file)

        try:
            image = Image.open(path)
            print(file, "| Формат:", image.format, "| Размер:", image.size)
        except Exception as e:
            print(file, "| ОШИБКА:", e)