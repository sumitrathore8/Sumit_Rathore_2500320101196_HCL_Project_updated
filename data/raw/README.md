# Raw Dataset Directory

Place the genuine **UCI Online Retail** dataset here before running the cleaning pipeline.

## Download Instructions
1. Visit the UCI Machine Learning Repository:  
   https://archive.ics.uci.edu/dataset/352/online+retail
2. Download and extract `Online Retail.xlsx` into this directory:
   ```text
   data/raw/Online Retail.xlsx
   ```
3. Or download directly via Python:
   ```powershell
   python -c "import requests, zipfile, io; r = requests.get('https://archive.ics.uci.edu/static/public/352/online+retail.zip', headers={'User-Agent': 'Mozilla/5.0'}, timeout=60); zipfile.ZipFile(io.BytesIO(r.content)).extractall('data/raw')"
   ```

*(Raw `.xlsx`, `.csv`, and `.zip` files are ignored in `.gitignore` to keep the Git repository lightweight.)*
