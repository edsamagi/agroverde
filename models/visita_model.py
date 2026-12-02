# MODELO de visitas: SQL de visitas, clientes, fincas, lotes y hallazgos.
#
# Aislamiento entre empresas: cada función recibe id_tenant y lo mete en el WHERE.
# El valor None significa "sin filtro" y SOLO lo pasa el controlador cuando quien
# consulta es el administrador de la app. Un agrónomo siempre llega con su id_tenant.
import uuid

from db.conexion import consultar, ejecutar, transaccion


def _filtros(id_tenant, id_agronomo, alias="v."):
    """Arma el pedazo de WHERE que limita por empresa y/o por agrónomo."""
    sql, params = "", []
    if id_tenant is not None:
        sql += f" AND {alias}id_tenant = %s"
        params.append(id_tenant)
    if id_agronomo is not None:
        sql += f" AND {alias}id_agronomo = %s"
        params.append(id_agronomo)
    return sql, tuple(params)


# ------------------------------------------------------------------ crear
def registrar_completa(id_tenant: str, id_agronomo: str, d: dict) -> str:
    # Todo en una transacción: si falla un INSERT no queda nada a medias
    # (por ejemplo un cliente creado sin su visita).
    with transaccion() as cur:
        id_cliente = _cliente(cur, id_tenant, id_agronomo, d)
        id_finca = _finca(cur, id_tenant, id_cliente, d)
        id_lote = _lote(cur, id_finca, d)

        id_visita = str(uuid.uuid4())
        cur.execute(
            """INSERT INTO visitas
                 (id_visita, id_tenant, id_agronomo, id_cliente, id_lote, fecha_visita,
                  estado_visita, observaciones_generales, costo_asistencia, fecha_proxima_visita)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (id_visita, id_tenant, id_agronomo, id_cliente, id_lote, d["fecha_visita"],
             d["estado"], d["observaciones"], d["costo"], d["proxima_visita"]),
        )
        _guardar_hallazgos(cur, id_visita, d["hallazgos"])
    return id_visita


def _guardar_hallazgos(cur, id_visita, hallazgos):
    for h in hallazgos:
        cur.execute(
            """INSERT INTO hallazgos_visita
                 (id_hallazgo, id_visita, tipo_hallazgo, nombre_problema,
                  nivel_severidad, recomendacion_tratamiento)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (str(uuid.uuid4()), id_visita, h["tipo"], h["nombre"],
             h["severidad"], h["recomendacion"]),
        )


# Si el cliente, la finca o el lote ya existen (mismo nombre dentro de la misma empresa)
# se reutilizan; si no, se crean. Así el formulario no obliga a registrarlos aparte.
def _cliente(cur, id_tenant, id_agronomo, d) -> str:
    cur.execute(
        "SELECT id_cliente FROM clientes WHERE id_tenant = %s AND nombres_completos = %s LIMIT 1",
        (id_tenant, d["cliente"]),
    )
    fila = cur.fetchone()
    if fila:
        if d["telefono"]:
            cur.execute(
                "UPDATE clientes SET telefono_whatsapp = %s WHERE id_cliente = %s AND id_tenant = %s",
                (d["telefono"], fila["id_cliente"], id_tenant),
            )
        return fila["id_cliente"]
    id_cliente = str(uuid.uuid4())
    cur.execute(
        """INSERT INTO clientes (id_cliente, id_tenant, id_agronomo_asignado,
                                 nombres_completos, telefono_whatsapp)
           VALUES (%s, %s, %s, %s, %s)""",
        (id_cliente, id_tenant, id_agronomo, d["cliente"], d["telefono"]),
    )
    return id_cliente


