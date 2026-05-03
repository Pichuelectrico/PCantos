"""Genera un pagare de prueba (caso_pagare_sintetico.pdf) en /test_data/.

Ejecutar desde la raiz: `.venv/bin/python scripts/generar_pdf.py`
"""
from pathlib import Path
from fpdf import FPDF

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_PATH = ROOT / "test_data" / "caso_pagare_sintetico.pdf"

class PDF(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 15)
        self.cell(0, 10, 'PAGARE A LA ORDEN', 0, 1, 'C')
        self.ln(10)

pdf = PDF()
pdf.add_page()
pdf.set_font('Arial', '', 12)

texto_pagare = """
Por el monto de: $ 15,000.00 USD
Lugar y Fecha de Emisión: Quito, 28 de Febrero de 2026

Vencimiento: 31 de Diciembre de 2026

Yo, JUAN CARLOS PEREZ MENDOZA, portador de la cédula de ciudadanía No. 1700000000, domiciliado en la ciudad de Quito, por medio del presente PAGARÉ A LA ORDEN me obligo incondicionalmente, pura y simplemente, a pagar a la orden de BANCO DEL PICHINCHA C.A. o de quien represente sus derechos, la cantidad de QUINCE MIL DÓLARES DE LOS ESTADOS UNIDOS DE AMÉRICA ($15,000.00 USD).

El pago se realizará en la ciudad de Quito en la fecha de vencimiento estipulada. En caso de mora, reconoceré la tasa de interés máxima permitida por la ley ecuatoriana.

Sin otro particular, firmo el presente documento en señal de total aceptación.



___________________________________
Firma del Deudor
Juan Carlos Pérez Mendoza
C.C. 1700000000
"""

pdf.multi_cell(0, 8, texto_pagare)
OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
pdf.output(str(OUTPUT_PATH))
print(f"PDF generado: {OUTPUT_PATH}")
