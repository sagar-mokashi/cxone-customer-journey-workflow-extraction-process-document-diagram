import fitz
from PIL import Image, ImageEnhance


def is_workflow_diagram_page(page):
    """
    Detect if a page contains a workflow diagram.
    
    Args:
        page: PyMuPDF page object
    
    Returns:
        Boolean indicating if page has a workflow diagram
    """
    # Get page drawings (shapes, lines, rectangles, arrows)
    drawings = page.get_drawings()
    
    # Get images
    images = page.get_images()
    
    # Get text
    text = page.get_text().strip()
    text_length = len(text)
    
    # Count specific shape types
    rect_count = 0
    line_count = 0
    
    for drawing in drawings:
        if 'rect' in drawing or 'fill' in drawing:
            rect_count += 1
        if 'lines' in drawing or 'items' in drawing:
            line_count += 1
    
    # Workflow diagram indicators
    has_many_shapes = rect_count > 5 or len(drawings) > 15
    has_connecting_lines = line_count > 3
    has_embedded_images = len(images) > 0
    
    # Calculate drawing density
    page_area = page.rect.width * page.rect.height
    drawing_density = len(drawings) / (page_area / 10000) if page_area > 0 else 0
    
    # Determine if it's a diagram page
    is_diagram = (
        (
            has_many_shapes or has_connecting_lines or
            (has_embedded_images and text_length < 1000)
        ) and
        (drawing_density > 0.5 or len(drawings) > 10 or (has_embedded_images and text_length < 1000)) and
        not (text_length > 1000 and len(drawings) < 5)
    )
    
    # Debug info
    print(f"  Analysis: drawings={len(drawings)}, rects={rect_count}, lines={line_count}, "
          f"images={len(images)}, text_len={text_length}, density={drawing_density:.2f}")
    
    return is_diagram

def extract_pages_as_images(pdf_path, output_dir="../process_docs/workflow_images", dpi=300):
    """
    Convert only workflow diagram pages to high-quality images.
    
    Args:
        pdf_path: Path to the PDF file
        output_dir: Directory to save page images
        dpi: Resolution (default 300 for high quality)
    
    Returns:
        List of paths to page image files
    """
    doc = fitz.open(pdf_path)
    extracted_images = []
    zoom = 300 / 72
    mat = fitz.Matrix(zoom, zoom)

    print(f"Processing PDF: {pdf_path}")
    print(f"Total pages: {len(doc)}\n")

    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        pix = page.get_pixmap(matrix=mat)
        # image_path = f"extracted_images/page_{page_num+1}_workflow.png"
        image_path = f"{output_dir}/page_{page_num+1}_workflow.png"
        pix.save(image_path)
        extracted_images.append(image_path)
        print(f"Extracted page {page_num+1} -> {image_path}")
        
    doc.close()
    print(f"\nExtracted workflow diagram images: {extracted_images}\n")
    return extracted_images



def enhance_workflow_image(image_path):
    """
    Minimal enhancement to preserve image quality for vision model.
    Avoid aggressive processing that distorts shapes and connections.
    """
    img = Image.open(image_path)

    # Only resize if extremely large to avoid memory issues
    if img.width * img.height > 200000000:
        scale = 0.7
        new_size = (int(img.width * scale), int(img.height * scale))
        img = img.resize(new_size, Image.LANCZOS)
    
    # Minimal contrast boost (preserve detail)
    enhancer = ImageEnhance.Contrast(img)
    img = enhancer.enhance(1.2)  # Reduced from 1.5
    
    # Light sharpness boost (avoid artifacts)
    enhancer = ImageEnhance.Sharpness(img)
    img = enhancer.enhance(1.1)  # Reduced from 2.0
    
    # DO NOT convert to binary - preserve color information for vision model
    
    img.save(image_path)
    return image_path
