# pdf-gen

converts zip archives with images to pdf files. recursively finds zip files in a directory specified and converts each one to a single pdf.

## usage

```bash
python manga_converter.py <input_dir> [-o output_dir] [-j jobs]
```

- `input_dir` - directory to search for zip files (recursively)
- `-o, --output-dir` - where to save pdfs (defaults to input_dir)
- `-j, --jobs` - number of threads (defaults to cpu core count)

supported image formats: jpg, jpeg, png, tif, tiff

## important notice

this tool is intended for use only with legally purchased copies of manga or comics. please respect copyright and only convert archives that you have legally obtained.

## requirements

- python >= 3.14
- pillow
- tqdm

install with:
```bash
uv sync
```

## pro tip

for better performance with many archives, use python 3.14 with gil disabled.
this allows true parallel processing and can significantly speed up conversion.

## example

```bash
# convert all zip files in current directory
python manga_converter.py .

# convert files from specific directory and save to another
python manga_converter.py ~/manga -o ~/pdfs

# use 8 threads for faster processing
python manga_converter.py ~/manga -j 8
```

## license

MIT License - see [LICENSE](LICENSE) file for details.
