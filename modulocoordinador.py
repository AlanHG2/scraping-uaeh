from os import name
import playwright as pw
from playwright.sync_api import sync_playwright
import polars as pl


def ingreso(USER, PASS):
    global browser, page, pw

    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=False)

    page = browser.new_page()
    url = "http://sistemas.uaeh.edu.mx/servicios/moduloCoordinadorPE/index.php"

    # 1. Ir a la página de login
    page.goto(url)

    # 2. Rellenar el formulario
    page.fill("input[name='txtUsuario']", USER)
    page.fill("input[name='txtContrasenya']", PASS)

    # 3. Hacer clic en el botón de login
    page.click("button[type='button']")

    # 4. Esperar a que se redirija después del login (ajustar según el sitio)
    page.wait_for_url(
        "http://sistemas.uaeh.edu.mx/servicios/moduloCoordinadorPE/principal.php"
    )


def seleccion(estado):
    global browser, page, pw
    # page.goto("http://sistemas.uaeh.edu.mx/servicios/moduloCoordinadorPE/principal.php")
    if estado == "e":
        estado = "P"
        name = "enviado"
        pass
    elif estado == "v":
        estado = "V"
        name = "validado"
    else:
        estado = "-1"
        name = "todos"

    page.wait_for_selector("#verticalmenu")
    page.hover("text=Administración Syllabus Sisape")

    page.wait_for_selector("text=Seguimiento y autorización", state="visible")
    page.click("text=Seguimiento y autorización")

    page.wait_for_selector("#selProgramaEducativoVersion")
    page.select_option("#selProgramaEducativoVersion", "1538")

    page.wait_for_selector("#selCicloEscolar")
    page.select_option("#selCicloEscolar", "22100")

    page.wait_for_selector("#selEstadoSyllabus")
    page.select_option("#selEstadoSyllabus", estado)

    page.wait_for_selector("#btnConsultar")
    page.click("#btnConsultar")
    return name


def consulta_general(name):
    page.wait_for_selector("#divListaSyllabus table")
    tables = page.query_selector_all("#divListaSyllabus table")
    second_table = tables[1]
    rows = second_table.query_selector_all("tr")
    datos = []
    for row in rows:
        cells = row.query_selector_all("td")
        if not cells:  # Saltar filas vacías
            continue

        data = [cell.inner_text().strip() for cell in cells]
        # Validar que tenemos los datos esperados (6 campos después de eliminar el vacío)
        if len(data) >= 7:  # 1 vacío + 6 campos
            # Reestructurar los datos
            registro = {
                "Ciclo Escolar": data[1],
                "Docente": data[2],
                "Asignatura": data[3],
                "Periodo": data[4],
                "Grupo": data[5],
                "Estado": data[6],
            }
            datos.append(registro)
        else:
            print(f"Advertencia: Fila con formato inesperado: {data}")
    df = pl.DataFrame(datos)
    df.write_csv("syllabus_" + name + ".csv")
    print(len(df))


