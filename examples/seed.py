"""Genera examples/demo.db con datos ficticios de tienda de pádel.

Uso:
    python examples/seed.py

Regenera el archivo cada vez que se ejecuta.
"""

from __future__ import annotations

import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "demo.db"

# Semilla fija para reproducibilidad
random.seed(42)


SCHEMA_DDL = """
CREATE TABLE marcas (
    id INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL UNIQUE,
    pais_origen TEXT
);

CREATE TABLE categorias (
    id INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL UNIQUE
);

CREATE TABLE productos (
    id INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL,
    marca_id INTEGER NOT NULL REFERENCES marcas(id),
    categoria_id INTEGER NOT NULL REFERENCES categorias(id),
    precio REAL NOT NULL,
    stock INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE clientes (
    id INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL,
    email TEXT UNIQUE,
    ciudad TEXT,
    fecha_alta DATE NOT NULL
);

CREATE TABLE ventas (
    id INTEGER PRIMARY KEY,
    cliente_id INTEGER NOT NULL REFERENCES clientes(id),
    fecha DATE NOT NULL,
    total REAL NOT NULL
);

CREATE TABLE lineas_venta (
    id INTEGER PRIMARY KEY,
    venta_id INTEGER NOT NULL REFERENCES ventas(id),
    producto_id INTEGER NOT NULL REFERENCES productos(id),
    cantidad INTEGER NOT NULL,
    precio_unitario REAL NOT NULL
);
"""


MARCAS = [
    ("Bullpadel", "España"),
    ("Head", "Estados Unidos"),
    ("Adidas", "Alemania"),
    ("Nox", "España"),
    ("Wilson", "Estados Unidos"),
    ("Babolat", "Francia"),
    ("Siux", "España"),
    ("Star Vie", "España"),
]

CATEGORIAS = [
    "Palas",
    "Ropa",
    "Calzado",
    "Pelotas",
    "Accesorios",
    "Paleteros",
]

CIUDADES_ES = [
    "Madrid", "Barcelona", "Valencia", "Sevilla", "Alicante",
    "Málaga", "Bilbao", "Zaragoza", "Murcia", "Palma",
]

NOMBRES_CLIENTES = [
    "Carlos García", "María López", "Javier Ruiz", "Ana Martínez",
    "Pedro Sánchez", "Laura Fernández", "Miguel Torres", "Elena Gómez",
    "Diego Ramírez", "Sofía Vidal", "Alberto Molina", "Carmen Ortega",
    "Rubén Navarro", "Isabel Castro", "Álvaro Iglesias", "Patricia Serrano",
    "Fernando Herrero", "Beatriz Domínguez", "Sergio Parra", "Nuria Blanco",
]


def generate_products(marcas_ids: dict, categorias_ids: dict) -> list[tuple]:
    """Genera productos con nombres realistas por categoría."""
    modelos_palas = [
        "Vertex", "Flow", "Delta", "Phoenix", "Meta", "Storm", "Elite", "Pro",
        "Air", "Master", "Alpha", "Omega", "Legacy", "Attack", "Defense",
    ]
    productos = []
    pid = 1

    # Palas (mayor volumen)
    for _ in range(30):
        marca = random.choice(list(marcas_ids.keys()))
        modelo = random.choice(modelos_palas)
        version = random.randint(1, 12)
        year = random.choice([2024, 2025, 2026])
        nombre = f"{marca} {modelo} {version} {year}"
        precio = round(random.uniform(80, 380), 2)
        stock = random.randint(0, 50)
        productos.append(
            (pid, nombre, marcas_ids[marca], categorias_ids["Palas"], precio, stock)
        )
        pid += 1

    # Ropa
    tipos_ropa = ["Camiseta", "Polo", "Pantalón corto", "Sudadera", "Chaqueta"]
    for _ in range(15):
        marca = random.choice(list(marcas_ids.keys()))
        tipo = random.choice(tipos_ropa)
        color = random.choice(["Negro", "Blanco", "Azul", "Rojo", "Verde"])
        nombre = f"{tipo} {marca} {color}"
        precio = round(random.uniform(20, 90), 2)
        stock = random.randint(5, 80)
        productos.append(
            (pid, nombre, marcas_ids[marca], categorias_ids["Ropa"], precio, stock)
        )
        pid += 1

    # Calzado
    for _ in range(10):
        marca = random.choice(list(marcas_ids.keys()))
        talla = random.randint(38, 46)
        nombre = f"Zapatilla {marca} Court Pro talla {talla}"
        precio = round(random.uniform(60, 180), 2)
        stock = random.randint(2, 20)
        productos.append(
            (pid, nombre, marcas_ids[marca], categorias_ids["Calzado"], precio, stock)
        )
        pid += 1

    # Pelotas
    for _ in range(6):
        marca = random.choice(list(marcas_ids.keys()))
        formato = random.choice(["Tubo x3", "Caja x12", "Bote x4"])
        nombre = f"Pelotas {marca} {formato}"
        precio = round(random.uniform(4, 35), 2)
        stock = random.randint(20, 200)
        productos.append(
            (pid, nombre, marcas_ids[marca], categorias_ids["Pelotas"], precio, stock)
        )
        pid += 1

    # Accesorios
    accesorios = ["Grip", "Overgrip pack x3", "Protector cabeza", "Muñequera", "Gorra"]
    for _ in range(8):
        marca = random.choice(list(marcas_ids.keys()))
        acc = random.choice(accesorios)
        nombre = f"{acc} {marca}"
        precio = round(random.uniform(3, 25), 2)
        stock = random.randint(10, 150)
        productos.append(
            (pid, nombre, marcas_ids[marca], categorias_ids["Accesorios"], precio, stock)
        )
        pid += 1

    # Paleteros
    for _ in range(6):
        marca = random.choice(list(marcas_ids.keys()))
        modelo = random.choice(["Tour", "Master", "Pro", "Elite"])
        nombre = f"Paletero {marca} {modelo}"
        precio = round(random.uniform(40, 130), 2)
        stock = random.randint(3, 25)
        productos.append(
            (pid, nombre, marcas_ids[marca], categorias_ids["Paleteros"], precio, stock)
        )
        pid += 1

    return productos


