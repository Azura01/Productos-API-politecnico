"""
Script de seed — pobla la base de datos con 80+ productos realistas.

Uso:
    # Con la API corriendo:
    python scripts/seed.py

    # O directamente contra la DB (sin API):
    python scripts/seed.py --direct
"""
import asyncio
import random
import sys
from decimal import Decimal

# ── Datos realistas en español ────────────────────────────────────────────────

PRODUCTOS = [
    # ── Electrónica ───────────────────────────────────────────────────────────
    {"nombre": "Laptop Lenovo IdeaPad 3",          "descripcion": "Portátil 15.6\" Intel Core i5, 8GB RAM, 512GB SSD, Windows 11", "precio": 2_350_000},
    {"nombre": "Laptop HP Pavilion 14",             "descripcion": "Portátil 14\" AMD Ryzen 5, 8GB RAM, 256GB SSD, pantalla FHD", "precio": 1_980_000},
    {"nombre": "MacBook Air M2",                    "descripcion": "Apple MacBook Air 13\" chip M2, 8GB RAM, 256GB SSD, Midnight", "precio": 5_499_000},
    {"nombre": "Laptop Dell Inspiron 15",           "descripcion": "Intel Core i7 12va gen, 16GB RAM, 1TB SSD, pantalla táctil", "precio": 3_250_000},
    {"nombre": "Laptop Asus VivoBook 16",           "descripcion": "AMD Ryzen 7, 16GB RAM, 512GB SSD, pantalla OLED 16\"", "precio": 2_890_000},
    {"nombre": "Monitor Samsung 24\" FHD",          "descripcion": "Monitor LED 24 pulgadas Full HD 1080p, 75Hz, panel IPS, HDMI", "precio": 650_000},
    {"nombre": "Monitor LG 27\" 4K",               "descripcion": "Monitor UltraFine 4K IPS 27\", USB-C, HDR400, ideal para diseño", "precio": 1_450_000},
    {"nombre": "Monitor Curvo Samsung 32\"",        "descripcion": "Monitor curvo VA 32\" QHD 165Hz, para gaming y trabajo", "precio": 1_890_000},
    {"nombre": "Teclado Mecánico Redragon K552",    "descripcion": "Teclado mecánico TKL, switches Red, retroiluminación RGB", "precio": 189_000},
    {"nombre": "Teclado Logitech MX Keys",          "descripcion": "Teclado inalámbrico premium retroiluminado, compatible multi-SO", "precio": 420_000},
    {"nombre": "Mouse Logitech MX Master 3",        "descripcion": "Mouse inalámbrico ergonómico, scroll magnético, 7 botones", "precio": 380_000},
    {"nombre": "Mouse Razer DeathAdder V3",         "descripcion": "Mouse gaming 30000 DPI, sensor óptico Focus Pro, ultraligero", "precio": 290_000},
    {"nombre": "Audífonos Sony WH-1000XM5",        "descripcion": "Audífonos over-ear ANC premium, 30h batería, llamadas manos libres", "precio": 1_250_000},
    {"nombre": "Audífonos JBL Tune 770NC",          "descripcion": "Audífonos inalámbricos con cancelación de ruido, 70h batería", "precio": 390_000},
    {"nombre": "Audífonos AirPods Pro 2da gen",     "descripcion": "Audífonos in-ear Apple ANC adaptativo, chip H2, estuche MagSafe", "precio": 1_099_000},
    {"nombre": "Webcam Logitech C920",              "descripcion": "Cámara web Full HD 1080p 30fps, micrófono estéreo, USB", "precio": 280_000},
    {"nombre": "Micrófono Blue Yeti",               "descripcion": "Micrófono condensador USB, 4 patrones polares, para streaming/podcast", "precio": 450_000},
    {"nombre": "Tablet Samsung Galaxy Tab S9",      "descripcion": "Tablet 11\" AMOLED 2K, Snapdragon 8 Gen 2, 128GB, IP68", "precio": 1_999_000},
    {"nombre": "iPad 10ma generación",              "descripcion": "Apple iPad 10.9\" A14 Bionic, 64GB WiFi, lápiz Apple compatible", "precio": 1_699_000},
    {"nombre": "Disco Duro Externo 2TB Seagate",    "descripcion": "HDD externo portátil 2TB USB 3.0, compatible PC/Mac/PS4", "precio": 220_000},
    {"nombre": "SSD Samsung 870 EVO 1TB",           "descripcion": "Unidad de estado sólido SATA 2.5\", 560 MB/s lectura", "precio": 280_000},
    {"nombre": "SSD NVMe Western Digital 500GB",    "descripcion": "SSD M.2 NVMe PCIe Gen4, hasta 7000 MB/s, para laptops/PC", "precio": 195_000},
    {"nombre": "Hub USB-C 7 en 1 Anker",            "descripcion": "Hub multipuerto USB-C: HDMI 4K, 3xUSB-A, SD, MicroSD, PD 100W", "precio": 145_000},
    {"nombre": "Cargador Inalámbrico 15W Belkin",   "descripcion": "Cargador Qi2 15W, compatible iPhone 15 / Samsung Galaxy / AirPods", "precio": 89_000},
    {"nombre": "Power Bank Anker 20000mAh",         "descripcion": "Batería portátil 20000mAh, carga rápida 22.5W, 2 salidas USB-A + USB-C", "precio": 175_000},

    # ── Smartphones ───────────────────────────────────────────────────────────
    {"nombre": "Samsung Galaxy S24",                "descripcion": "Smartphone 6.2\" AMOLED 120Hz, Exynos 2400, 128GB, cámara 50MP", "precio": 3_299_000},
    {"nombre": "iPhone 15",                         "descripcion": "Apple iPhone 15 6.1\" Super Retina, A16 Bionic, 128GB, USB-C", "precio": 3_999_000},
    {"nombre": "Xiaomi 14",                         "descripcion": "Snapdragon 8 Gen 3, 5000mAh, cámara Leica 50MP, 120W carga", "precio": 2_499_000},
    {"nombre": "Motorola Edge 50 Pro",              "descripcion": "Pantalla pOLED 144Hz, Snapdragon 7s Gen 2, 256GB, cámara 50MP", "precio": 1_699_000},
    {"nombre": "Samsung Galaxy A55",                "descripcion": "Pantalla 6.6\" Super AMOLED, Exynos 1480, 128GB, IP67, 50MP", "precio": 1_199_000},

    # ── Gaming ────────────────────────────────────────────────────────────────
    {"nombre": "PlayStation 5 Slim",               "descripcion": "Consola Sony PS5 Slim con lector de discos, 1TB SSD interno", "precio": 2_799_000},
    {"nombre": "Xbox Series X",                    "descripcion": "Consola Microsoft 1TB SSD, 4K 120fps, retrocompatible", "precio": 2_699_000},
    {"nombre": "Nintendo Switch OLED",             "descripcion": "Consola híbrida pantalla OLED 7\", 64GB, dock incluido", "precio": 1_599_000},
    {"nombre": "Control DualSense PS5",            "descripcion": "Control inalámbrico PS5 retroalimentación háptica, blanco/negro", "precio": 320_000},
    {"nombre": "Silla Gamer Corsair T3 Rush",      "descripcion": "Silla gaming tela transpirable, reposapiés, lumbar ajustable", "precio": 890_000},
    {"nombre": "Headset HyperX Cloud II",          "descripcion": "Auriculares gaming 7.1 virtual, micrófono desmontable, USB/3.5mm", "precio": 259_000},
    {"nombre": "Mousepad XL Logitech G840",        "descripcion": "Mousepad extra large 900x300mm, superficie baja fricción", "precio": 99_000},

    # ── Fotografía ────────────────────────────────────────────────────────────
    {"nombre": "Cámara Sony Alpha A6400",          "descripcion": "Cámara mirrorless APS-C 24.2MP, video 4K, AF en tiempo real", "precio": 3_499_000},
    {"nombre": "Cámara Canon EOS Rebel SL3",       "descripcion": "DSLR 24.1MP, video 4K, pantalla táctil abatible, WiFi/Bluetooth", "precio": 2_199_000},
    {"nombre": "Lente 50mm f/1.8 Canon",           "descripcion": "Lente fija nifty fifty, ideal retratos y poca luz, montura EF", "precio": 420_000},
    {"nombre": "Trípode Manfrotto Compact",        "descripcion": "Trípode aluminio 160cm máx, cabeza ball, bolsa de transporte", "precio": 210_000},
    {"nombre": "GoPro Hero 12 Black",              "descripcion": "Cámara acción 5.3K, HyperSmooth 6.0, sumergible 10m, HDR", "precio": 1_499_000},
    {"nombre": "DJI Mini 4 Pro",                   "descripcion": "Dron 4K/60fps, obstáculos omnidireccional, 34min vuelo, 249g", "precio": 3_999_000},

    # ── Hogar inteligente ─────────────────────────────────────────────────────
    {"nombre": "Parlante JBL Charge 5",            "descripcion": "Parlante Bluetooth portátil, 20h batería, IP67, powerbank integrado", "precio": 420_000},
    {"nombre": "Parlante Amazon Echo Dot 5ta gen", "descripcion": "Parlante inteligente Alexa, sonido mejorado, reloj LED integrado", "precio": 159_000},
    {"nombre": "Bombillo Inteligente Philips Hue", "descripcion": "Bombillo LED WiFi 16M colores, compatible Alexa/Google, A19 E26", "precio": 89_000},
    {"nombre": "Enchufe Inteligente TP-Link",      "descripcion": "Tomacorriente WiFi con medidor de energía, control por voz/app", "precio": 55_000},
    {"nombre": "Cámara IP Ezviz C6N",              "descripcion": "Cámara seguridad 1080p PTZ, visión nocturna, detección movimiento", "precio": 120_000},
    {"nombre": "Robot Aspiradora Roomba i3",       "descripcion": "Aspiradora robótica WiFi, mapeo inteligente, compatible Alexa/Google", "precio": 1_299_000},
    {"nombre": "Smart TV Samsung 55\" 4K",         "descripcion": "Televisor QLED 55\" 4K Tizen OS, HDR10+, 4 HDMI, Dolby Atmos", "precio": 2_499_000},
    {"nombre": "Smart TV LG 43\" 4K",              "descripcion": "Televisor UHD 4K webOS 23, ThinQ AI, 3 HDMI, Filmmaker Mode", "precio": 1_349_000},

    # ── Redes ─────────────────────────────────────────────────────────────────
    {"nombre": "Router WiFi 6 TP-Link AX3000",    "descripcion": "Router dual band AX3000, WiFi 6, 4 antenas, cobertura 250m²", "precio": 259_000},
    {"nombre": "Router Mesh TP-Link Deco XE75",   "descripcion": "Sistema mesh WiFi 6E tri-band, pack x2, hasta 5400 Mbps", "precio": 899_000},
    {"nombre": "Switch Ethernet 8 puertos",        "descripcion": "Switch no gestionado 8 puertos Gigabit, plug-and-play, metal", "precio": 89_000},
    {"nombre": "Extensor WiFi TP-Link RE315",      "descripcion": "Repetidor WiFi 5 AC1200 dual band, puerto LAN, botón WPS", "precio": 75_000},

    # ── Oficina ───────────────────────────────────────────────────────────────
    {"nombre": "Impresora HP DeskJet 2775",        "descripcion": "Impresora multifunción WiFi, imprime/escanea/copia, tinta térmica", "precio": 279_000},
    {"nombre": "Impresora Epson EcoTank L3250",    "descripcion": "Multifunción sistema de tinta continua WiFi, costo por página mínimo", "precio": 489_000},
    {"nombre": "Escáner Epson Perfection V39",     "descripcion": "Escáner plano 4800dpi, USB, documentos y fotos hasta A4", "precio": 239_000},
    {"nombre": "Proyector BenQ MS560",             "descripcion": "Proyector DLP SVGA 4000 lúmenes, HDMI, para presentaciones y cine", "precio": 749_000},
    {"nombre": "Silla Ergonómica Secretlab Titan", "descripcion": "Silla oficina respaldo lumbar magnético, reposabrazos 4D, cuero PU", "precio": 1_650_000},
    {"nombre": "Escritorio de Pie Flexispot E2",   "descripcion": "Escritorio eléctrico altura ajustable 72-123cm, 80kg capacidad", "precio": 1_199_000},
    {"nombre": "Lámpara LED de Escritorio Xiaomi", "descripcion": "Lámpara 14W regulable, temperatura color 2700-6500K, USB carga", "precio": 89_000},

    # ── Componentes PC ────────────────────────────────────────────────────────
    {"nombre": "RAM Corsair 16GB DDR5 5600MHz",   "descripcion": "Memoria RAM DDR5 2x8GB 5600MHz CL36, XMP 3.0, latencia baja", "precio": 320_000},
    {"nombre": "RAM Kingston 32GB DDR4 3200MHz",  "descripcion": "Kit dual channel 2x16GB DDR4 3200MHz, compatible AMD/Intel", "precio": 260_000},
    {"nombre": "GPU NVIDIA RTX 4060",             "descripcion": "Tarjeta gráfica DLSS 3, 8GB GDDR6, ray tracing, para 1080p/1440p", "precio": 1_599_000},
    {"nombre": "GPU AMD Radeon RX 7600",          "descripcion": "Tarjeta gráfica 8GB GDDR6, FSR 3, 128-bit, ideal gaming 1080p", "precio": 1_199_000},
    {"nombre": "CPU Intel Core i5-14600K",        "descripcion": "Procesador 14 núcleos 20 hilos, hasta 5.3GHz, compatible DDR5/DDR4", "precio": 890_000},
    {"nombre": "CPU AMD Ryzen 5 7600X",           "descripcion": "Procesador Zen 4 6C/12T hasta 5.3GHz, socket AM5, PCIe 5.0", "precio": 799_000},
    {"nombre": "Fuente de Poder Corsair 650W",    "descripcion": "PSU 80 Plus Gold semi-modular 650W, protección múltiple, 10 años gtía", "precio": 320_000},
    {"nombre": "Case NZXT H5 Flow",               "descripcion": "Gabinete ATX mid-tower, 2 fans incluidos, panel de vidrio templado", "precio": 399_000},
    {"nombre": "Cooler CPU Noctua NH-D15",        "descripcion": "Disipador de aire dual torre, 2 fans NF-A15, 250W TDP, silencioso", "precio": 310_000},
    {"nombre": "Motherboard MSI MAG B650 TOMAHAWK","descripcion": "Tarjeta madre AMD AM5 DDR5, PCIe 5.0, 2.5G LAN, WiFi 6E", "precio": 760_000},

    # ── Wearables ─────────────────────────────────────────────────────────────
    {"nombre": "Smartwatch Samsung Galaxy Watch 6","descripcion": "Reloj inteligente 44mm AMOLED, ECG, SpO2, GPS, 40h batería", "precio": 899_000},
    {"nombre": "Apple Watch Series 9",            "descripcion": "Reloj inteligente 45mm Always-On, chip S9, doble toque, GPS", "precio": 1_699_000},
    {"nombre": "Fitbit Charge 6",                 "descripcion": "Pulsera de actividad GPS integrado, ECG, SpO2, Google Maps/Pay", "precio": 489_000},
    {"nombre": "Garmin Forerunner 165",           "descripcion": "Reloj GPS running AMOLED, planes entrenamiento, carga rápida", "precio": 749_000},

    # ── Software / Servicios (licencias) ──────────────────────────────────────
    {"nombre": "Licencia Microsoft Office 2024",  "descripcion": "Office Home & Student, Word/Excel/PowerPoint/OneNote, 1 PC/Mac", "precio": 420_000},
    {"nombre": "Licencia Windows 11 Pro",         "descripcion": "Clave de activación digital Windows 11 Pro, sin caducidad", "precio": 320_000},
    {"nombre": "Antivirus ESET NOD32 1 año",      "descripcion": "Licencia antivirus 1 dispositivo 12 meses, protección en tiempo real", "precio": 89_000},
]


