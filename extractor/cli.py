import click
import os
from .file_io import get_image_files, save_to_json
from .preprocessor import process_image
from .vision_client import VisionClient
from .exceptions import ExtractorError

@click.command()
@click.argument('target_path', type=click.Path(exists=True))
@click.option('--debug', is_flag=True, help="Save intermediate pre-processed images to disk.")
def main(target_path, debug):
    """
    Extracts text from screenshots using Google Cloud Vision.
    TARGET_PATH can be a single image file or a directory of images.
    """
    click.secho("Initializing Screenshot Code Extractor...", fg='cyan')
    
    try:
        # Init Client (will check env vars)
        vision_client = VisionClient()
    except ExtractorError as e:
        click.secho(f"Initialization Error: {e}", fg='red', bold=True)
        raise SystemExit(1)

    # Determine files to process
    files_to_process = get_image_files(target_path)
    
    if not files_to_process:
        click.secho(f"No valid image files found at {target_path}", fg='yellow')
        return

    is_batch = os.path.isdir(target_path) and len(files_to_process) > 1
    
    if is_batch:
        click.secho(f"\n[WARNING] Batch mode triggered. Found {len(files_to_process)} images.", fg='yellow', bold=True)
        click.secho("This will consume Google Cloud Vision API tokens and may incur billing costs.", fg='yellow')
        if not click.confirm("Are you sure you want to proceed?", default=False):
            click.secho("Operation aborted by user.", fg='red')
            return

    success_count = 0
    with click.progressbar(files_to_process, label='Processing Images') as bar:
        for image_path in bar:
            try:
                # 1. Pre-process
                image_bytes = process_image(image_path, debug=debug)
                
                # 2. Extract
                result_data = vision_client.extract_text(image_bytes)
                
                # 3. Save JSON
                json_path = save_to_json(image_path, result_data)
                
                if not is_batch:
                    click.secho(f"\n[SUCCESS] Extracted text saved to: {json_path}", fg='green')
                    
                success_count += 1
                
            except ExtractorError as e:
                # Need to clear progress bar line to print nicely
                click.echo() 
                click.secho(f"[ERROR] Failed processing {os.path.basename(image_path)}: {e}", fg='red')
                if click.confirm("Abort entire batch?"):
                    raise SystemExit(1)

    if is_batch:
        click.secho(f"\n[COMPLETE] Successfully processed {success_count}/{len(files_to_process)} images.", fg='green', bold=True)

if __name__ == '__main__':
    main()
