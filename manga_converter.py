import argparse
import gc
import io
import logging
import os
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from PIL import Image
from tqdm.auto import tqdm

IMG_EXTS = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}


def zip_to_pdf(zip_path: Path, out_dir: Path) -> Path | None:
    """converts zip with images to pdf, returns pdf path or none if no images found."""
    images = []

    with zipfile.ZipFile(zip_path) as zf:
        for name in sorted(zf.namelist()):
            ext = Path(name).suffix.lower()
            if ext not in IMG_EXTS:
                continue

            try:
                with zf.open(name) as f:
                    data = f.read()
                img_bytes = io.BytesIO(data)
                img = Image.open(img_bytes)
                img.load()  # load into memory right away
                img_bytes.close()  # close bytesio to free memory
            except Exception as e:
                logging.warning(f"{zip_path}: skipping {name}, read error ({e})")
                continue

            if img.mode not in ("RGB", "L"):
                img = img.convert("RGB")
            images.append(img)

    if not images:
        logging.warning(f"{zip_path}: no suitable images found, skipping")
        return None

    out_dir.mkdir(parents=True, exist_ok=True)
    out_pdf = out_dir / (zip_path.stem + ".pdf")

    first, *rest = images
    first.save(out_pdf, save_all=True, append_images=rest)
    logging.info(f"{zip_path}: saved {out_pdf}")
    
    # explicitly close all images to free memory
    for img in images:
        img.close()
    images.clear()
    
    # force garbage collection to release memory immediately
    gc.collect()
    
    return out_pdf


def process_zip(zip_path: Path, out_dir: Path) -> None:
    try:
        zip_to_pdf(zip_path, out_dir)
    except zipfile.BadZipFile:
        logging.error(f"{zip_path}: not a valid zip archive")
    except Exception as e:
        logging.error(f"error processing {zip_path}: {e}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "recursively finds zip archives with jpg/png/tiff and converts each to pdf "
            "(one pdf per archive, multithreaded)."
        )
    )
    parser.add_argument(
        "input_dir",
        help="root directory to recursively search for zip archives",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        help="directory to save pdfs (defaults to input_dir)",
        default=None,
    )
    parser.add_argument(
        "-j",
        "--jobs",
        type=int,
        default=None,
        help="number of threads (defaults to cpu core count)",
    )

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(message)s",
    )

    in_dir = Path(args.input_dir).expanduser().resolve()
    if not in_dir.is_dir():
        logging.error(f"{in_dir} is not a directory")
        sys.exit(1)

    out_dir = (
        Path(args.output_dir).expanduser().resolve()
        if args.output_dir
        else in_dir
    )

    # recursively find all zip archives
    zip_files = [p for p in in_dir.rglob("*.zip") if p.is_file()]

    if not zip_files:
        logging.info("no zip archives (*.zip) found in directory (and subdirectories)")
        return

    jobs = args.jobs or (os.cpu_count() or 1)
    logging.info(f"found {len(zip_files)} zip archives in {in_dir}")
    logging.info(f"using {jobs} threads")
    logging.info(f"pdfs will be saved to: {out_dir}")

    with ThreadPoolExecutor(max_workers=jobs) as executor:
        futures = {executor.submit(process_zip, z, out_dir): z for z in zip_files}

        # progress bar for archive count
        with tqdm(total=len(futures), desc="processing archives") as pbar:
            for future in as_completed(futures):
                try:
                    future.result()
                except Exception as e:
                    z = futures[future]
                    logging.error(f"unhandled error for {z}: {e}")
                finally:
                    pbar.update(1)
                    # periodic garbage collection to free memory from completed tasks
                    if pbar.n % 10 == 0:
                        gc.collect()


if __name__ == "__main__":
    main()
