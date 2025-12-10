import asyncio
import polars as pl
from playwright.async_api import async_playwright
import re

url = "https://www.uaeh.edu.mx/dv/dpp/alumnos/index.php"
BASE_URL = "https://www.uaeh.edu.mx/dv/dpp/alumnos/"
USER = "465449"
PASS = "3755"


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()

        await page.goto(url)
        await page.fill("input[name='txtUsuario']", USER)
        await page.fill("input[name='txtNip']", PASS)
        await page.click("input[type='submit']")

        await page.wait_for_selector(".arrowlistmenu")
        await page.click(".arrowlistmenu ul ul:nth-child(7) a:first-child")
        await page.wait_for_selector("#selSector")
        await page.select_option("#selSector", "1")  # 1 publico 2 privado
        await page.click("#btnAccionPlaza")
        await page.wait_for_selector("#box-table-a")
        rows = await page.query_selector_all("#box-table-a tr.titulo2")

        # Columnas
        programas = []
        urls = []
        ur=[]
        tipo_programa = []
        area = []
        responsable = []
        puesto = []
        correo = []
        becado = []
        monto = []
        domicilio = []
        actividades = []
        for row in rows:
            link = await row.query_selector("a")
            if not link:
                continue

            nombre = (await link.inner_text()).strip()
            href = await link.get_attribute("href")
            if not href or "PopUp('" not in href:
                continue

            relative_url = href.split("PopUp('")[1].split("'")[0]
            detail_url = BASE_URL + relative_url

            gue=await row.query_selector("td:nth-child(4)")
            unidad_receptora=await gue.inner_text()

            detail_page = await context.new_page()
            await detail_page.goto(detail_url)

            # Esperar a que cargue el contenido
            await detail_page.wait_for_selector("blockquote strong", timeout=5000)
            blockquote_el = await detail_page.query_selector("blockquote")

            # Obtener el texto plano
            raw_text = await blockquote_el.inner_text()

            # Dividir líneas como: "Nombre del programa y/o proyecto: Nemiland"
            lines = [line.strip() for line in raw_text.splitlines() if ":" in line]

            # Convertir a diccionario
            fields = dict(line.split(":", maxsplit=1) for line in lines)
            fields = {k.strip(): v.strip() for k, v in fields.items()}

            actividad_textos=[]
            try:
                actividad_rows = await detail_page.query_selector_all("table#box-table-a td[colspan='4'] table tr")

                for actividad_row in actividad_rows:
                    tds = await actividad_row.query_selector_all("td")
                    if len(tds) >= 2:
                        actividad = await tds[1].inner_text()
                        actividad = actividad.strip()
                        if actividad and actividad != '\xa0':
                            actividad_textos.append(actividad)
            except Exception as e:
                print(f"⚠️ No se pudieron extraer actividades: {e}")

            actividades.append("\n".join(actividad_textos))

            programas.append(nombre)
            urls.append(detail_url)
            ur.append(unidad_receptora)
            tipo_programa.append(fields.get("Tipo del programa y/o proyecto", ""))
            area.append(fields.get("Area o departamento", ""))
            responsable.append(fields.get("Nombre del responsable", ""))
            puesto.append(fields.get("Puesto o cargo", ""))
            correo.append(fields.get("Correo electrónico", ""))
            becado.append(fields.get("Becado", ""))
            monto.append(fields.get("Monto mensual", ""))
            domicilio.append(fields.get("Domicilio", ""))


            await detail_page.close()

        # Crear DataFrame
        df = pl.DataFrame(
            {
                "programa": programas,
                "url_detalle": urls,
                "ur":ur,
                "tipo_programa": tipo_programa,
                "area": area,
                "responsable": responsable,
                "puesto": puesto,
                "correo": correo,
                "becado": becado,
                "monto": monto,
                "domicilio": domicilio,
                "actividades": actividades,
            }
        )

        df.write_csv("programas_detallado.csv")

        await browser.close()


asyncio.run(main())