def generate_clientes(n: int = 100) -> list[tuple]:
    """Genera clientes con emails, ciudades y fechas de alta."""
    clientes = []
    for i in range(1, n + 1):
        nombre_base = random.choice(NOMBRES_CLIENTES)
        # Añadir sufijo numérico para evitar duplicados
        nombre = f"{nombre_base} {i}" if i > len(NOMBRES_CLIENTES) else nombre_base
        first = nombre_base.split()[0].lower()
        last = nombre_base.split()[1].lower()
        email = f"{first}.{last}{i}@example.com"
        ciudad = random.choice(CIUDADES_ES)
        # Alta entre 2024-01-01 y 2026-08-31
        days_offset = random.randint(0, (date(2026, 8, 31) - date(2024, 1, 1)).days)
        fecha_alta = date(2024, 1, 1) + timedelta(days=days_offset)
        clientes.append((i, nombre, email, ciudad, fecha_alta.isoformat()))
    return clientes


def generate_ventas(
    clientes: list[tuple], productos: list[tuple], n_ventas: int = 500
) -> tuple[list[tuple], list[tuple]]:
    """Genera ventas con sus líneas."""
    ventas = []
    lineas = []
    linea_id = 1

    for venta_id in range(1, n_ventas + 1):
        cliente_id = random.choice(clientes)[0]

        # Fecha entre 2025-01-01 y 2026-09-22
        days_offset = random.randint(0, (date(2026, 9, 22) - date(2025, 1, 1)).days)
        fecha = date(2025, 1, 1) + timedelta(days=days_offset)

        # 1 a 4 productos por venta
        n_lineas = random.randint(1, 4)
        productos_venta = random.sample(productos, n_lineas)

        total = 0.0
        for prod in productos_venta:
            pid, _, _, _, precio, _ = prod
            cantidad = random.randint(1, 3)
            precio_unitario = precio
            lineas.append((linea_id, venta_id, pid, cantidad, precio_unitario))
            total += cantidad * precio_unitario
            linea_id += 1

        ventas.append((venta_id, cliente_id, fecha.isoformat(), round(total, 2)))

    return ventas, lineas


def main() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Schema
    cursor.executescript(SCHEMA_DDL)

    # Marcas
    cursor.executemany(
        "INSERT INTO marcas (nombre, pais_origen) VALUES (?, ?)", MARCAS
    )
    marcas_ids = {nombre: i + 1 for i, (nombre, _) in enumerate(MARCAS)}

    # Categorías
    cursor.executemany(
        "INSERT INTO categorias (nombre) VALUES (?)",
        [(c,) for c in CATEGORIAS],
    )
    categorias_ids = {nombre: i + 1 for i, nombre in enumerate(CATEGORIAS)}

    # Productos
    productos = generate_products(marcas_ids, categorias_ids)
    cursor.executemany(
        "INSERT INTO productos (id, nombre, marca_id, categoria_id, precio, stock) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        productos,
    )

    # Clientes
    clientes = generate_clientes(n=100)
    cursor.executemany(
        "INSERT INTO clientes (id, nombre, email, ciudad, fecha_alta) "
        "VALUES (?, ?, ?, ?, ?)",
        clientes,
    )

    # Ventas y líneas
    ventas, lineas = generate_ventas(clientes, productos, n_ventas=500)
    cursor.executemany(
        "INSERT INTO ventas (id, cliente_id, fecha, total) VALUES (?, ?, ?, ?)",
        ventas,
    )
    cursor.executemany(
        "INSERT INTO lineas_venta (id, venta_id, producto_id, cantidad, precio_unitario) "
        "VALUES (?, ?, ?, ?, ?)",
        lineas,
    )

    conn.commit()
    conn.close()

    print(f"✓ BBDD generada en {DB_PATH}")
    print(f"  {len(MARCAS)} marcas")
    print(f"  {len(CATEGORIAS)} categorías")
    print(f"  {len(productos)} productos")
    print(f"  {len(clientes)} clientes")
    print(f"  {len(ventas)} ventas")
    print(f"  {len(lineas)} líneas de venta")


if __name__ == "__main__":
    main()
