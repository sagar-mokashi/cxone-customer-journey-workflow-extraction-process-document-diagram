import img2pdf
from pathlib import Path

# Convert image to PDF - read the file as bytes
image_path = "pdf_images/humidity_sensor.png"

# Read image file as bytes
with open(image_path, "rb") as img_file:
    image_bytes = img_file.read()

# Convert bytes to PDF
with open("pdf_images/humidity_sensor.pdf", "wb") as f:
    f.write(img2pdf.convert(image_bytes))


