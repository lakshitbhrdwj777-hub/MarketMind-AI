# Sample Demonstration Dataset

`demo_products.csv` contains **fictional demonstration records** (suffixed `(Demo)`) strictly for testing the Admin Panel manual CSV/Excel upload workflow and Pandas validation pipeline. No real-world brand prices, specifications, or customer reviews are included.

### Required Columns
- `name`
- `category`
- `brand`

### Optional Columns
- `sku`, `competitor`, `price`, `currency`, `description`, `features` (`Key: Value; ...`), `review_text`, `review_rating` (1–5), `requested_features` (semicolon-separated), `reported_issues` (semicolon-separated), `sentiment` (`positive`/`neutral`/`negative`), `source_label`
