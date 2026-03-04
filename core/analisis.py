"""
core/analisis.py
Capa de lógica de negocio pura.
Sin I/O, sin colores, sin prints. Solo cálculos y datos.
"""
from dataclasses import dataclass, field
from typing import Optional


# ─── CONSTANTES DE CONFIGURACIÓN ────────────────────────────────────────────
RSI_PERIODOS    = 14
MA_CORTA_DIAS   = 7
MA_LARGA_DIAS   = 30
TASA_EUR_BACKUP = 1.05   # Fallback si falla la API de tipo de cambio
BIDS_ASKS_DEPTH = 3      # Niveles del order book a mostrar


# ─── ESTRUCTURAS DE DATOS ────────────────────────────────────────────────────
@dataclass
class NivelOrden:
    precio: float
    cantidad: float


@dataclass
class ResultadoAnalisis:
    """Todo lo que el sistema necesita saber sobre un par en un instante dado."""
    simbolo: str

    # Precio y variación
    precio_usdt: float
    precio_eur: float
    cambio_pct: float
    volumen_usdt: float

    # Indicadores técnicos
    media_corta: float
    media_larga: float
    rsi: float

    # Order book
    bids: list[NivelOrden]
    asks: list[NivelOrden]
    spread: float

    # Portfolio (opcional)
    portfolio_cantidad:     Optional[float] = None
    portfolio_precio_entrada: Optional[float] = None
    portfolio_pnl:          Optional[float] = None
    portfolio_roi:          Optional[float] = None

    # Señales derivadas (se rellenan en post_init)
    senal_ma:  str = field(default="", init=False)
    senal_rsi: str = field(default="", init=False)

    def __post_init__(self):
        self.senal_ma  = "ALCISTA" if self.media_corta > self.media_larga else "BAJISTA"
        self.senal_rsi = (
            "SOBREVENDIDO"  if self.rsi < 30 else
            "SOBRECOMPRADO" if self.rsi > 70 else
            "NEUTRAL"
        )


# ─── FUNCIONES DE CÁLCULO ────────────────────────────────────────────────────
def calcular_rsi(cierres: list[float], periodos: int = RSI_PERIODOS) -> float:
    """RSI clásico de Wilder. Devuelve 50.0 si no hay datos suficientes."""
    if len(cierres) < periodos + 1:
        return 50.0

    ganancias, perdidas = [], []
    for i in range(1, len(cierres)):
        delta = cierres[i] - cierres[i - 1]
        ganancias.append(delta if delta > 0 else 0.0)
        perdidas.append(abs(delta) if delta < 0 else 0.0)

    avg_g = sum(ganancias[-periodos:]) / periodos
    avg_p = sum(perdidas[-periodos:]) / periodos

    if avg_p == 0:
        return 100.0
    rs = avg_g / avg_p
    return 100 - (100 / (1 + rs))


def analizar(
    symbol: str,
    data_24h: dict,
    data_hist: list,
    data_depth: dict,
    eur_rate: float,
    portfolio: Optional[dict] = None,
) -> ResultadoAnalisis:
    """
    Transforma datos crudos de la API en un ResultadoAnalisis limpio.
    Esta función es la única que conoce el formato de respuesta de Binance.
    """
    precio_usdt = float(data_24h["lastPrice"])
    cierres     = [float(vela[4]) for vela in data_hist]

    n_corta = min(MA_CORTA_DIAS, len(cierres))
    n_larga = min(MA_LARGA_DIAS, len(cierres))
    media_corta = sum(cierres[-n_corta:]) / n_corta if n_corta else precio_usdt
    media_larga = sum(cierres[-n_larga:]) / n_larga if n_larga else precio_usdt

    bids_raw = data_depth.get("bids", [])[:BIDS_ASKS_DEPTH]
    asks_raw = data_depth.get("asks", [])[:BIDS_ASKS_DEPTH]
    bids = [NivelOrden(float(b[0]), float(b[1])) for b in bids_raw]
    asks = [NivelOrden(float(a[0]), float(a[1])) for a in asks_raw]
    spread = (asks[0].precio - bids[0].precio) if bids and asks else 0.0

    # Cálculo de portfolio
    pnl = roi = None
    cantidad = precio_entrada = None
    if portfolio:
        cantidad       = portfolio["cantidad"]
        precio_entrada = portfolio["precio_compra"]
        inversion      = cantidad * precio_entrada
        valor_actual   = cantidad * precio_usdt
        pnl            = valor_actual - inversion
        roi            = ((valor_actual / inversion) - 1) * 100 if inversion > 0 else 0.0

    return ResultadoAnalisis(
        simbolo        = symbol,
        precio_usdt    = precio_usdt,
        precio_eur     = precio_usdt / eur_rate if eur_rate else 0.0,
        cambio_pct     = float(data_24h["priceChangePercent"]),
        volumen_usdt   = float(data_24h["quoteVolume"]),
        media_corta    = media_corta,
        media_larga    = media_larga,
        rsi            = calcular_rsi(cierres),
        bids           = bids,
        asks           = asks,
        spread         = spread,
        portfolio_cantidad        = cantidad,
        portfolio_precio_entrada  = precio_entrada,
        portfolio_pnl             = pnl,
        portfolio_roi             = roi,
    )
