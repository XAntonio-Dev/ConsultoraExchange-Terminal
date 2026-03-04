"""
main.py
Orquestador principal. Conecta las tres capas:
  data/repositorio.py  →  obtiene datos (API + disco)
  core/analisis.py     →  calcula indicadores
  ui/terminal.py       →  renderiza en pantalla
"""
import sys
import time

from colorama import Fore, Style, init

from core.analisis import analizar
from data import repositorio as repo
from ui import terminal as ui

init(autoreset=True)


# ─── MÓDULO 1: MONITOR EN VIVO ───────────────────────────────────────────────
def modulo_monitor(portafolio: dict, alertas: dict) -> None:
    monedas_input = input("\n Pares separados por coma (ej. BTCUSDT, ETHUSDT): ").upper().strip()
    if not monedas_input:
        return

    lista_monedas = [m.strip() for m in monedas_input.split(",") if m.strip()]

    print(f"{Fore.YELLOW}SISTEMA: Iniciando flujo de datos... (CTRL+C para detener){Style.RESET_ALL}")
    time.sleep(1)

    tasa_eur = repo.obtener_tasa_eur()

    # Cooldown de alertas: guarda el último ciclo en que sonó cada alerta
    # Evita que suene en cada ciclo si el precio se mantiene sobre el límite
    CICLOS_COOLDOWN = 6   # ~60 segundos con el sleep de 10s
    ultimo_ciclo_alerta: dict[str, int] = {}
    ciclo = 0

    while True:
        try:
            ui.limpiar_pantalla()
            print(f"{Fore.WHITE}{Style.BRIGHT}FLUJO EN VIVO | CTRL+C PARA DETENER{Style.RESET_ALL}\n")

            # Refrescamos la tasa EUR cada 60 ciclos (~10 minutos)
            if ciclo % 60 == 0:
                tasa_eur = repo.obtener_tasa_eur()

            # ── Descarga CONCURRENTE de todos los pares ──────────────────────
            datos_todos = repo.obtener_datos_multiples(lista_monedas)

            for symbol in lista_monedas:
                datos = datos_todos.get(symbol)

                if datos is None:
                    print(f"{Fore.RED} SISTEMA: Par no válido o sin respuesta ({symbol}){Style.RESET_ALL}\n")
                    continue

                d24h, dhist, ddepth = datos
                resultado = analizar(symbol, d24h, dhist, ddepth, tasa_eur, portafolio.get(symbol))
                ui.render_panel(resultado)

                # Comprobación de alertas con cooldown
                ciclos_desde_ultima = ciclo - ultimo_ciclo_alerta.get(symbol, -CICLOS_COOLDOWN)
                if symbol in alertas and resultado.precio_usdt >= alertas[symbol]:
                    if ciclos_desde_ultima >= CICLOS_COOLDOWN:
                        ui.render_alerta_precio(symbol, resultado.precio_usdt, alertas[symbol])
                        ui.emitir_alerta_sonora()
                        ultimo_ciclo_alerta[symbol] = ciclo

            ciclo += 1
            time.sleep(10)

        except KeyboardInterrupt:
            print(f"\n{Fore.YELLOW}SISTEMA: Flujo detenido. Volviendo al menú...{Style.RESET_ALL}")
            time.sleep(1)
            break


# ─── MÓDULO 2: TOP MOVIMIENTOS ───────────────────────────────────────────────
def modulo_top_movimientos() -> None:
    ui.limpiar_pantalla()
    print(f"\n{Fore.CYAN}Descargando datos globales del mercado...{Style.RESET_ALL}")
    pares = repo.obtener_top_movimientos()
    if pares:
        ui.render_top_movimientos(pares)
    else:
        print(f"{Fore.RED}Error de red al obtener datos globales.{Style.RESET_ALL}")
    input("\nPresione ENTER para volver al menú...")