# ── Seed via API REST ─────────────────────────────────────────────────────────

async def seed_via_api(base_url: str = "http://localhost:8000") -> None:
    try:
        import httpx
    except ImportError:
        print("Instala httpx: pip install httpx")
        sys.exit(1)

    print(f"\n🌱 Iniciando seed via API → {base_url}/api/v1/productos\n")
    creados = 0
    omitidos = 0
    errores = 0

    async with httpx.AsyncClient(base_url=base_url, timeout=15.0) as client:
        # Verificar que la API está corriendo
        try:
            r = await client.get("/health")
            r.raise_for_status()
            print(f"✅ API activa — {r.json()}\n")
        except Exception as e:
            print(f"❌ No se puede conectar a la API: {e}")
            print("   Asegúrate de que uvicorn está corriendo.")
            sys.exit(1)

        for producto in PRODUCTOS:
            # Agregar variación de precio ±5% para datos más realistas
            precio_base = producto["precio"]
            variacion = random.uniform(0.95, 1.05)
            precio_final = round(precio_base * variacion, -3)  # redondear a miles

            payload = {
                "nombre": producto["nombre"],
                "descripcion": producto.get("descripcion"),
                "precio": str(precio_final),
            }

            try:
                r = await client.post("/api/v1/productos", json=payload)

                if r.status_code == 201:
                    data = r.json()
                    print(f"  ✅ [{data['id']:>3}] {data['nombre']:<45} ${float(data['precio']):>12,.0f}")
                    creados += 1
                elif r.status_code == 409:
                    print(f"  ⏭️  Ya existe: {producto['nombre']}")
                    omitidos += 1
                else:
                    print(f"  ❌ Error {r.status_code}: {producto['nombre']} — {r.text}")
                    errores += 1

            except Exception as e:
                print(f"  ❌ Excepción: {producto['nombre']} — {e}")
                errores += 1

    print(f"\n{'─'*60}")
    print(f"  ✅ Creados:  {creados}")
    print(f"  ⏭️  Omitidos: {omitidos} (ya existían)")
    print(f"  ❌ Errores:  {errores}")
    print(f"  📦 Total en lista: {len(PRODUCTOS)}")
    print(f"{'─'*60}\n")


