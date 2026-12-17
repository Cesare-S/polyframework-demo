set -eu
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
curl -fsSL https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/eng.traineddata -o storage/eng.traineddata
echo '7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2  storage/eng.traineddata' | sha256sum -c -
