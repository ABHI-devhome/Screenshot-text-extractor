import os
import json
import glob

def get_image_files(target_path: str) -> list:
    """Returns a list of image paths from a file or directory."""
    valid_extensions = {'.png', '.jpg', '.jpeg', '.bmp', '.tiff'}
    
    if os.path.isfile(target_path):
        ext = os.path.splitext(target_path)[1].lower()
        if ext in valid_extensions:
            return [target_path]
        else:
            return []
            
    elif os.path.isdir(target_path):
        files = []
        for ext in valid_extensions:
            files.extend(glob.glob(os.path.join(target_path, f"*{ext}")))
        return files
    
    return []

def save_to_json(image_path: str, data: dict):
    """Saves the extracted data to a JSON file adjacent to the image."""
    base_name = os.path.splitext(image_path)[0]
    json_path = f"{base_name}_output.json"
    
    output_data = {
        "source_file": os.path.basename(image_path),
        "extraction_results": data
    }
    
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=4, ensure_ascii=False)
        
    return json_path