def _finca(cur, id_tenant, id_cliente, d) -> str:
    cur.execute(
        """SELECT id_finca FROM fincas
           WHERE id_tenant = %s AND id_cliente = %s AND nombre_finca = %s LIMIT 1""",
        (id_tenant, id_cliente, d["finca"]),
    )
    fila = cur.fetchone()
    if fila:
        return fila["id_finca"]
    id_finca = str(uuid.uuid4())
    cur.execute(
        """INSERT INTO fincas (id_finca, id_tenant, id_cliente, nombre_finca, municipio_vereda)
           VALUES (%s, %s, %s, %s, %s)""",
        (id_finca, id_tenant, id_cliente, d["finca"], d["zona"]),
    )
    return id_finca


def _lote(cur, id_finca, d) -> str:
    # <=> es el "igual" que también compara NULL (la variedad puede venir vacía)
    cur.execute(
        """SELECT id_lote FROM lotes
           WHERE id_finca = %s AND nombre_cultivo = %s AND variedad_cultivo <=> %s LIMIT 1""",
        (id_finca, d["cultivo"], d["variedad"]),
    )
    fila = cur.fetchone()
    if fila:
        if d["area"] is not None:
            cur.execute("UPDATE lotes SET area_hectareas = %s WHERE id_lote = %s",
                        (d["area"], fila["id_lote"]))
        return fila["id_lote"]
    id_lote = str(uuid.uuid4())
    cur.execute(
        """INSERT INTO lotes (id_lote, id_finca, nombre_lote, nombre_cultivo,
                              variedad_cultivo, area_hectareas)
           VALUES (%s, %s, %s, %s, %s, %s)""",
        (id_lote, id_finca, f"Lote {d['cultivo']}", d["cultivo"], d["variedad"], d["area"]),
    )
    return id_lote


# ------------------------------------------------------------------ editar
def obtener(id_visita: str, id_tenant=None, id_agronomo=None) -> dict | None:
    """Trae una visita con sus hallazgos para llenar el formulario de edición."""
    filtro, params = _filtros(id_tenant, id_agronomo)
    filas = consultar(
        f"""SELECT v.id_visita, v.fecha_visita, v.observaciones_generales AS observaciones,
                   v.costo_asistencia AS costo, v.fecha_proxima_visita AS proxima_visita,
                   c.nombres_completos AS cliente, c.telefono_whatsapp AS telefono,
                   f.nombre_finca AS finca, f.municipio_vereda AS zona,
                   l.nombre_cultivo AS cultivo, l.variedad_cultivo AS variedad,
                   l.area_hectareas AS area
            FROM visitas v
            JOIN clientes c ON c.id_cliente = v.id_cliente
            JOIN lotes    l ON l.id_lote    = v.id_lote
            JOIN fincas   f ON f.id_finca   = l.id_finca
            WHERE v.id_visita = %s {filtro}""",
        (id_visita,) + params,
    )
    if not filas:
        return None
    visita = filas[0]
    visita["hallazgos"] = consultar(
        """SELECT tipo_hallazgo AS tipo, nombre_problema AS nombre,
                  nivel_severidad AS severidad, recomendacion_tratamiento AS recomendacion
           FROM hallazgos_visita WHERE id_visita = %s""",
        (id_visita,),
    )
    return visita


