from pypdf import PdfReader, PdfWriter

reader = PdfReader("input.pdf")
writer = PdfWriter()

for page_num in range(2, 80):
    writer.add_page(reader.pages[page_num - 1])

with open("wybrane_strony.pdf", "wb") as f:
    writer.write(f)