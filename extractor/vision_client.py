import os
import asyncio
import functools
from google.cloud import vision
from google.api_core.exceptions import ResourceExhausted, GoogleAPIError
from .exceptions import VisionAPIError


class VisionClient:
    def __init__(self):
        # Enforce strict credential check
        if 'GOOGLE_APPLICATION_CREDENTIALS' not in os.environ:
            raise VisionAPIError(
                "CRITICAL: GOOGLE_APPLICATION_CREDENTIALS environment variable is not set.\n"
                "Admin privileges required to inject service account credentials."
            )
        try:
            self.client = vision.ImageAnnotatorClient()
        except Exception as e:
            raise VisionAPIError(f"Failed to initialize Google Cloud Vision client: {e}")

    def _blocking_ocr(self, image: vision.Image) -> dict:
        """
        Synchronous GCP call — MUST be run in a thread executor,
        never called directly from an async context.
        """
        response = self.client.document_text_detection(image=image)

        if response.error.message:
            raise VisionAPIError(f"GCP Vision API Error: {response.error.message}")

        text = response.full_text_annotation.text if response.full_text_annotation else ""
        language = (
            response.text_annotations[0].locale
            if response.text_annotations
            else "unknown"
        )
        return {"text": text, "language": language}

    async def extract_text(self, image_bytes: bytes, max_retries: int = 3) -> dict:
        """
        Async-safe OCR extraction. Offloads the blocking gRPC call to a thread
        pool so the FastAPI event loop is never blocked.
        """
        image = vision.Image(content=image_bytes)
        loop = asyncio.get_event_loop()

        for attempt in range(1, max_retries + 1):
            try:
                # Rate-limiting delay — non-blocking
                await asyncio.sleep(0.5)

                # KEY FIX: run_in_executor moves the blocking gRPC call off the
                # event loop into a ThreadPoolExecutor so WebSocket messages
                # continue flowing while waiting for the API response.
                result = await loop.run_in_executor(
                    None,
                    functools.partial(self._blocking_ocr, image)
                )
                return result

            except ResourceExhausted:
                print(f"[WARNING] Rate limit hit on attempt {attempt}/{max_retries}. Waiting 5s...")
                if attempt < max_retries:
                    await asyncio.sleep(5)
                    continue
                else:
                    raise VisionAPIError(
                        "Google Cloud Vision quota exceeded. Please try again later."
                    )

            except GoogleAPIError as e:
                print(f"[ERROR] API failure on attempt {attempt}: {e}")
                if attempt < max_retries:
                    await asyncio.sleep(2)
                    continue
                else:
                    raise VisionAPIError(
                        f"GCP API interaction failed after {max_retries} attempts: {e}"
                    )

        raise VisionAPIError("Max retries exceeded for OCR extraction.")
