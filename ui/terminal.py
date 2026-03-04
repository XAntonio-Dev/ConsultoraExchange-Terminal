"""
ui/terminal.py
Capa de presentación: todo lo que se imprime en pantalla.
Recibe objetos de datos ya calculados; no hace lógica de negocio.
"""
import os
import platform

from colorama import Fore, Style

from core.analisis import ResultadoAnalisis, MA_CORTA_DIAS, MA_LARGA_DIAS, BIDS_ASKS_DEPTH


# ─── LAYOUT DEL PANEL ────────────────────────────────────────────────────────
PANEL_ANCHO = 70   # ancho interior entre los bordes + y +
OB_COL_P    = 14   # ancho columna precio  (max "$58,757.8800" = 13 chars)
OB_COL_Q    = 10   # ancho columna cantidad (max "0.00000001" = 10 chars)
OB_GAP      = 3    # espaciado entre bloque bid y bloque ask


# ─── UTILIDADES DE TERMINAL ──────────────────────────────────────────────────
def limpiar_pantalla() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def emitir_alerta_sonora() -> None:
    if platform.system() == "Windows":
        import winsound
        winsound.Beep(800, 400)
    else:
        print("\a", end="", flush=True)


def _color_cambio(valor: float) -> str:
    return Fore.GREEN if valor >= 0 else Fore.RED


def _signo(valor: float) -> str:
    return "+" if valor >= 0 else ""


# ─── COMPONENTES INDIVIDUALES ────────────────────────────────────────────────
def render_cabecera_app(sentimiento: dict) -> None:
    val   = sentimiento["valor"]
    texto = sentimiento["texto"]
    color = Fore.GREEN if val > 50 else Fore.RED if val > 0 else Fore.YELLOW

    print(f"{Fore.CYAN}=================================================={Style.RESET_ALL}")
    print(f"{Style.BRIGHT}        ConsultoraExchange_byAntonioDelRio        {Style.RESET_ALL}")
    print(f"{Fore.CYAN}=================================================={Style.RESET_ALL}")
    if val > 0:
        print(f" SENTIMIENTO GLOBAL: {color}{val}/100 ({texto}){Style.RESET_ALL}\n")
    else:
        print(f" SENTIMIENTO GLOBAL: {Fore.YELLOW}{texto}{Style.RESET_ALL}\n")

    print(" [1] Iniciar Monitor en Vivo (Múltiples Pares)")
    print(" [2] Ver Top Movimientos del Mercado (24h)")
    print(" [3] Registrar Operación (Simulador de Portafolio)")
    print(" [4] Configurar Alertas de Precio")
    print(" [5] Ver / Eliminar Posiciones y Alertas")
    print(" [6] Salir del Sistema\n")


