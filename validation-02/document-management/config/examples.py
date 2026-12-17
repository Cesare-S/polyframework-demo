import pymupdf as pdf

with pdf.open() as doc:
    page = doc.new_page(width=540, height=240)
    page.insert_text((32, 90), "Invoice 2026 Total EUR 450", fontsize=30)
    doc.save("storage/invoice.pdf")
    pix = page.get_pixmap(matrix=pdf.Matrix(2, 2))
    pix.save("storage/receipt.png")
    with pdf.open() as scan:
        scan.new_page(width=540, height=240).insert_image(page.rect, pixmap=pix)
        scan.save("storage/scan.pdf")
