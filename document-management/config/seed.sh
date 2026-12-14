set -eu
.venv/bin/python config/examples.py
php config/import.php storage/invoice.pdf accounting
php config/import.php storage/receipt.png expenses
php config/import.php storage/scan.pdf archive
.venv/bin/python config/index.py
