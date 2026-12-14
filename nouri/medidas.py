import re
from decimal import Decimal

UNIDADES = {"ml": ["ml", "L"], "g": ["g", "kg"], "unidad": ["unidad"]}
FIJAS = {"Gramo": ("g", 1), "Kilogramo": ("g", 1000),
         "Litro": ("ml", 1000), "Mililitro": ("ml", 1),
         "Unidad": ("unidad", 1), "Docena": ("unidad", 12)}
BASE = {"g": "Gramo", "ml": "Mililitro", "unidad": "Unidad"}
MAXIMO = 999999999


def opciones(base, sub):
    formatos = [k for k, (tipo, _) in FIJAS.items() if tipo == base]
    if sub == "Huevos":
        return formatos + ["Bandeja", "Caja", "Pack"]
    if sub in ("Frutas nacionales", "Frutas importadas", "Hortalizas", "Verduras",
               "Tubérculos", "Hierbas frescas"):
        return formatos + ["Bolsa", "Bandeja", "Caja"]
    if base == "unidad":
        return formatos + ["Paquete", "Caja", "Bolsa", "Pack", "Bandeja"]
    if sub in ("Aceites", "Vinagres"):
        return formatos + ["Botella", "Sachet", "Frasco"]
    if base == "ml":
        if sub in ("Leche", "Leche vegetal", "Leche deslactosada", "Yogures", "Crema de leche"):
            return formatos + ["Paquete", "Bolsa", "Botella", "Caja", "Sachet", "Tetra Pak"]
        if sub == "Helados":
            return formatos + ["Caja", "Frasco"]
        return formatos + ["Botella", "Lata", "Tetra Pak", "Pack"]
    if sub in ("Atún", "Sardinas", "Conservas", "Enlatados", "Leche condensada"):
        return formatos + ["Lata", "Frasco", "Sachet"]
    if sub in ("Carne de res", "Carne de cerdo", "Pollo", "Pescados", "Otras aves",
               "Mariscos", "Embutidos", "Fiambres", "Carnes procesadas", "Quesos"):
        return formatos + ["Paquete", "Bandeja", "Bolsa"]
    if sub in ("Salsas", "Aderezos", "Especias", "Condimentos", "Alimentos infantiles",
               "Extractos de tomate", "Otros derivados lácteos"):
        return formatos + ["Sachet", "Frasco", "Paquete", "Bolsa", "Lata"]
    return formatos + ["Paquete", "Bolsa", "Caja", "Sachet", "Pack"]


def normalizar(valor, unidad, base):
    texto = str(valor).strip().replace(",", ".")
    if unidad not in UNIDADES[base] or not re.fullmatch(r"[0-9]{1,9}(\.[0-9]{1,3})?", texto):
        raise ValueError("Revisa la unidad y usa números positivos con hasta tres decimales.")
    numero = Decimal(texto) * (1000 if unidad in ("L", "kg") else 1)
    if numero != int(numero) or numero > MAXIMO:
        raise ValueError("El total debe ser entero en g, ml o unidades y tener hasta nueve cifras.")
    return int(numero)


def calcular(datos, ficha):
    base = ficha["unidad_base"]
    formato = datos.get("formato", BASE[base])
    if formato not in opciones(base, ficha["subcategoria"]):
        raise ValueError("Presentación incompatible.")
    unidad = datos.get("unidad", base)
    if unidad not in UNIDADES[base]:
        raise ValueError("Unidad incompatible.")
    if formato in FIJAS and formato != "Docena":
        medida = {"Kilogramo": "kg", "Litro": "L"}.get(formato, base)
        total = normalizar(datos.get("cantidad"), medida, base)
        return formato, 1, total, 0
    contenido = 12 if formato == "Docena" else normalizar(datos.get("contenido"), unidad, base)
    cantidad = normalizar(datos.get("cantidad"), "unidad", "unidad")
    resto = normalizar(datos.get("resto") or 0, datos.get("unidad_resto", base), base)
    if not contenido or resto >= contenido:
        raise ValueError("El remanente debe ser menor que el contenido de un envase.")
    return formato, contenido, cantidad, resto


def mostrar(n, base):
    if base == "unidad":
        return f"{n} unidad" if n == 1 else f"{n} unidades"
    if n < 1000:
        return f"{n} {base}"
    valor = format(Decimal(n) / 1000, "f").replace(".", ",")
    return valor + (" kg" if base == "g" else " L")
