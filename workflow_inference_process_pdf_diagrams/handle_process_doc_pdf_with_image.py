import boto3
import fitz
import base64
import io
from PIL import Image
import os

bedrock_client = boto3.client("bedrock-runtime", region_name="us-west-2")


def resize_image_if_needed(img, max_dim=8000):
    """Resize PIL Image if either dimension exceeds `max_dim`, preserving aspect ratio."""
    try:
        width, height = img.size
    except Exception:
        return img

    if max(width, height) <= max_dim:
        return img

    scale = max_dim / float(max(width, height))
    new_size = (max(1, int(width * scale)), max(1, int(height * scale)))
    resized = img.resize(new_size, Image.LANCZOS)
    print(f"  Resized image from {width}x{height} to {new_size[0]}x{new_size[1]}")
    return resized


def extract_text_from_pdf(pdf_path):
    """Extract text from PDF"""
    doc = fitz.open(pdf_path)
    full_text = []
    
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        text = page.get_text()
        full_text.append(text)
    
    doc.close()
    return "\n".join(full_text)

def extract_images_from_pdf(pdf_path, output_dir="pdf_images"):
    """Extract images from PDF"""
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    doc = fitz.open(pdf_path)
    image_paths = []
    
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        image_list = page.get_images()
        
        for img_index, img in enumerate(image_list):
            xref = img[0]
            pix = fitz.Pixmap(doc, xref)
            
            if pix.n - pix.alpha < 4:  # GRAY or RGB
                img_path = f"{output_dir}/page_{page_num+1}_img_{img_index+1}.png"
                pix.save(img_path)
                image_paths.append(img_path)
            
            pix = None
    
    doc.close()
    return image_paths

def check_pdf_has_images(pdf_path):
    """Check if PDF contains images"""
    doc = fitz.open(pdf_path)
    has_images = False
    image_count = 0
    
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        image_list = page.get_images()
        if image_list:
            has_images = True
            image_count += len(image_list)
    
    doc.close()
    return {"has_images": has_images, "image_count": image_count}

def image_base64_encoder(image_path):
    """Encode image to base64 for Bedrock"""
    with Image.open(image_path) as img:
        img_format = img.format or 'PNG'
        img = resize_image_if_needed(img, max_dim=8000)

        image_bytes_io = io.BytesIO()
        save_kwargs = {}
        if img_format.upper() in ('JPEG', 'JPG'):
            save_kwargs.update({'format': 'JPEG', 'quality': 85, 'optimize': True})
        else:
            save_kwargs.update({'format': img_format})

        img.save(image_bytes_io, **save_kwargs)
        image_bytes = image_bytes_io.getvalue()
        image_base64 = base64.b64encode(image_bytes).decode('utf-8')
        file_type = f"image/{img_format.lower() if img_format else 'png'}"
        return file_type, image_base64
