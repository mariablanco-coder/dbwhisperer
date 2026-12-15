"""Tests para el módulo de guardrails de seguridad."""

from __future__ import annotations

import pytest

from dbwhisperer.safety import UnsafeQueryError, enforce_safety, is_safe


class TestSafeQueries:
    """SQL que debe pasar los guardrails."""

    @pytest.mark.parametrize("sql", [
        "SELECT 1",
        "SELECT * FROM productos",
        "SELECT nombre, precio FROM productos WHERE stock > 0",
        "SELECT COUNT(*) FROM ventas",
        "SELECT p.nombre, SUM(lv.cantidad) FROM productos p "
        "JOIN lineas_venta lv ON p.id = lv.producto_id GROUP BY p.id",
        "WITH ventas_marzo AS (SELECT * FROM ventas WHERE fecha LIKE '2026-03-%') "
        "SELECT COUNT(*) FROM ventas_marzo",
        "SELECT 'DROP TABLE users' AS message",  # literal, no ejecuta DROP
        "  SELECT 1  ",  # con espacios
    ])
    def test_allowed(self, sql: str) -> None:
        assert is_safe(sql)
        enforce_safety(sql)  # No debe lanzar


class TestUnsafeQueries:
    """SQL que debe ser rechazado."""

    @pytest.mark.parametrize("sql", [
        "DROP TABLE productos",
        "DELETE FROM productos WHERE id = 1",
        "UPDATE productos SET precio = 0",
        "INSERT INTO productos (nombre) VALUES ('X')",
        "ALTER TABLE productos ADD COLUMN foo TEXT",
        "TRUNCATE TABLE productos",
        "CREATE TABLE evil (id INT)",
        "GRANT ALL ON productos TO user",
        "REVOKE SELECT ON productos FROM user",
    ])
    def test_direct_destructive_rejected(self, sql: str) -> None:
        assert not is_safe(sql)
        with pytest.raises(UnsafeQueryError):
            enforce_safety(sql)

    def test_multiple_statements_rejected(self) -> None:
        sql = "SELECT 1; DROP TABLE users"
        assert not is_safe(sql)
        with pytest.raises(UnsafeQueryError, match="múltiples sentencias"):
            enforce_safety(sql)

    def test_hidden_delete_in_subquery_rejected(self) -> None:
        # Aunque empieza por SELECT, contiene DELETE
        sql = "SELECT * FROM (DELETE FROM users RETURNING *)"
        assert not is_safe(sql)

    def test_empty_query_rejected(self) -> None:
        assert not is_safe("")
        assert not is_safe("   ")

    def test_non_select_leading_rejected(self) -> None:
        sql = "EXPLAIN SELECT * FROM productos"
        assert not is_safe(sql)


class TestEdgeCases:
    """Casos borde importantes."""

    def test_string_literal_with_dangerous_word_is_safe(self) -> None:
        """Un DROP dentro de un string literal no debe activar el guardrail."""
        sql = "SELECT 'DROP TABLE users' AS msg"
        assert is_safe(sql)

    def test_column_named_drop_would_fail(self) -> None:
        """Los guardrails son conservadores: preferimos falsos positivos a falsos negativos."""
        # Una columna llamada "drop_date" haría fallar el check por word boundary
        # pero eso es aceptable — es un caso raro y la alternativa (permitir) es peor
        sql = "SELECT drop_date FROM eventos"
        # Con \b, "drop_date" no matchea \bDROP\b, así que esto SÍ pasa
        assert is_safe(sql)

    def test_lowercase_destructive_rejected(self) -> None:
        assert not is_safe("delete from productos")

    def test_mixed_case_destructive_rejected(self) -> None:
        assert not is_safe("DeLeTe FROM productos")