def revision():
    global browser, page, pw
    nombres = []
    page.wait_for_selector("#divListaSyllabus table:nth-of-type(2)")
    fechas = {
        "1": ["19/08/2025", "30/09/2025", "19/11/2025"],
        "2": ["19/08/2025", "30/09/2025", "19/11/2025"],
        "3": ["20/08/2025", "01/10/2025", "19/11/2025"],
        "4": ["20/08/2025", "01/10/2025", "19/11/2025"],
        "5": ["21/08/2025", "02/10/2025", "19/11/2025"],
        "6": ["21/08/2025", "02/10/2025", "19/11/2025"],
        "7": ["22/08/2025", "03/10/2025", "19/11/2025"],
        "8": ["22/08/2025", "03/10/2025", "19/11/2025"],
        "9": ["22/08/2025", "03/10/2025", "14/11/2025"],
    }
    for i in range(
        len(page.query_selector_all("#divListaSyllabus table:nth-of-type(2) tr")) - 1
    ):
        page.goto("http://sistemas.uaeh.edu.mx/servicios/moduloCoordinadorPE/principal.php")
        seleccion("e")
        page.wait_for_selector("#divListaSyllabus table:nth-of-type(2)")
        erroresFechas = 0
        # Reobtener la tabla y las filas cada vez
        page.wait_for_selector("#divListaSyllabus table:nth-of-type(2)")
        tabla = page.query_selector("#divListaSyllabus table:nth-of-type(2)")
        filas = tabla.query_selector_all("tr")[1:]

        row = filas[i]
        img = row.query_selector("td img")
        img.click()

        # Esperar contenido dinámico
        page.wait_for_selector("#opcionMenuSyllabus_0")

        # Extraer contenido
        nombre = page.query_selector('td[width="30%"]')
        nombre = nombre.inner_text()

        tds = page.query_selector_all("td")
        icsa = any(
            td.inner_text().strip() == "Instituto de Ciencias de la Salud" for td in tds
        )
        if icsa:
            print("Si icsa")
        else:
            print("no icsa")
        # page.wait_for_selector(f"#divListaSyllabus table:nth-of-type(2) tr:nth-of-type({2+index})")

        # * Obtener Fechas
        if icsa:
            page.wait_for_selector("#opcionMenuSyllabus_4")
            page.click("#opcionMenuSyllabus_4")
            page.wait_for_selector("#tblNeedsScrolling")
            data = page.query_selector_all("tr[bgcolor='#306389'] td:nth-of-type(2) span")
            fechasSyllabus = []
            for sample in data:
                fechasSyllabus.append(sample.inner_text().strip())
            semestre = page.query_selector("th:text('Semestre:') + td")
            semestre = semestre.inner_text().strip()
            # if semestre!=1 or semestre!="1":
            #     continue
            print(f"Nombre:{nombre} Semestre: {semestre}")
            mensaje = ""
            total_fechas = len(fechasSyllabus)
            tercio = total_fechas // 3
            for index, fecha in enumerate(fechasSyllabus):
                if index < tercio:
                    if index == 0:
                        print("Parcial 1")
                    if fecha != fechas[str(semestre)][0]:
                        print("🔴", end="")
                        erroresFechas += 1
                    else:
                        print("✅", end="")

                elif index < 2 * tercio:
                    if index == tercio:
                        print("Parcial 2")
                    if fecha != fechas[str(semestre)][1]:
                        print("🔴", end="")
                        erroresFechas += 1
                    else:
                        print("✅", end="")

                else:
                    if index == 2 * tercio:
                        print("Parcial 3")
                    if fecha != fechas[str(semestre)][2]:
                        print("🔴", end="")
                        erroresFechas += 1
                    else:
                        print("✅", end="")
                print(fecha)
            if erroresFechas >= 1:
                mensaje += f"Verificar las fechas asignadas de evaluación. Deben coincidir con las fechas proporcionadas para primer, tercer y segundo parcial. {fechas[str(semestre)]}"


            page.wait_for_selector("img[title='Validar Syllabus']")
            validar = input("Validar? s/n: ")

            page.once(
                "dialog",
                lambda dialog: (
                    print(f"[Confirm] {dialog.message}"),
                    dialog.accept(),
                ),
            )
            if validar == "s":
                print("validando...")
                page.click("img[title='Validar Syllabus']")
            else:
                mensaje+="Seleccionar estrategias didácticas para cada unidad. Incluir email de contacto."
                print("no puede validar, regresando...")
                page.click("img[title='Regresar Syllabus']")
                page.wait_for_selector("#txtObservaciones")
                page.fill("#txtObservaciones", mensaje)
            input("enter para continuar")
        


def main():
    global browser, page, pw
    USER = "10347"
    PASS = "123Medicina"

    ingreso(USER, PASS)
    # estado = input("Ingrese estado e/v/null\n")
    name = seleccion("e")
    # consulta_general(name)
    revision()
    browser.close()
    pw.stop()


if __name__ == "__main__":
    main()

    # Guadar a CSV

"""
#TODO: 
1. wait for selector>select Enviados
2. enumerar cada botón img con queryselectorall
3. recorrer cada enlace y verificar si es pachuca ICSA/tulancingo ICAP
4. si es pachuca, verificar fechas
5. tentativa -> estrategias didácticas
6. porcentajes de evaluación 
"""