# ─── MÓDULO 3: PORTAFOLIO ────────────────────────────────────────────────────
def modulo_portafolio(portafolio: dict) -> None:
    print(f"\n{Style.BRIGHT}--- REGISTRO DE PORTAFOLIO ---{Style.RESET_ALL}")
    try:
        sym    = input(" Par de Activos (ej. BTCUSDT)  : ").upper().strip()
        cant   = float(input(" Cantidad en posesión          : "))
        precio = float(input(" Precio medio de compra (USD)  : "))

        repo.guardar_posicion(sym, cant, precio)
        portafolio[sym] = {"cantidad": cant, "precio_compra": precio}
        print(f"{Fore.GREEN}SISTEMA: Posición guardada en disco correctamente.{Style.RESET_ALL}")
    except ValueError:
        print(f"{Fore.RED}SISTEMA: Entrada numérica no válida.{Style.RESET_ALL}")
    time.sleep(1.5)


# ─── MÓDULO 4: ALERTAS ───────────────────────────────────────────────────────
def modulo_alertas(alertas: dict) -> None:
    ui.limpiar_pantalla()
    print(f"\n{Style.BRIGHT}--- CONFIGURACIÓN DE ALERTAS ---{Style.RESET_ALL}")
    try:
        sym    = input(" Par a monitorizar (ej. BTCUSDT) : ").upper().strip()
        limite = float(input(" Precio límite de alerta (USD)  : "))

        repo.guardar_alerta(sym, limite)
        alertas[sym] = limite
        print(f"{Fore.GREEN}SISTEMA: Alerta guardada en disco correctamente.{Style.RESET_ALL}")
    except ValueError:
        print(f"{Fore.RED}SISTEMA: Entrada numérica no válida.{Style.RESET_ALL}")
    time.sleep(1.5)


# ─── MÓDULO 5: VER / ELIMINAR ────────────────────────────────────────────────
def modulo_gestionar(portafolio: dict, alertas: dict) -> None:
    ui.render_posiciones_y_alertas(portafolio, alertas)
    print(f"\n [D] Eliminar posición  [A] Eliminar alerta  [ENTER] Volver")
    accion = input(" > ").strip().upper()

    if accion == "D":
        sym = input(" Par a eliminar del portafolio: ").upper().strip()
        if repo.eliminar_posicion(sym):
            portafolio.pop(sym, None)
            print(f"{Fore.GREEN}SISTEMA: Posición eliminada.{Style.RESET_ALL}")
        else:
            print(f"{Fore.YELLOW}SISTEMA: Par no encontrado en portafolio.{Style.RESET_ALL}")
        time.sleep(1.5)

    elif accion == "A":
        sym = input(" Par cuya alerta eliminar: ").upper().strip()
        if repo.eliminar_alerta(sym):
            alertas.pop(sym, None)
            print(f"{Fore.GREEN}SISTEMA: Alerta eliminada.{Style.RESET_ALL}")
        else:
            print(f"{Fore.YELLOW}SISTEMA: Alerta no encontrada.{Style.RESET_ALL}")
        time.sleep(1.5)


# ─── BUCLE PRINCIPAL ─────────────────────────────────────────────────────────
def main() -> None:
    # Cargamos estado persistido desde disco al arrancar
    portafolio = repo.cargar_portafolio()
    alertas    = repo.cargar_alertas()

    while True:
        ui.limpiar_pantalla()
        sentimiento = repo.obtener_sentimiento()
        ui.render_cabecera_app(sentimiento)

        opcion = input(" SELECCIONE UNA OPCIÓN > ").strip()

        if   opcion == "1": modulo_monitor(portafolio, alertas)
        elif opcion == "2": modulo_top_movimientos()
        elif opcion == "3": modulo_portafolio(portafolio)
        elif opcion == "4": modulo_alertas(alertas)
        elif opcion == "5": modulo_gestionar(portafolio, alertas)
        elif opcion == "6":
            print(f"\n{Fore.CYAN}Cerrando sesión... Buenas operaciones.{Style.RESET_ALL}")
            sys.exit(0)


if __name__ == "__main__":
    main()
