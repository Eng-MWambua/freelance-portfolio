# Mark W. — freelance portfolio

Static portfolio site for Mark W. (Fiverr: `eng_wmark`, Upwork: Mark W.).

Services: spreadsheet cleanup & de-duplication, Python/JavaScript bug fixes and small automations, QA review & automated testing.

## Structure

- `index.html` — single-page site
- `styles.css` — styling
- `script.js` — screenshot lightbox
- `assets/img/` — sample-work and process images (personal sample projects, not client work)
- `assets/brand/` — MW monogram avatar
- `samples/` — runnable spreadsheet cleanup sample (`messy_customers.csv`, `clean_spreadsheet.py`, clean output)

## Run locally

Open `index.html` in a browser, or serve the folder:

```bash
python3 -m http.server 8080
```

Then visit `http://localhost:8080`.

## Sample script

```bash
cd samples
python3 clean_spreadsheet.py messy_customers.csv clean_customers.csv
```

The script uses only the Python standard library.

## Links

- Fiverr: https://www.fiverr.com/eng_wmark
- Upwork: https://www.upwork.com/freelancers/~01c76752940a8a835f
- Upwork service package: https://www.upwork.com/services/product/1952638847905330665

All sample work shown here is personal work and is not presented as client work, testimonials or real client data.
