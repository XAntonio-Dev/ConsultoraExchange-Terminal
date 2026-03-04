# ConsultoraExchange_byAntonioDelRio
> **Terminal Cuantitativa de Criptomonedas**

Bienvenido a la terminal de análisis de mercado de ConsultoraExchange. Esta herramienta transforma la línea de comandos en un centro de mando profesional para la monitorización de criptoactivos en tiempo real, con datos en vivo de Binance, indicadores técnicos calculados localmente y gestión de portafolio persistente entre sesiones.

---

## Estructura del Proyecto

```
ConsultoraExchange/
│
├── main.py                  # Orquestador: menú principal y flujo de control
│
├── core/
│   └── analisis.py          # Lógica de negocio pura — RSI, Medias Móviles, P&L
│                            # Sin I/O ni prints. 100% testeable de forma aislada.
│
├── data/
│   └── repositorio.py       # Capa de datos: APIs de Binance (concurrente) y disco (JSON)
│
├── ui/
│   └── terminal.py          # Presentación: colores, paneles y alineación de tablas
│
└── datos_usuario.json       # Persistencia local — se crea automáticamente al guardar
```

> **Nota:** Las carpetas `__pycache__` que Python genera automáticamente están excluidas del repositorio vía `.gitignore`. No es necesario crearlas ni eliminarlas manualmente.

---

## Instalación Rápida

**Requisitos:** Python 3.10 o superior.

```bash
# 1. Instalar dependencias
pip install requests colorama

# 2. Ejecutar
python main.py
```

---

## Menú Principal

Al iniciar, el sistema consulta el **Fear & Greed Index** global y presenta 6 módulos:

| Opción | Módulo | Descripción |
|:------:|--------|-------------|
| `1` | **Monitor en Vivo** | Introduce pares separados por coma (`BTCUSDT, ETHUSDT`). Los datos se descargan en paralelo y el panel se refresca cada 10 segundos. |
| `2` | **Top Movimientos (24h)** | Escanea toda la base de Binance y extrae los 5 activos con mayor subida y bajada del día. |
| `3` | **Registrar Operación** | Guarda una posición en disco. El Monitor cruzará estos datos con el mercado para calcular P&L en tiempo real. |
| `4` | **Configurar Alertas** | Define un precio límite por par. Si se cruza mientras el Monitor está activo, suena una alerta sonora (con cooldown de 60 segundos). |
| `5` | **Ver / Eliminar** | Consulta y gestiona posiciones y alertas guardadas en disco. |
| `6` | **Salir** | Cierra el sistema. Los datos quedan guardados para la próxima sesión. |

---

## Interpretación del Panel

### Precio y Volumen
- **Volumen 24H:** Capital real movido en dólares durante el día. Volumen alto valida la dirección del precio; volumen bajo sugiere movimiento especulativo.
- **Equivalente EUR:** Conversión en tiempo real (tasa actualizada cada ~10 minutos de sesión).

### Señales Técnicas

**Cruce de Medias Móviles MA(7/30)**
Compara el precio medio de los últimos 7 días frente a los últimos 30.
- `ALCISTA (Golden Cross)` — La media corta supera a la larga. Indica impulso comprador.
- `BAJISTA (Death Cross)` — La media corta cae bajo la larga. Indica pérdida de momentum.

**RSI de 14 días**
Oscilador de 0 a 100 que mide la velocidad e intensidad de los movimientos de precio.
- `> 70 SOBRECOMPRADO` — El activo ha subido demasiado rápido. Puede anticipar corrección.
- `< 30 SOBREVENDIDO` — Ventas masivas y prolongadas. Suele preceder un rebote técnico.
- `30–70 NEUTRAL` — Mercado estable o en consolidación.

### Profundidad de Mercado (Order Book)
- **Bids (Compras):** Órdenes de soporte. Grandes volúmenes actúan como "suelo" de precio.
- **Asks (Ventas):** Órdenes de resistencia. Grandes volúmenes actúan como "techo" de precio.
- **Spread:** Distancia entre la mejor compra y la mejor venta. Spread bajo = alta liquidez.

---

## Características Técnicas

| Característica | Implementación |
|----------------|----------------|
| **Concurrencia** | `ThreadPoolExecutor` — todos los pares se descargan en paralelo |
| **Conexión eficiente** | `requests.Session()` por par — reutiliza la conexión TCP entre los 3 endpoints |
| **Persistencia** | `datos_usuario.json` — portafolio y alertas sobreviven al reinicio |
| **Escritura atómica** | Escribe en `.tmp` y renombra — evita corrupción ante cortes de luz o red |
| **Cooldown de alertas** | Silencio de 60 segundos entre avisos del mismo par |
| **Separación de capas** | `core` no importa de `data` ni de `ui` — cada capa tiene una sola responsabilidad |
| **Sin claves API** | 100% local. Binance no requiere autenticación para datos públicos de mercado |
| **Rate limits** | Pausa de 10 segundos entre ciclos para respetar los límites de Binance |

---

## Aviso de Riesgo

Los indicadores técnicos (RSI, Medias Móviles) reflejan comportamientos probabilísticos basados en datos históricos. **No garantizan el rendimiento futuro.** Utilice este software exclusivamente como herramienta analítica complementaria bajo su propia responsabilidad financiera.

---

*ConsultoraExchange_byAntonioDelRio © — Soluciones analíticas de precisión.*
