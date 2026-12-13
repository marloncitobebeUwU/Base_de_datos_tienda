import sqlite3
from flask import Flask, render_template_string, request, redirect, url_for

app = Flask(__name__)
DB_NAME = "tienda.db"


def conectar():
    conexion = sqlite3.connect(DB_NAME)
    conexion.execute("PRAGMA foreign_keys = ON;")
    conexion.row_factory = sqlite3.Row
    return conexion


def inicializar_bd():
    with conectar() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS productos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                precio REAL NOT NULL CHECK (precio >= 0),
                stock INTEGER NOT NULL CHECK (stock >= 0)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ventas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                producto_id INTEGER NOT NULL,
                cantidad INTEGER NOT NULL CHECK (cantidad > 0),
                total REAL NOT NULL CHECK (total >= 0),
                FOREIGN KEY (producto_id) REFERENCES productos (id)
            )
        """)
        existe = conn.execute("SELECT COUNT(*) AS total FROM productos").fetchone()["total"]
        if existe == 0:
            conn.executemany(
                "INSERT INTO productos (nombre, precio, stock) VALUES (?, ?, ?)",
                [
                    ("Mouse óptico inalámbrico", 180.0, 20),
                    ("Teclado mecánico RGB", 650.0, 10),
                    ("Cable HDMI 2m 4K", 120.0, 35),
                    ("Audífonos Bluetooth", 450.0, 4),
                ],
            )
        conn.commit()


HTML_PAGE = """
<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>TechStore | Control de Inventario y Ventas</title>
  <style>
    :root {
      --bg: #f1f5f9;
      --card: #ffffff;
      --primary: #2563eb;
      --primary-hover: #1d4ed8;
      --success: #16a34a;
      --success-hover: #15803d;
      --text: #0f172a;
      --muted: #64748b;
      --border: #e2e8f0;
    }

    * { box-sizing: border-box; }

    body {
      font-family: 'Segoe UI', Roboto, Arial, sans-serif;
      background-color: var(--bg);
      color: var(--text);
      margin: 0;
      padding: 0;
    }

    header {
      background: linear-gradient(135deg, #0f172a, #1e3a8a);
      color: #ffffff;
      padding: 24px 20px;
      box-shadow: 0 2px 10px rgba(0, 0, 0, 0.12);
    }

    .container {
      max-width: 1050px;
      margin: 0 auto;
      padding: 20px;
    }

    header .container {
      padding: 0;
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 10px;
    }

    header h1 {
      margin: 0;
      font-size: 1.6rem;
    }

    header p {
      margin: 4px 0 0;
      color: #cbd5e1;
      font-size: 0.92rem;
    }

    .badge-db {
      background: rgba(255, 255, 255, 0.14);
      border: 1px solid rgba(255, 255, 255, 0.25);
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 0.82rem;
    }

    .msg {
      padding: 12px 16px;
      border-radius: 10px;
      margin-bottom: 20px;
      font-weight: 500;
      background: #dcfce7;
      color: #166534;
      border: 1px solid #86efac;
    }

    .msg.error {
      background: #fee2e2;
      color: #991b1b;
      border-color: #fca5a5;
    }

    /* Tarjetas de resumen (KPIs) */
    .kpis {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 16px;
      margin-bottom: 22px;
    }

    .kpi-card {
      background: var(--card);
      border-radius: 12px;
      padding: 18px;
      border: 1px solid var(--border);
      box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
    }

    .kpi-card span {
      display: block;
      font-size: 0.85rem;
      color: var(--muted);
      margin-bottom: 6px;
    }

    .kpi-card strong {
      font-size: 1.55rem;
      color: var(--text);
    }

    /* Grid de formularios */
    .grid-forms {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
      gap: 20px;
      margin-bottom: 22px;
    }

    .card {
      background: var(--card);
      border-radius: 12px;
      padding: 20px;
      border: 1px solid var(--border);
      box-shadow: 0 2px 8px rgba(15, 23, 42, 0.05);
      margin-bottom: 22px;
    }

    .grid-forms .card {
      margin-bottom: 0;
    }

    .card h2 {
      margin: 0 0 14px;
      font-size: 1.15rem;
      border-bottom: 1px solid var(--border);
      padding-bottom: 10px;
    }

    form {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    input, select {
      width: 100%;
      padding: 10px 12px;
      border: 1px solid #cbd5e1;
      border-radius: 8px;
      font-size: 0.95rem;
      background: #f8fafc;
    }

    input:focus, select:focus {
      outline: none;
      border-color: var(--primary);
      background: #ffffff;
    }

    button {
      padding: 10px 14px;
      border: none;
      border-radius: 8px;
      font-size: 0.95rem;
      font-weight: 600;
      color: #ffffff;
      cursor: pointer;
      transition: background 0.2s;
    }

    .btn-primary { background: var(--primary); }
    .btn-primary:hover { background: var(--primary-hover); }

    .btn-success { background: var(--success); }
    .btn-success:hover { background: var(--success-hover); }

    table {
      width: 100%;
      border-collapse: collapse;
    }

    th {
      background: #f8fafc;
      color: var(--muted);
      font-size: 0.82rem;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      padding: 12px;
      text-align: left;
      border-bottom: 2px solid var(--border);
    }

    td {
      padding: 12px;
      border-bottom: 1px solid var(--border);
      font-size: 0.95rem;
    }

    tr:hover td {
      background: #f8fafc;
    }

    .pill {
      display: inline-block;
      padding: 3px 10px;
      border-radius: 999px;
      font-size: 0.8rem;
      font-weight: 600;
    }

    .pill-ok { background: #dcfce7; color: #166534; }
    .pill-low { background: #fef3c7; color: #92400e; }
    .pill-out { background: #fee2e2; color: #991b1b; }

    .empty {
      text-align: center;
      color: var(--muted);
      padding: 20px;
    }
  </style>
</head>
<body>

  <header>
    <div class="container">
      <div>
        <h1>TechStore — Sistema de Inventario y Ventas</h1>
        <p>Base de datos relacional en SQLite administrada con Python y Flask</p>
      </div>
      <div class="badge-db">BD activa: tienda.db</div>
    </div>
  </header>

  <div class="container">

    {% if mensaje %}
      <div class="msg {% if tipo == 'error' %}error{% endif %}">{{ mensaje }}</div>
    {% endif %}

    <!-- Resumen visual (KPIs) -->
    <div class="kpis">
      <div class="kpi-card">
        <span>Productos registrados</span>
        <strong>{{ total_productos }}</strong>
      </div>
      <div class="kpi-card">
        <span>Unidades totales en almacén</span>
        <strong>{{ total_stock }}</strong>
      </div>
      <div class="kpi-card">
        <span>Ingresos por ventas</span>
        <strong>${{ "%.2f"|format(total_ingresos) }}</strong>
      </div>
    </div>

    <!-- Formularios lado a lado -->
    <div class="grid-forms">
      <div class="card">
        <h2>Nuevo producto</h2>
        <form method="post" action="/agregar">
          <input type="text" name="nombre" placeholder="Nombre del producto (ej. Memoria USB 64GB)" required>
          <input type="number" step="0.01" min="0" name="precio" placeholder="Precio unitario ($)" required>
          <input type="number" min="0" name="stock" placeholder="Cantidad inicial en stock" required>
          <button type="submit" class="btn-primary">Agregar al inventario</button>
        </form>
      </div>

      <div class="card">
        <h2>Registrar venta</h2>
        <form method="post" action="/vender">
          <select name="producto_id" required>
            {% for p in productos %}
              <option value="{{ p.id }}">
                {{ p.nombre }} — ${{ "%.2f"|format(p.precio) }} ({{ p.stock }} disp.)
              </option>
            {% endfor %}
          </select>
          <input type="number" min="1" name="cantidad" placeholder="Cantidad a vender" required>
          <button type="submit" class="btn-success">Confirmar venta</button>
        </form>
      </div>
    </div>

    <!-- Tabla de inventario -->
    <div class="card">
      <h2>Inventario actual</h2>
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Producto</th>
            <th>Precio</th>
            <th>Stock</th>
            <th>Estado</th>
          </tr>
        </thead>
        <tbody>
          {% for p in productos %}
            <tr>
              <td>#{{ p.id }}</td>
              <td><strong>{{ p.nombre }}</strong></td>
              <td>${{ "%.2f"|format(p.precio) }}</td>
              <td>{{ p.stock }} uds.</td>
              <td>
                {% if p.stock == 0 %}
                  <span class="pill pill-out">Agotado</span>
                {% elif p.stock <= 5 %}
                  <span class="pill pill-low">Stock bajo</span>
                {% else %}
                  <span class="pill pill-ok">Disponible</span>
                {% endif %}
              </td>
            </tr>
          {% endfor %}
        </tbody>
      </table>
    </div>

    <!-- Tabla de historial de ventas -->
    <div class="card">
      <h2>Historial de ventas</h2>
      {% if ventas %}
        <table>
          <thead>
            <tr>
              <th>Folio</th>
              <th>Producto vendido</th>
              <th>Cantidad</th>
              <th>Total cobrado</th>
            </tr>
          </thead>
          <tbody>
            {% for v in ventas %}
              <tr>
                <td>#{{ v.id }}</td>
                <td>{{ v.nombre }}</td>
                <td>{{ v.cantidad }}</td>
                <td><strong>${{ "%.2f"|format(v.total) }}</strong></td>
              </tr>
            {% endfor %}
          </tbody>
        </table>
      {% else %}
        <div class="empty">Aún no se han registrado ventas.</div>
      {% endif %}
    </div>

  </div>
</body>
</html>
"""


@app.route("/")
def inicio():
    inicializar_bd()
    mensaje = request.args.get("msg")
    tipo = request.args.get("tipo", "ok")

    with conectar() as conn:
        productos = conn.execute("SELECT * FROM productos").fetchall()
        ventas = conn.execute("""
            SELECT v.id, p.nombre, v.cantidad, v.total
            FROM ventas v
            INNER JOIN productos p ON v.producto_id = p.id
            ORDER BY v.id DESC
        """).fetchall()

        resumen_prod = conn.execute(
            "SELECT COUNT(*) AS cant, COALESCE(SUM(stock), 0) AS unidades FROM productos"
        ).fetchone()
        resumen_ventas = conn.execute(
            "SELECT COALESCE(SUM(total), 0) AS ingresos FROM ventas"
        ).fetchone()

    return render_template_string(
        HTML_PAGE,
        productos=productos,
        ventas=ventas,
        mensaje=mensaje,
        tipo=tipo,
        total_productos=resumen_prod["cant"],
        total_stock=resumen_prod["unidades"],
        total_ingresos=resumen_ventas["ingresos"],
    )


@app.route("/agregar", methods=["POST"])
def agregar():
    inicializar_bd()
    nombre = " ".join(request.form["nombre"].strip().split())
    precio = float(request.form["precio"])
    stock_nuevo = int(request.form["stock"])

    with conectar() as conn:
        existente = conn.execute(
            "SELECT id, nombre, stock FROM productos WHERE LOWER(nombre) = LOWER(?)",
            (nombre,),
        ).fetchone()

        if existente:
            nuevo_stock = existente["stock"] + stock_nuevo
            conn.execute(
                "UPDATE productos SET stock = ?, precio = ? WHERE id = ?",
                (nuevo_stock, precio, existente["id"]),
            )
            conn.commit()
            return redirect(
                url_for(
                    "inicio",
                    msg=f"Stock actualizado para '{existente['nombre']}': ahora hay {nuevo_stock} uds.",
                )
            )

        conn.execute(
            "INSERT INTO productos (nombre, precio, stock) VALUES (?, ?, ?)",
            (nombre, precio, stock_nuevo),
        )
        conn.commit()

    return redirect(url_for("inicio", msg=f"Producto '{nombre}' agregado correctamente."))


@app.route("/vender", methods=["POST"])
def vender():
    inicializar_bd()
    producto_id = int(request.form["producto_id"])
    cantidad = int(request.form["cantidad"])

    with conectar() as conn:
        prod = conn.execute(
            "SELECT nombre, precio, stock FROM productos WHERE id = ?",
            (producto_id,),
        ).fetchone()
        if not prod:
            return redirect(url_for("inicio", msg="Producto no encontrado.", tipo="error"))
        if cantidad > prod["stock"]:
            return redirect(
                url_for(
                    "inicio",
                    msg=f"Stock insuficiente para '{prod['nombre']}' ({prod['stock']} disponibles).",
                    tipo="error",
                )
            )

        total = prod["precio"] * cantidad
        nuevo_stock = prod["stock"] - cantidad
        conn.execute("UPDATE productos SET stock = ? WHERE id = ?", (nuevo_stock, producto_id))
        conn.execute(
            "INSERT INTO ventas (producto_id, cantidad, total) VALUES (?, ?, ?)",
            (producto_id, cantidad, total),
        )
        conn.commit()
    return redirect(url_for("inicio", msg=f"Venta registrada: {cantidad} x {prod['nombre']} (${total:.2f})."))


if __name__ == "__main__":
    inicializar_bd()
    app.run(debug=True)