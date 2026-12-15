from pathlib import Path


def ampliar(db):
    productos = dict(db.execute("SELECT DISTINCT producto_id,ingrediente FROM comerciales WHERE apto"))
    if db.execute("SELECT count(*) FROM recetas").fetchone()[0] != 60:
        raise ValueError("Revisar recetario personalizado antes de ampliar")
    for linea in Path(__file__).with_name("cocina.txt").read_text("utf8").splitlines():
        if linea.startswith("#"):
            categoria = linea[1:]
            continue
        nombre, tiempo, base, primero, segundo = linea.split("|")
        ingredientes = [tuple(map(int,x.split(":"))) for x in base.split()]
        descripcion = f"{productos[ingredientes[0][0]]} con {productos[ingredientes[1][0]].lower()} · {primero}."
        rid = db.execute("INSERT INTO recetas(nombre,preparacion) VALUES(?,?)",
                         (nombre,primero+".\n"+segundo+".")).lastrowid
        db.executemany("INSERT INTO ingredientes VALUES(?,?,?)",
                       [(rid,p,c) for p,c in ingredientes])
        db.execute("INSERT INTO detalles_receta VALUES(?,?,?,?,?,?,?)",
                   (rid,categoria,int(tiempo),"",descripcion,2,"Media" if int(tiempo)>=40 else "Fácil"))
    if db.execute("SELECT count(DISTINCT nombre) FROM recetas").fetchone()[0] != 200:
        raise ValueError("Revisar nombres o cantidad de recetas")
