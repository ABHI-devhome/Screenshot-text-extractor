import cv2
import numpy as np
import os
import base64
from .exceptions import PreprocessingError

def process_image(image_path: str, debug: bool = False) -> bytes:
    """
    Reads an image, applies Grayscale, Gaussian Blur, and Adaptive Thresholding.
    Returns the processed image as encoded bytes for the GCP API.
    """
    try:
        # Read image
        img = cv2.imread(image_path)
        if img is None:
            raise PreprocessingError(f"Failed to read image at {image_path}")

        # Grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Gaussian Blur to remove noise
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # Adaptive Thresholding to make text pop
        thresh = cv2.adaptiveThreshold(
            blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )
        
        if debug:
            debug_path = f"{os.path.splitext(image_path)[0]}_debug.png"
            cv2.imwrite(debug_path, thresh)
            print(f"[DEBUG] Saved pre-processed image to {debug_path}")

        # Encode to memory buffer for API submission
        success, encoded_image = cv2.imencode('.png', thresh)
        if not success:
            raise PreprocessingError("Failed to encode processed image to memory buffer.")
            
        return encoded_image.tobytes()
        
    except Exception as e:
        raise PreprocessingError(f"Image processing failed: {str(e)}")

def process_image_in_memory(image_bytes: bytes) -> tuple[bytes, str]:
    """
    Takes raw image bytes, applies OpenCV processing in-memory.
    Returns (processed_image_bytes, base64_encoded_debug_string).
    """
    try:
        np_arr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        
        if img is None:
            raise PreprocessingError("Failed to decode image. Invalid format.")

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        thresh = cv2.adaptiveThreshold(
            blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )
        
        success, encoded_image = cv2.imencode('.png', thresh)
        if not success:
            raise PreprocessingError("Failed to encode processed image.")
            
        base64_str = base64.b64encode(encoded_image.tobytes()).decode('utf-8')
        base64_data_url = f"data:image/png;base64,{base64_str}"
        
        return encoded_image.tobytes(), base64_data_url
    except Exception as e:
        raise PreprocessingError(f"Memory image processing failed: {str(e)}")
