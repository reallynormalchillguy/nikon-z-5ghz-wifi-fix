"""Texts in English and Spanish."""
from __future__ import annotations

import locale

EN = {
    "camera": "Camera: {model}   firmware {firmware}",
    "values": "Sales region: {region}   Wi-Fi index: {index}",
    "channels": "Allowed channels:  2.4 GHz: {low}   |   5 GHz: {high}",
    "none": "none",
    "unknown_index": "This Wi-Fi index has not been decoded yet.",
    "presumed": "(Taken from other Nikon models. Not confirmed on this model and firmware.)",
    "unknown_model": "This tool does not know the camera '{model}'. Nothing was done.",
    "needs_fix": "This camera has the tested problem. Run:  nikon-z-5ghz-wifi-fix fix",
    "already": "This camera already uses the European rule. Nothing to fix.",
    "no_5ghz": "Nikon lists no 5 GHz Wi-Fi for this model in Europe, so there is nothing to fix.",
    "read_only": "No tested fix for this model and firmware yet, so this tool only reads it.",
    "please_report": "You can help by posting this report on GitHub (it has no serial number):",
    "not_supported": "There is no tested fix for {model} with firmware {firmware}. Nothing was changed.",
    "unexpected": "Expected Wi-Fi index {expected} and found {index}. Nothing was changed.",
    "no_serial": "The camera hides its serial number, so a safe backup is not possible. Nothing was changed.",
    "low_battery": "The battery is at {level}%. Charge it to at least {minimum}% first. Nothing was changed.",
    "no_backup": "There is no backup for this camera on this computer. Nothing was changed.",
    "bad_backup": "The backup does not match this camera. Nothing was changed.",
    "restored": "The camera already has its original value ({index}).",
    "warn_fix": (
        "\nBEFORE YOU CONTINUE\n"
        "  - This is a beta, tested on very few cameras. You use it at your own risk.\n"
        "  - It changes one internal setting. It may affect your warranty.\n"
        "  - The new rule is the one Nikon lists for Europe. Do not use it in other regions.\n"
        "  - Do not unplug the cable or switch the camera off during the change."),
    "warn_restore": "\nDo not unplug the cable or switch the camera off during the change.",
    "will_change": "\nThe Wi-Fi index will change from {old} to {new}.",
    "backup_at": "The original value is saved in: {path}",
    "ask": "Type {word} to continue: ",
    "word": "CHANGE",
    "cancelled": "Cancelled. Nothing was changed.",
    "accepted": "The camera accepted the change. Value read now: {index}",
    "restart": "Switch the camera off and on, then run:  nikon-z-5ghz-wifi-fix",
    "rejected": (
        "The camera did not confirm the change ({detail}).\n"
        "Do NOT try again. Switch it off and on, run:  nikon-z-5ghz-wifi-fix\n"
        "and report what you see on GitHub."),
    "unsure": (
        "The connection failed right after sending the change ({detail}).\n"
        "It may or may not have been applied. Do NOT try again. Switch the camera\n"
        "off and on, run:  nikon-z-5ghz-wifi-fix  and report what you see on GitHub."),
    "error": (
        "Error: {detail}\n"
        "Check that only one Nikon is connected, that it is on and awake, and that no\n"
        "other program is using it."),
}

ES = {
    "camera": "Cámara: {model}   firmware {firmware}",
    "values": "Región de venta: {region}   Índice Wi-Fi: {index}",
    "channels": "Canales permitidos:  2,4 GHz: {low}   |   5 GHz: {high}",
    "none": "ninguno",
    "unknown_index": "Este índice Wi-Fi todavía no está descifrado.",
    "presumed": "(Dato sacado de otros modelos de Nikon. Sin confirmar en este modelo y firmware.)",
    "unknown_model": "Esta herramienta no conoce la cámara '{model}'. No se ha hecho nada.",
    "needs_fix": "Esta cámara tiene el problema ya probado. Ejecuta:  nikon-z-5ghz-wifi-fix fix",
    "already": "Esta cámara ya usa la regla europea. No hay nada que arreglar.",
    "no_5ghz": "Nikon no declara Wi-Fi de 5 GHz para este modelo en Europa, así que no hay nada que arreglar.",
    "read_only": "Aún no hay un arreglo probado para este modelo y firmware, así que solo se lee.",
    "please_report": "Puedes ayudar publicando este informe en GitHub (no lleva número de serie):",
    "not_supported": "No hay un arreglo probado para {model} con firmware {firmware}. No se ha cambiado nada.",
    "unexpected": "Se esperaba el índice Wi-Fi {expected} y hay {index}. No se ha cambiado nada.",
    "no_serial": "La cámara oculta su número de serie y no se puede hacer una copia segura. No se ha cambiado nada.",
    "low_battery": "La batería está al {level}%. Cárgala al menos al {minimum}%. No se ha cambiado nada.",
    "no_backup": "No hay copia de esta cámara en este ordenador. No se ha cambiado nada.",
    "bad_backup": "La copia no corresponde a esta cámara. No se ha cambiado nada.",
    "restored": "La cámara ya tiene su valor original ({index}).",
    "warn_fix": (
        "\nANTES DE SEGUIR\n"
        "  - Es una beta probada en muy pocas cámaras. La usas bajo tu responsabilidad.\n"
        "  - Cambia un ajuste interno. Puede afectar a la garantía.\n"
        "  - La regla nueva es la que Nikon indica para Europa. No la uses en otras regiones.\n"
        "  - No desconectes el cable ni apagues la cámara durante el cambio."),
    "warn_restore": "\nNo desconectes el cable ni apagues la cámara durante el cambio.",
    "will_change": "\nEl índice Wi-Fi cambiará de {old} a {new}.",
    "backup_at": "El valor original está guardado en: {path}",
    "ask": "Escribe {word} para seguir: ",
    "word": "CAMBIAR",
    "cancelled": "Cancelado. No se ha cambiado nada.",
    "accepted": "La cámara aceptó el cambio. Valor leído ahora: {index}",
    "restart": "Apaga la cámara, enciéndela y ejecuta:  nikon-z-5ghz-wifi-fix",
    "rejected": (
        "La cámara no confirmó el cambio ({detail}).\n"
        "NO lo repitas. Apágala, enciéndela, ejecuta:  nikon-z-5ghz-wifi-fix\n"
        "y cuenta en GitHub lo que sale."),
    "unsure": (
        "La conexión falló justo después de enviar el cambio ({detail}).\n"
        "Puede que se haya aplicado o puede que no. NO lo repitas. Apaga la cámara,\n"
        "enciéndela, ejecuta:  nikon-z-5ghz-wifi-fix  y cuenta en GitHub lo que sale."),
    "error": (
        "Error: {detail}\n"
        "Comprueba que solo haya una Nikon conectada, encendida y despierta, y que\n"
        "ningún otro programa la esté usando."),
}


def pick(lang: str | None) -> dict:
    if lang is None:
        try:
            lang = locale.getlocale()[0] or ""
        except ValueError:
            lang = ""
    return ES if lang.lower().startswith(("es", "spanish")) else EN
