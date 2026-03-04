"""
data/repositorio.py
Capa de datos: acceso a APIs externas (concurrente) y persistencia local (JSON).
La lógica de negocio no toca esta capa directamente; solo main.py la orquesta.
"""
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Optional

import requests

# ─── CONFIGURACIÓN ───────────────────────────────────────────────────────────
BASE_URL        = "https://api.binance.com/api/v3"
FEAR_GREED_URL  = "https://api.alternative.me/fng/?limit=1"
EUR_SYMBOL      = "EURUSDT"
TIMEOUT         = 5          # segundos por petición
MAX_WORKERS     = 8          # hilos simultáneos para múltiples pares
ARCHIVO_DATOS   = Path(__file__).parent.parent / "datos_usuario.json"

TRADUCCIONES_FG = {
    "Extreme Fear":  "Miedo Extremo",
    "Fear":          "Miedo",
    "Neutral":       "Neutral",
    "Greed":         "Codicia",
    "Extreme Greed": "Codicia Extrema",
}


# ─── PERSISTENCIA LOCAL ──────────────────────────────────────────────────────
def _cargar_archivo() -> dict:
    """Lee el JSON de disco. Si no existe o está corrupto, devuelve estructura vacía."""
    if ARCHIVO_DATOS.exists():
        try:
            with open(ARCHIVO_DATOS, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            pass
    return {"portafolio": {}, "alertas": {}}


def _guardar_archivo(datos: dict) -> None:
    """Escribe el JSON en disco de forma atómica (escribe en .tmp y renombra)."""
    tmp = ARCHIVO_DATOS.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(datos, f, indent=2, ensure_ascii=False)
    tmp.replace(ARCHIVO_DATOS)


# ── Portfolio ────────────────────────────────────────────────────────────────
def cargar_portafolio() -> dict:
    return _cargar_archivo().get("portafolio", {})


def guardar_posicion(symbol: str, cantidad: float, precio_compra: float) -> None:
    datos = _cargar_archivo()
    datos["portafolio"][symbol] = {
        "cantidad":      cantidad,
        "precio_compra": precio_compra,
        "timestamp":     time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    _guardar_archivo(datos)


def eliminar_posicion(symbol: str) -> bool:
    datos = _cargar_archivo()
    if symbol in datos["portafolio"]:
        del datos["portafolio"][symbol]
        _guardar_archivo(datos)
        return True
    return False


# ── Alertas ──────────────────────────────────────────────────────────────────
def cargar_alertas() -> dict:
    raw = _cargar_archivo().get("alertas", {})
    # Convertimos las claves de precio a float por si vienen como string del JSON
    return {k: float(v) for k, v in raw.items()}


def guardar_alerta(symbol: str, precio_limite: float) -> None:
    datos = _cargar_archivo()
    datos["alertas"][symbol] = precio_limite
    _guardar_archivo(datos)


def eliminar_alerta(symbol: str) -> bool:
    datos = _cargar_archivo()
    if symbol in datos["alertas"]:
        del datos["alertas"][symbol]
        _guardar_archivo(datos)
        return True
    return False


# ─── LLAMADAS A BINANCE ──────────────────────────────────────────────────────
def obtener_tasa_eur() -> float:
    """Tipo de cambio USDT→EUR. Devuelve valor de respaldo si falla."""
    try:
        r = requests.get(f"{BASE_URL}/ticker/price?symbol={EUR_SYMBOL}", timeout=TIMEOUT)
        return float(r.json()["price"])
    except Exception:
        return 1.05  # Fallback


def _fetch_datos_par(symbol: str) -> Optional[tuple[dict, list, dict]]:
    """
    Descarga los 3 endpoints de un par reutilizando la misma conexión TCP
    mediante requests.Session, reduciendo latencia de handshake.
    Devuelve (data_24h, data_hist, data_depth) o None si el par no existe.
    """
    try:
        with requests.Session() as session:
            r24h   = session.get(f"{BASE_URL}/ticker/24hr?symbol={symbol}",                timeout=TIMEOUT)
            rhist  = session.get(f"{BASE_URL}/klines?symbol={symbol}&interval=1d&limit=30", timeout=TIMEOUT)
            rdepth = session.get(f"{BASE_URL}/depth?symbol={symbol}&limit=5",               timeout=TIMEOUT)

        d24h = r24h.json()
        if "code" in d24h:   # Par inválido según Binance
            return None

        return d24h, rhist.json(), rdepth.json()

    except requests.exceptions.RequestException:
        return None


def obtener_datos_multiples(symbols: list[str]) -> dict[str, Optional[tuple]]:
    """
    Descarga datos de TODOS los pares de forma concurrente.
    Devuelve un diccionario {symbol: (d24h, dhist, ddepth) | None}
    """
    resultados = {}
    with ThreadPoolExecutor(max_workers=min(MAX_WORKERS, len(symbols))) as executor:
        futuros = {executor.submit(_fetch_datos_par, sym): sym for sym in symbols}
        for futuro in as_completed(futuros):
            sym = futuros[futuro]
            try:
                resultados[sym] = futuro.result()
            except Exception:
                resultados[sym] = None
    return resultados


def obtener_top_movimientos() -> Optional[list[dict]]:
    """Lista completa de pares USDT con cambio 24h. None si falla la red."""
    try:
        r = requests.get(f"{BASE_URL}/ticker/24hr", timeout=10)
        pares = [
            p for p in r.json()
            if p["symbol"].endswith("USDT") and float(p["lastPrice"]) > 0
        ]
        pares.sort(key=lambda x: float(x["priceChangePercent"]), reverse=True)
        return pares
    except Exception:
        return None


def obtener_sentimiento() -> dict:
    """Fear & Greed Index. Devuelve dict con valor numérico y texto."""
    try:
        r = requests.get(FEAR_GREED_URL, timeout=5).json()
        val      = int(r["data"][0]["value"])
        txt_en   = r["data"][0]["value_classification"]
        txt_es   = TRADUCCIONES_FG.get(txt_en, txt_en)
        return {"valor": val, "texto": txt_es}
    except Exception:
        return {"valor": -1, "texto": "NO DISPONIBLE"}