def render_panel(r: ResultadoAnalisis) -> None:
    """Renderiza el panel completo de un par. Recibe un ResultadoAnalisis."""
    c_main = _color_cambio(r.cambio_pct)
    signo  = _signo(r.cambio_pct)

    # ── Cabecera (padding sobre texto visible, sin códigos ANSI) ────────────
    borde = f"{Fore.CYAN}+{'-' * PANEL_ANCHO}+{Style.RESET_ALL}"
    print(borde)

    contenido_visible = f" {r.simbolo} | PRECIO: ${r.precio_usdt:,.4f} | CAMBIO 24H: {signo}{r.cambio_pct:.2f}%"
    contenido_color   = f" {r.simbolo} | PRECIO: ${r.precio_usdt:,.4f} | CAMBIO 24H: {c_main}{signo}{r.cambio_pct:.2f}%{Style.RESET_ALL}"
    relleno = " " * max(PANEL_ANCHO - len(contenido_visible), 0)
    print(f"|{contenido_color}{relleno}|")
    print(borde)

    # ── Precio y volumen ─────────────────────────────────────────────────────
    print(f" VOLUMEN 24H   : ${r.volumen_usdt:,.0f}")
    print(f" EQUIVALENTE   : €{r.precio_eur:,.4f}")

    # ── Señales técnicas ─────────────────────────────────────────────────────
    print(f"\n {Style.BRIGHT}[ SEÑALES TÉCNICAS ]{Style.RESET_ALL}")

    c_ma    = Fore.GREEN if r.senal_ma == "ALCISTA" else Fore.RED
    etiq_ma = "Golden Cross" if r.senal_ma == "ALCISTA" else "Death Cross"
    print(f" * CRUCE MA({MA_CORTA_DIAS}/{MA_LARGA_DIAS})   : {c_ma}{r.senal_ma} ({etiq_ma}){Style.RESET_ALL}")

    c_rsi = (Fore.GREEN if r.senal_rsi == "SOBREVENDIDO"
             else Fore.RED if r.senal_rsi == "SOBRECOMPRADO"
             else Fore.WHITE)
    print(f" * RSI (14 dias) : {c_rsi}{r.rsi:.1f} [{r.senal_rsi}]{Style.RESET_ALL}")

    # ── Order book (alineación pixel-perfect) ────────────────────────────────
    print(f"\n {Style.BRIGHT}[ PROFUNDIDAD DE MERCADO ]{Style.RESET_ALL}")

    # Cabeceras de sección bid/ask — ancho igual al bloque de datos
    bloque_ancho = OB_COL_P + 1 + OB_COL_Q   # precio + espacio + cantidad
    h_bid = f"{Fore.GREEN}{'COMPRAS (Bids)':<{bloque_ancho}}{Style.RESET_ALL}"
    h_ask = f"{Fore.RED}{'VENTAS (Asks)':<{bloque_ancho}}{Style.RESET_ALL}"
    print(f" {h_bid}{' ' * OB_GAP}{h_ask}")

    # Cabeceras de columna y separador — mismo ancho exacto que filas de datos
    col_header = (f" {'Precio':<{OB_COL_P}} {'Cant.':<{OB_COL_Q}}"
                  f"{' ' * OB_GAP}{'Precio':<{OB_COL_P}} {'Cant.':<{OB_COL_Q}}")
    col_sep    = (f" {'-' * OB_COL_P} {'-' * OB_COL_Q}"
                  f"{' ' * OB_GAP}{'-' * OB_COL_P} {'-' * OB_COL_Q}")
    print(col_header)
    print(col_sep)

    for i in range(BIDS_ASKS_DEPTH):
        # Texto plano con ancho fijo ANTES de añadir colores — así el pad es exacto
        b_p = f"${r.bids[i].precio:,.4f}" if i < len(r.bids) else "-"
        b_q = f"{r.bids[i].cantidad:.4f}" if i < len(r.bids) else "-"
        a_p = f"${r.asks[i].precio:,.4f}" if i < len(r.asks) else "-"
        a_q = f"{r.asks[i].cantidad:.4f}" if i < len(r.asks) else "-"

        bid_bloque = f"{Fore.GREEN}{b_p:<{OB_COL_P}} {b_q:<{OB_COL_Q}}{Style.RESET_ALL}"
        ask_bloque = f"{Fore.RED}{a_p:<{OB_COL_P}} {a_q:<{OB_COL_Q}}{Style.RESET_ALL}"
        print(f" {bid_bloque}{' ' * OB_GAP}{ask_bloque}")

    print(f"\n DIFERENCIAL (Spread): ${r.spread:,.4f}")

    # ── Portafolio ───────────────────────────────────────────────────────────
    if r.portfolio_pnl is not None:
        c_pnl  = _color_cambio(r.portfolio_pnl)
        s_pnl  = _signo(r.portfolio_pnl)
        ticker = r.simbolo.replace("USDT", "")
        print(f"\n {Style.BRIGHT}[ ESTADO DEL PORTAFOLIO ]{Style.RESET_ALL}")
        print(f" POSICIÓN : {r.portfolio_cantidad} {ticker} | ENTRADA: ${r.portfolio_precio_entrada:,.4f}")
        print(f" P&L      : {c_pnl}{s_pnl}${r.portfolio_pnl:,.2f} ({s_pnl}{r.portfolio_roi:.2f}%){Style.RESET_ALL}")

    print(f"\n {Style.DIM}© ConsultoraExchange_byAntonioDelRio{Style.RESET_ALL}")
    print()


def render_alerta_precio(symbol: str, precio: float, limite: float) -> None:
    print(f"{Fore.RED}{Style.BRIGHT} >>> ALERTA: {symbol} cruzó el límite de "
          f"${limite:,.2f} (actual: ${precio:,.4f}) <<<{Style.RESET_ALL}\n")


def render_top_movimientos(pares: list[dict]) -> None:
    print(f"\n{Style.BRIGHT}--- TOP 5 GANANCIAS (24H) ---{Style.RESET_ALL}")
    for p in pares[:5]:
        print(f" {Fore.GREEN}+{float(p['priceChangePercent']):>6.2f}%{Style.RESET_ALL} | "
              f"{p['symbol']:<12} (Vol: ${float(p['quoteVolume']):,.0f})")

    print(f"\n{Style.BRIGHT}--- TOP 5 PERDIDAS (24H) ---{Style.RESET_ALL}")
    for p in pares[-5:]:
        print(f" {Fore.RED}{float(p['priceChangePercent']):>7.2f}%{Style.RESET_ALL} | "
              f"{p['symbol']:<12} (Vol: ${float(p['quoteVolume']):,.0f})")


def render_posiciones_y_alertas(portafolio: dict, alertas: dict) -> None:
    print(f"\n{Style.BRIGHT}--- POSICIONES EN PORTAFOLIO ---{Style.RESET_ALL}")
    if portafolio:
        for sym, pos in portafolio.items():
            ts = pos.get("timestamp", "-")
            print(f" {Fore.CYAN}{sym:<12}{Style.RESET_ALL} "
                  f"Cant: {pos['cantidad']:<12} "
                  f"Entrada: ${pos['precio_compra']:,.4f}   "
                  f"Registrado: {ts}")
    else:
        print(f" {Fore.YELLOW}(sin posiciones registradas){Style.RESET_ALL}")

    print(f"\n{Style.BRIGHT}--- ALERTAS ACTIVAS ---{Style.RESET_ALL}")
    if alertas:
        for sym, precio in alertas.items():
            print(f" {Fore.CYAN}{sym:<12}{Style.RESET_ALL} alerta en ${precio:,.2f}")
    else:
        print(f" {Fore.YELLOW}(sin alertas configuradas){Style.RESET_ALL}")
