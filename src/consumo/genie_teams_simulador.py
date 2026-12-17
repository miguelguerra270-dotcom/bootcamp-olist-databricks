#!/usr/bin/env python3
"""Simulador del bot de Genie en Microsoft Teams (Nivel 4).

Los directivos de Olist preguntan a Genie desde Teams. La app oficial
"Databricks Genie for Microsoft Teams" se activa desde la consola de cuenta,
que Free Edition no tiene. Este script hace lo mismo que hace la app: llama a
la API de conversacion de Genie CON LA IDENTIDAD DE QUIEN PREGUNTA. Por eso
las mascaras ABAC y los filtros de filas se aplican igual que en Teams.

    pip install databricks-sdk
    databricks auth login --host https://<workspace>.cloud.databricks.com
    python src/consumo/genie_teams_simulador.py <space_id> "Cual fue la venta neta valida de 2017?"

Se ejecuta en el equipo local, no como tarea del bundle.
"""
import sys

from databricks.sdk import WorkspaceClient


def preguntar(space_id: str, pregunta: str) -> None:
    w = WorkspaceClient()
    yo = w.current_user.me().user_name
    print(f"[Teams simulado] {yo} pregunta: {pregunta}\n")

    mensaje = w.genie.start_conversation_and_wait(space_id, pregunta)
    for adjunto in mensaje.attachments or []:
        if adjunto.text:
            print("Genie:", adjunto.text.content)
        if adjunto.query:
            print("\nSQL generado (auditable):\n", adjunto.query.query)
            resultado = w.genie.get_message_attachment_query_result(
                space_id, mensaje.conversation_id, mensaje.message_id, adjunto.attachment_id)
            datos = resultado.statement_response.result
            columnas = [c.name for c in resultado.statement_response.manifest.schema.columns]
            print("\n" + " | ".join(columnas))
            for fila in (datos.data_array or [])[:20]:
                print(" | ".join(str(v) for v in fila))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    preguntar(sys.argv[1], " ".join(sys.argv[2:]))