def actualizar_completa(id_visita: str, d: dict, id_tenant=None, id_agronomo=None) -> bool:
    with transaccion() as cur:
        # La empresa y el agrónomo de la visita se leen de la propia visita: así, aunque
        # edite el administrador de la app, el cliente/finca/lote quedan en la empresa correcta.
        filtro, params = _filtros(id_tenant, id_agronomo)
        cur.execute(f"SELECT v.id_tenant, v.id_agronomo FROM visitas v WHERE v.id_visita = %s {filtro}",
                    (id_visita,) + params)
        visita = cur.fetchone()
        if not visita:
            return False

        id_cliente = _cliente(cur, visita["id_tenant"], visita["id_agronomo"], d)
        id_finca = _finca(cur, visita["id_tenant"], id_cliente, d)
        id_lote = _lote(cur, id_finca, d)

        # MySQL ejecuta los SET de izquierda a derecha, por eso proxima_atendida va ANTES
        # de fecha_proxima_visita: así compara con la fecha vieja. Si la fecha cambió, la
        # alerta vuelve a quedar pendiente; si no cambió, se respeta lo ya atendido.
        cur.execute(
            """UPDATE visitas SET
                 id_cliente = %s, id_lote = %s, fecha_visita = %s, estado_visita = %s,
                 observaciones_generales = %s, costo_asistencia = %s,
                 proxima_atendida = IF(fecha_proxima_visita <=> %s, proxima_atendida, 0),
                 fecha_proxima_visita = %s
               WHERE id_visita = %s""",
            (id_cliente, id_lote, d["fecha_visita"], d["estado"], d["observaciones"], d["costo"],
             d["proxima_visita"], d["proxima_visita"], id_visita),
        )
        # Los hallazgos se reemplazan completos: se borran y se vuelven a insertar.
        cur.execute("DELETE FROM hallazgos_visita WHERE id_visita = %s", (id_visita,))
        _guardar_hallazgos(cur, id_visita, d["hallazgos"])
    return True


def marcar_atendida(id_visita: str, id_tenant=None, id_agronomo=None) -> bool:
    filtro, params = _filtros(id_tenant, id_agronomo, alias="")
    return ejecutar(
        f"UPDATE visitas SET proxima_atendida = 1 WHERE id_visita = %s {filtro}",
        (id_visita,) + params,
    ) > 0


# ------------------------------------------------------------------ borrar
def eliminar(id_visita: str, id_tenant=None, id_agronomo=None) -> bool:
    # Los hallazgos se borran solos (ON DELETE CASCADE). Si la visita tiene reportes,
    # MySQL lo impide (RESTRICT) y la capa db lanza ErrorIntegridad.
    filtro, params = _filtros(id_tenant, id_agronomo, alias="")
    return ejecutar(
        f"DELETE FROM visitas WHERE id_visita = %s {filtro}",
        (id_visita,) + params,
    ) > 0


# ------------------------------------------------------------------ consultar
def listar(id_tenant=None, id_agronomo=None) -> list[dict]:
    filtro, params = _filtros(id_tenant, id_agronomo)
    return consultar(
        f"""SELECT v.*,
                   (SELECT GROUP_CONCAT(h.nombre_problema SEPARATOR ', ')
                      FROM hallazgos_visita h WHERE h.id_visita = v.id_visita) AS hallazgos,
                   (SELECT GROUP_CONCAT(h.recomendacion_tratamiento SEPARATOR ' | ')
                      FROM hallazgos_visita h WHERE h.id_visita = v.id_visita) AS recomendaciones
            FROM v_visitas_detalle v
            WHERE 1 = 1 {filtro}
            ORDER BY v.fecha_visita DESC""",
        params,
    )


def alertas(dias: int, id_tenant=None, id_agronomo=None) -> list[dict]:
    # Seguimientos sin atender que vencen dentro de `dias` días (o que ya vencieron).
    filtro, params = _filtros(id_tenant, id_agronomo)
    return consultar(
        f"""SELECT v.id_visita, v.cliente, v.nombre_finca, v.nombre_cultivo,
                   v.fecha_proxima_visita,
                   DATEDIFF(v.fecha_proxima_visita, CURDATE()) AS dias,
                   (SELECT GROUP_CONCAT(h.recomendacion_tratamiento SEPARATOR ' | ')
                      FROM hallazgos_visita h WHERE h.id_visita = v.id_visita) AS recomendaciones
            FROM v_visitas_detalle v
            WHERE v.fecha_proxima_visita IS NOT NULL
              AND v.proxima_atendida = 0
              AND v.fecha_proxima_visita <= CURDATE() + INTERVAL %s DAY
              {filtro}
            ORDER BY v.fecha_proxima_visita""",
        (dias,) + params,
    )