# ── Seed directo a DB (sin API) ───────────────────────────────────────────────

async def seed_direct() -> None:
    """Inserta directo a PostgreSQL via SQLAlchemy (no necesita la API corriendo)."""
    import os
    import sys

    # Agregar el root del proyecto al path
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

    from app.db.database import AsyncSessionFactory, create_tables
    from app.models.producto import Producto
    from sqlalchemy import select

    print("\n🌱 Iniciando seed DIRECTO a la base de datos\n")

    await create_tables()

    creados = 0
    omitidos = 0

    async with AsyncSessionFactory() as session:
        async with session.begin():
            for producto in PRODUCTOS:
                # Verificar si ya existe
                stmt = select(Producto).where(Producto.nombre == producto["nombre"])
                result = await session.execute(stmt)
                existing = result.scalar_one_or_none()

                if existing:
                    print(f"  ⏭️  Ya existe: {producto['nombre']}")
                    omitidos += 1
                    continue

                precio_base = producto["precio"]
                variacion = random.uniform(0.95, 1.05)
                precio_final = round(precio_base * variacion, -3)

                nuevo = Producto(
                    nombre=producto["nombre"],
                    descripcion=producto.get("descripcion"),
                    precio=Decimal(str(precio_final)),
                )
                session.add(nuevo)
                print(f"  ✅ {producto['nombre']:<45} ${precio_final:>12,.0f}")
                creados += 1

    print(f"\n{'─'*60}")
    print(f"  ✅ Creados:  {creados}")
    print(f"  ⏭️  Omitidos: {omitidos} (ya existían)")
    print(f"{'─'*60}\n")


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "--api"

    if mode == "--direct":
        asyncio.run(seed_direct())
    else:
        url = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8000"
        asyncio.run(seed_via_api(url))
