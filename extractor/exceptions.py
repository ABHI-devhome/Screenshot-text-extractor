class ExtractorError(Exception):
    """Base exception for the extractor package."""
    pass

class VisionAPIError(ExtractorError):
    """Raised when the Google Cloud Vision API encounters an error."""
    pass

class PreprocessingError(ExtractorError):
    """Raised when OpenCV fails to process an image."""
    pass
