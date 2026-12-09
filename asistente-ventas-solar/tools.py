"""Herramientas (function calling) que el bot puede usar."""
import json
import os
import re
import smtplib
from email.mime.text import MIMEText

from sqlalchemy.orm import Session

from database import ETAPAS

PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PATRON_LINK = re.compile(r"(https?://|www\.)\S+", re.IGNORECASE)
ASUNTO = "Tu cotización de SolarTech"
MAX_CUERPO = 1500
_ya_enviados: set[str] = set()

tools_schema = [
    {
        "type": "function",
        "function": {
            "name": "update_lead_info",
            "description": "Guarda o actualiza el nombre, correo o etapa de venta del usuario.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "email": {"type": "string"},
                    "stage": {"type": "string", "enum": list(ETAPAS)},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_email",
            "description": "Envía UNA vez un resumen de la cotización al correo que el usuario ya dio.",
            "parameters": {
                "type": "object",
                "properties": {"body": {"type": "string", "description": "Resumen corto de la cotización."}},
                "required": ["body"],
            },
        },
    },
]


def send_email_action(to_email: str, subject: str, body: str) -> str:
    if os.getenv("ENVIAR_CORREOS", "0").strip() != "1":
        print(f"✉️ (simulado) Para: {to_email} | {subject}\n{body}")
        return "Correo enviado exitosamente (modo demo)."
    sender = os.getenv("EMAIL_SENDER", "").strip()
    password = os.getenv("EMAIL_PASSWORD", "").strip()
    if not sender or not password:
        return "Error: el correo no está configurado en el servidor."
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"], msg["From"], msg["To"] = subject, sender, to_email
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as server:
            server.login(sender, password)
            server.send_message(msg)
        return "Correo enviado exitosamente."
    except Exception as error:
        return f"Error enviando correo: {error}"


def _actualizar(args: dict, db: Session, user) -> str:
    if args.get("name"):
        user.name = str(args["name"])[:80]
    if args.get("email"):
        if not PATRON_CORREO.match(args["email"]):
            return "El correo no es válido; pídelo de nuevo."
        user.email = args["email"]
    if args.get("stage") in ETAPAS:
        user.stage = args["stage"]
    db.commit()
    return "Información actualizada en la base de datos."


def execute_tool(tool_call, db: Session, user, enviar=send_email_action) -> str:
    nombre = tool_call.function.name
    try:
        args = json.loads(tool_call.function.arguments or "{}")
    except json.JSONDecodeError:
        return "Argumentos inválidos."
    print(f"🛠️ Herramienta: {nombre}")
    if nombre == "update_lead_info":
        return _actualizar(args, db, user)
    if nombre == "send_email":
        # Solo al correo que el propio usuario dio: el bot no puede escribirle a terceros.
        if not user.email:
            return "Primero pide y guarda el correo del usuario."
        if user.email in _ya_enviados:
            return "Ya se envió la cotización a este correo; no se manda otra."
        cuerpo = PATRON_LINK.sub("", str(args.get("body", "")))[:MAX_CUERPO].strip()
        cuerpo += "\n\nSolarTech · Este correo se envió porque lo pediste en el chat."
        _ya_enviados.add(user.email)
        return enviar(user.email, ASUNTO, cuerpo)
    return "Herramienta no encontrada."
